"""Routes for resume upload and ingestion."""

import logging

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile, status
from api.schemas.resume import ResumeUploadResponse
from api.services.auth import AuthenticatedUser, require_verified_user
from api.services.credits import CreditConsumptionError, consume_workflow_credits
from api.services.database import (
    get_workflow_pipeline_state,
    save_resume,
    should_queue_pipeline_after_resume,
)
from api.services.local_pipeline import run_local_pipeline
from api.services.pdf_validation import PdfValidationError, validate_pdf_upload
from api.services.rate_limit import limiter
from api.services.settings import get_settings

router = APIRouter(prefix="/resume", tags=["resume"])
logger = logging.getLogger(__name__)


@router.post("", response_model=ResumeUploadResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("5/hour")
async def upload_resume(
    request: Request,
    background_tasks: BackgroundTasks,
    job_id: str = Form(...),
    filename: str = Form(...),
    content_type: str | None = Form(None),
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(require_verified_user),
) -> ResumeUploadResponse:
    """Accept resume file and persist to PostgreSQL for the provided job id."""
    settings = get_settings()

    logger.info(
        "Resume upload requested: job_id=%s filename=%s uid=%s",
        job_id,
        filename,
        current_user.uid,
    )

    if not job_id.startswith("revue-"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid job_id format.")

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resume must be uploaded as a PDF.")

    normalized_content_type = (content_type or file.content_type or "").strip().lower()
    if normalized_content_type not in {"application/pdf", "application/x-pdf"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resume content type must be application/pdf.")

    pipeline_state = get_workflow_pipeline_state(job_id, current_user.uid)
    credits_already_consumed = bool(pipeline_state and pipeline_state.get("credits_consumed"))

    try:
        file_data = await file.read()
        logger.info("Read resume bytes: job_id=%s byte_count=%d", job_id, len(file_data))
    except Exception as exc:
        logger.exception("Failed to read uploaded file: job_id=%s", job_id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to read uploaded file.",
        ) from exc

    if len(file_data) > settings.max_resume_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Resume exceeds the maximum size of {settings.max_resume_upload_bytes} bytes.",
        )

    try:
        validate_pdf_upload(file_data, max_pages=settings.max_resume_pdf_pages)
    except PdfValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    try:
        saved = save_resume(
            job_id=job_id,
            user_uid=current_user.uid,
            filename=filename,
            content_type=normalized_content_type,
            file_data=file_data,
        )
    except Exception as exc:
        logger.exception("Failed to save resume in database: job_id=%s filename=%s", job_id, filename)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to store resume in PostgreSQL.",
        ) from exc

    if not saved:
        logger.warning("Resume upload rejected due to unknown or unauthorized job_id: job_id=%s uid=%s", job_id, current_user.uid)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown job_id '{job_id}' for current user. Submit job postings first.",
        )

    try:
        report_tier = consume_workflow_credits(current_user.uid, job_id, email=current_user.email)
        logger.info("Workflow credits consumed: job_id=%s uid=%s report_tier=%s", job_id, current_user.uid, report_tier)
    except CreditConsumptionError as exc:
        logger.warning("Credit consumption failed: job_id=%s uid=%s reason=%s", job_id, current_user.uid, exc)
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    queue_pipeline = should_queue_pipeline_after_resume(
        pipeline_state,
        credits_already_consumed=credits_already_consumed,
    )
    if queue_pipeline:
        background_tasks.add_task(run_local_pipeline, job_id)
        logger.info("Queued local background pipeline run: job_id=%s", job_id)
        return ResumeUploadResponse(
            job_id=job_id,
            filename=filename,
            status="queued_for_processing",
            detail="Resume accepted and stored.",
        )

    logger.info(
        "Skipped pipeline re-queue after resume re-upload: job_id=%s uid=%s report_status=%s",
        job_id,
        current_user.uid,
        pipeline_state.get("report_status") if pipeline_state else None,
    )
    return ResumeUploadResponse(
        job_id=job_id,
        filename=filename,
        status="resume_updated",
        detail="Resume updated. Existing report processing was not restarted.",
    )
