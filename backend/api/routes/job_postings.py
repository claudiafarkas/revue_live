"""Routes for storing and validating job postings."""

import logging
from uuid import uuid4
import psycopg
from fastapi import APIRouter, Depends, HTTPException, status
from api.schemas.job_postings import JobPostingsSubmissionRequest, JobPostingsSubmissionResponse
from api.services.auth import AuthenticatedUser, require_verified_user
from api.services.credits import CreditConsumptionError, WorkflowEligibilityError, check_workflow_eligibility, consume_workflow_credits
from api.services.database import save_job_postings
from api.services.tiers import normalize_report_tier

router = APIRouter(prefix="/job-postings", tags=["job-postings"])
logger = logging.getLogger(__name__)


@router.post("", response_model=JobPostingsSubmissionResponse, status_code=status.HTTP_202_ACCEPTED)
def create_job_postings(
	payload: JobPostingsSubmissionRequest,
	current_user: AuthenticatedUser = Depends(require_verified_user),
) -> JobPostingsSubmissionResponse:
	"""Accept job postings and persist them with a tracking identifier."""
	try:
		workflow_tier = normalize_report_tier(payload.workflow_tier)
		check_workflow_eligibility(current_user.uid, workflow_tier, email=current_user.email)
	except WorkflowEligibilityError as exc:
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

	job_id = f"revue-{uuid4().hex[:12]}"
	logger.info(
		"Received job postings submission: job_id=%s posting_count=%d uid=%s workflow_tier=%s",
		job_id,
		len(payload.postings),
		current_user.uid,
		workflow_tier,
	)

	try:
		save_job_postings(
			job_id=job_id,
			user_uid=current_user.uid,
			postings=payload.postings,
			workflow_tier=workflow_tier,
			target_posting_index=payload.target_posting_index,
		)
	except psycopg.Error as exc:
		logger.exception("Database error while storing job postings: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail=f"Unable to store job postings in PostgreSQL ({exc.__class__.__name__}).",
		) from exc
	except Exception as exc:
		logger.exception("Failed to store job postings: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail=f"Unable to store job postings in PostgreSQL ({exc.__class__.__name__}).",
		) from exc

	try:
		consume_workflow_credits(current_user.uid, job_id, email=current_user.email)
	except CreditConsumptionError as exc:
		logger.warning(
			"Credit consumption failed after postings stored: job_id=%s uid=%s reason=%s",
			job_id,
			current_user.uid,
			exc,
		)
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

	logger.info("Stored job postings successfully: job_id=%s workflow_tier=%s", job_id, workflow_tier)

	return JobPostingsSubmissionResponse(
		job_id=job_id,
		posting_count=len(payload.postings),
		workflow_tier=workflow_tier,
		status="awaiting_resume",
		detail="Job postings accepted and stored.",
	)
