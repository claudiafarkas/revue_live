"""Routes for report status and retrieval."""

import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import ValidationError

from api.schemas.credits import (
    ReportAccessResponse,
    ReportShareResponse,
    ReportTargetPostingRequest,
    ReportTargetPostingResponse,
    ReportUpgradeRequest,
    ReportUpgradeResponse,
)
from api.schemas.report import (
    PremiumSectionGenerateResponse,
    PremiumSectionsGenerateResponse,
    ReportCompareResponse,
    ReportContentResponse,
    ReportStatusResponse,
    WorkflowHistoryResponse,
)
from api.schemas.report_pdf import ReportPdfDocument
from api.services.auth import AuthenticatedUser, get_current_user, require_verified_user
from api.services.admin import is_admin_user
from api.services.credits import (
    ReportShareError,
    ReportUpgradeError,
    generate_report_share_token,
    get_report_access,
    set_report_target_posting,
    upgrade_report_tier,
)
from api.services.tiers import build_access_map, normalize_report_tier
from api.services.database import get_report_content, get_report_snapshot, get_resume_file, list_workflow_history
from api.services.premium_llm import generate_premium_sections_for_job
from api.services.premium_sections import (
    PremiumSectionError,
    filter_report_json_for_tier,
    normalize_section_route,
    ordered_sections_for_tier,
)
from api.services.report_compare import ReportCompareError, build_report_compare
from api.services.report_pdf import generate_report_pdf_bytes, render_report_pdf
from api.services.report_pdf_builder import build_merged_report_pdf_html
from api.services.rate_limit import job_rate_limit_key, limiter
from api.services.settings import get_settings

router = APIRouter(prefix="/report", tags=["report"])
logger = logging.getLogger(__name__)


@router.get("/history", response_model=WorkflowHistoryResponse)
def get_workflow_history_route(
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> WorkflowHistoryResponse:
	"""Return historical workflow rows for the authenticated user account page."""
	logger.info("Workflow history requested: uid=%s", current_user.uid)
	try:
		items = list_workflow_history(current_user.uid)
	except Exception as exc:
		logger.exception("Failed to load workflow history: uid=%s", current_user.uid)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to read workflow history from PostgreSQL.",
		) from exc

	return WorkflowHistoryResponse(items=items)


@router.get("/compare", response_model=ReportCompareResponse)
def compare_reports_route(
	a: str = Query(..., min_length=8, description="Earlier report job_id"),
	b: str = Query(..., min_length=8, description="Later report job_id"),
	preview_tier: str | None = Query(None, description="Admin-only tier preview override"),
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportCompareResponse:
	"""Return tier-gated score, keyword, gap, and narrative diffs between two reports."""
	logger.info("Report compare requested: uid=%s job_a=%s job_b=%s", current_user.uid, a, b)
	admin_preview_tier = None
	if preview_tier and is_admin_user(current_user.uid, current_user.email):
		try:
			admin_preview_tier = normalize_report_tier(preview_tier)
		except ValueError as exc:
			raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

	try:
		payload = build_report_compare(
			current_user.uid,
			a.strip(),
			b.strip(),
			admin_preview_tier=admin_preview_tier,
		)
	except ReportCompareError as exc:
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
	except Exception as exc:
		logger.exception("Failed to compare reports: job_a=%s job_b=%s", a, b)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to build report comparison.",
		) from exc

	return ReportCompareResponse(**payload)


@router.get("/{job_id}/access", response_model=ReportAccessResponse)
def get_report_access_route(
	job_id: str,
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportAccessResponse:
	"""Return feature unlock map for a report based on its tier."""
	logger.info("Report access requested: job_id=%s uid=%s", job_id, current_user.uid)
	try:
		access = get_report_access(job_id, current_user.uid)
	except Exception as exc:
		logger.exception("Failed to load report access map: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to read report access metadata from PostgreSQL.",
		) from exc

	if access is None:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail=f"Unknown job_id '{job_id}'.",
		)

	return ReportAccessResponse(**access)


@router.post("/{job_id}/upgrade", response_model=ReportUpgradeResponse)
def upgrade_report_route(
	job_id: str,
	payload: ReportUpgradeRequest,
	current_user: AuthenticatedUser = Depends(require_verified_user),
) -> ReportUpgradeResponse:
	"""Upgrade an existing report to a higher tier."""
	logger.info(
		"Report upgrade requested: job_id=%s uid=%s target_tier=%s",
		job_id,
		current_user.uid,
		payload.target_tier,
	)
	try:
		result = upgrade_report_tier(
			job_id,
			current_user.uid,
			payload.target_tier,
			email=current_user.email,
		)
	except ReportUpgradeError as exc:
		logger.info(
			"Report upgrade rejected: job_id=%s uid=%s reason=%s",
			job_id,
			current_user.uid,
			exc,
		)
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
	except Exception as exc:
		logger.exception("Failed to upgrade report: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to upgrade report tier.",
		) from exc

	access = ReportAccessResponse(**result["access"])
	return ReportUpgradeResponse(
		job_id=result["job_id"],
		previous_tier=result["previous_tier"],
		report_tier=result["report_tier"],
		credits_spent=result["credits_spent"],
		credit_balance=result["credit_balance"],
		access=access,
	)


@router.post("/{job_id}/target-posting", response_model=ReportTargetPostingResponse)
def set_report_target_posting_route(
	job_id: str,
	payload: ReportTargetPostingRequest,
	current_user: AuthenticatedUser = Depends(require_verified_user),
) -> ReportTargetPostingResponse:
	"""Save the primary posting for a Premium report (e.g. after tier upgrade)."""
	logger.info(
		"Report target posting requested: job_id=%s uid=%s index=%s",
		job_id,
		current_user.uid,
		payload.target_posting_index,
	)
	try:
		result = set_report_target_posting(
			job_id,
			current_user.uid,
			payload.target_posting_index,
		)
	except ReportUpgradeError as exc:
		logger.info(
			"Report target posting rejected: job_id=%s uid=%s reason=%s",
			job_id,
			current_user.uid,
			exc,
		)
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
	except Exception as exc:
		logger.exception("Failed to save report target posting: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to save target posting selection.",
		) from exc

	return ReportTargetPostingResponse(**result)


@router.post("/{job_id}/share", response_model=ReportShareResponse)
def share_report_route(
	job_id: str,
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportShareResponse:
	"""Generate or return a share token for a report."""
	logger.info("Report share requested: job_id=%s uid=%s", job_id, current_user.uid)
	try:
		result = generate_report_share_token(job_id, current_user.uid)
	except ReportShareError as exc:
		logger.info(
			"Report share rejected: job_id=%s uid=%s reason=%s",
			job_id,
			current_user.uid,
			exc,
		)
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
	except Exception as exc:
		logger.exception("Failed to generate share token: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to generate share link.",
		) from exc

	return ReportShareResponse(**result)


@router.get("/{job_id}", response_model=ReportStatusResponse)
def get_report_status(
	job_id: str,
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportStatusResponse:
	"""Return current status based on the report-tracking table."""
	logger.info("Report status requested: job_id=%s uid=%s", job_id, current_user.uid)
	try:
		snapshot = get_report_snapshot(job_id, current_user.uid)
	except Exception as exc:
		logger.exception("Failed to read report status: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to read report status from PostgreSQL.",
		) from exc

	if snapshot is None:
		logger.warning("Report status not found: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail=f"Unknown job_id '{job_id}'.",
		)

	logger.info(
		"Report status response: job_id=%s status=%s stage=%s report_available=%s",
		job_id,
		snapshot["status"],
		snapshot["stage"],
		snapshot["report_available"],
	)

	return ReportStatusResponse(
		job_id=job_id,
		status=snapshot["status"],
		stage=snapshot["stage"],
		report_available=snapshot["report_available"],
		poll_after_seconds=5,
	)


@router.get("/{job_id}/content", response_model=ReportContentResponse)
def get_report_content_route(
	job_id: str,
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> ReportContentResponse:
	"""Return persisted report_json content for rendering the report page."""
	logger.info("Report content requested: job_id=%s uid=%s", job_id, current_user.uid)
	try:
		snapshot = get_report_content(job_id, current_user.uid)
	except Exception as exc:
		logger.exception("Failed to read report content: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to read report content from PostgreSQL.",
		) from exc

	if snapshot is None:
		logger.warning("Report content not found: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail=f"Unknown job_id '{job_id}'.",
		)

	if snapshot.get("expired"):
		expires_at = snapshot.get("expires_at")
		expires_label = expires_at.isoformat() if expires_at else "unknown"
		raise HTTPException(
			status_code=status.HTTP_410_GONE,
			detail=f"This report expired on {expires_label}. Generate a new report to continue.",
		)

	report_json = snapshot.get("report_json")
	if not isinstance(report_json, dict) or not report_json:
		logger.warning("Report content empty or not ready: job_id=%s status=%s stage=%s", job_id, snapshot.get("status"), snapshot.get("stage"))
		raise HTTPException(
			status_code=status.HTTP_409_CONFLICT,
			detail="Report content is not available yet for this job.",
		)

	report_tier = normalize_report_tier(str(snapshot.get("report_tier") or "trial"))
	filtered_report_json = filter_report_json_for_tier(report_json, report_tier)

	logger.info("Report content response: job_id=%s keys=%s tier=%s", job_id, sorted(filtered_report_json.keys()), report_tier)
	source_documents = snapshot.get("source_documents")
	if report_tier == "trial":
		source_documents = None
	elif source_documents is not None and not isinstance(source_documents, dict):
		source_documents = None
	return ReportContentResponse(
		job_id=job_id,
		status=snapshot["status"],
		stage=snapshot["stage"],
		report_json=filtered_report_json,
		source_documents=source_documents,
	)


@router.post("/{job_id}/generate", response_model=PremiumSectionsGenerateResponse)
@limiter.limit("30/hour")
@limiter.limit("6/hour", key_func=job_rate_limit_key)
def generate_all_premium_sections_route(
	request: Request,
	job_id: str,
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> PremiumSectionsGenerateResponse:
	"""Generate all premium sections unlocked by the report's current tier."""
	logger.info("Premium batch generate requested: job_id=%s uid=%s", job_id, current_user.uid)
	try:
		snapshot = get_report_content(job_id, current_user.uid)
	except Exception as exc:
		logger.exception("Failed to load report for premium generation: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to read report content from PostgreSQL.",
		) from exc

	if snapshot is None:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Unknown job_id '{job_id}'.")

	if snapshot.get("expired"):
		raise HTTPException(status_code=status.HTTP_410_GONE, detail="This report has expired.")

	report_tier = normalize_report_tier(str(snapshot.get("report_tier") or "trial"))
	section_keys = ordered_sections_for_tier(report_tier)
	if not section_keys:
		raise HTTPException(
			status_code=status.HTTP_402_PAYMENT_REQUIRED,
			detail="This report tier does not include premium sections.",
		)

	try:
		sections = generate_premium_sections_for_job(job_id, section_keys, user_uid=current_user.uid)
	except PremiumSectionError as exc:
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
	except Exception as exc:
		logger.exception("Failed to generate premium sections: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to generate premium sections.",
		) from exc

	return PremiumSectionsGenerateResponse(job_id=job_id, report_tier=report_tier, sections=sections)


@router.post("/{job_id}/generate/{section_route}", response_model=PremiumSectionGenerateResponse)
@limiter.limit("60/hour")
@limiter.limit("12/hour", key_func=job_rate_limit_key)
def generate_premium_section_route(
	request: Request,
	job_id: str,
	section_route: str,
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> PremiumSectionGenerateResponse:
	"""Generate one premium section on demand when a tier unlocks it."""
	logger.info(
		"Premium section generate requested: job_id=%s section=%s uid=%s",
		job_id,
		section_route,
		current_user.uid,
	)
	try:
		section_key = normalize_section_route(section_route)
		snapshot = get_report_content(job_id, current_user.uid)
	except PremiumSectionError as exc:
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
	except Exception as exc:
		logger.exception("Failed to load report for premium generation: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to read report content from PostgreSQL.",
		) from exc

	if snapshot is None:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Unknown job_id '{job_id}'.")

	if snapshot.get("expired"):
		raise HTTPException(status_code=status.HTTP_410_GONE, detail="This report has expired.")

	report_tier = normalize_report_tier(str(snapshot.get("report_tier") or "trial"))
	try:
		from api.services.premium_sections import assert_section_access

		assert_section_access(report_tier, section_key)
		results = generate_premium_sections_for_job(job_id, [section_key], user_uid=current_user.uid)
	except PremiumSectionError as exc:
		raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
	except Exception as exc:
		logger.exception("Failed to generate premium section: job_id=%s section=%s", job_id, section_key)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to generate premium section.",
		) from exc

	record = results.get(section_key, {})
	return PremiumSectionGenerateResponse(
		job_id=job_id,
		section=section_key,
		status=str(record.get("status", "unknown")),
		generated_at=record.get("generated_at") if isinstance(record.get("generated_at"), str) else None,
		source=record.get("source") if isinstance(record.get("source"), str) else None,
		content=record.get("content") if isinstance(record.get("content"), dict) else None,
		error=record.get("error") if isinstance(record.get("error"), str) else None,
	)


def _resolve_pdf_download_access(
	job_id: str,
	current_user: AuthenticatedUser,
	preview_tier: str | None,
) -> dict:
	"""Return tier access metadata for a PDF download or raise HTTPException."""
	try:
		access = get_report_access(job_id, current_user.uid)
	except Exception as exc:
		logger.exception("Failed to load report access for download: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to read report access metadata from PostgreSQL.",
		) from exc

	if access is None:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail=f"Unknown job_id '{job_id}'.",
		)

	pdf_access = access
	if preview_tier and is_admin_user(current_user.uid, current_user.email):
		try:
			normalized_preview = normalize_report_tier(preview_tier)
		except ValueError as exc:
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail=str(exc),
			) from exc
		pdf_access = {
			**access,
			**build_access_map(normalized_preview),
			"report_tier": normalized_preview,
		}

	if pdf_access.get("expired"):
		expires_at = access.get("expires_at")
		expires_label = expires_at if isinstance(expires_at, str) else "unknown"
		raise HTTPException(
			status_code=status.HTTP_410_GONE,
			detail=f"This report expired on {expires_label}. Generate a new report to continue.",
		)

	if not pdf_access.get("pdf_download"):
		raise HTTPException(
			status_code=status.HTTP_402_PAYMENT_REQUIRED,
			detail="PDF download requires Mid tier or above. Browser print (Cmd+P) breaks layout — upgrade for a formatted PDF.",
		)

	return pdf_access


def _pdf_download_response(job_id: str, pdf_bytes: bytes, report_tier: str) -> Response:
	filename = f"revue-report-{job_id}.pdf"
	encoded_filename = quote(filename)
	return Response(
		content=pdf_bytes,
		media_type="application/pdf",
		headers={
			"Content-Disposition": f'attachment; filename*=UTF-8\'\'{encoded_filename}',
			"X-Report-Tier": report_tier,
		},
	)


@router.api_route("/{job_id}/download", methods=["GET", "POST"])
@limiter.limit("20/hour")
async def download_report(
	request: Request,
	job_id: str,
	preview_tier: str | None = Query(default=None),
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> Response:
	"""Generate a formatted PDF from stored report content (structured JSON POST) or DB snapshot (GET)."""
	logger.info(
		"Report PDF download requested: job_id=%s uid=%s preview_tier=%s method=%s",
		job_id,
		current_user.uid,
		preview_tier,
		request.method,
	)

	pdf_access = _resolve_pdf_download_access(job_id, current_user, preview_tier)
	report_tier = str(pdf_access.get("report_tier", "unknown"))

	if request.method == "POST":
		settings = get_settings()
		raw_body = await request.body()
		if len(raw_body) > settings.max_request_body_bytes:
			raise HTTPException(
				status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
				detail=f"PDF payload exceeds the maximum size of {settings.max_request_body_bytes} bytes.",
			)

		try:
			payload = ReportPdfDocument.model_validate_json(raw_body)
		except ValidationError as exc:
			logger.warning("Invalid PDF payload for job_id=%s: %s", job_id, exc.errors())
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail="PDF download requires a valid structured report payload.",
			) from exc

		if payload.job_id != job_id:
			raise HTTPException(
				status_code=status.HTTP_400_BAD_REQUEST,
				detail="PDF payload job_id does not match the requested report.",
			)

		try:
			html_content = build_merged_report_pdf_html(payload)
			pdf_bytes = render_report_pdf(html_content)
		except Exception as exc:
			logger.exception("Failed to render structured report PDF: job_id=%s", job_id)
			raise HTTPException(
				status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
				detail="Unable to generate report PDF.",
			) from exc

		return _pdf_download_response(job_id, pdf_bytes, report_tier)

	try:
		snapshot = get_report_content(job_id, current_user.uid)
	except Exception as exc:
		logger.exception("Failed to read report content for download: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to read report content from PostgreSQL.",
		) from exc

	if snapshot is None:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail=f"Unknown job_id '{job_id}'.",
		)

	report_json = snapshot.get("report_json")
	if not isinstance(report_json, dict) or not report_json:
		raise HTTPException(
			status_code=status.HTTP_409_CONFLICT,
			detail="Report content is not available yet for this job.",
		)

	source_documents = snapshot.get("source_documents")
	if source_documents is not None and not isinstance(source_documents, dict):
		source_documents = None

	try:
		pdf_bytes = generate_report_pdf_bytes(
			job_id=job_id,
			status=str(snapshot.get("status", "unknown")),
			stage=str(snapshot.get("stage", "unknown")),
			report_json=report_json,
			access=pdf_access,
			source_documents=source_documents,
		)
	except Exception as exc:
		logger.exception("Failed to generate report PDF: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to generate report PDF.",
		) from exc

	return _pdf_download_response(job_id, pdf_bytes, report_tier)


@router.get("/{job_id}/resume-file")
def get_report_resume_file(
	job_id: str,
	current_user: AuthenticatedUser = Depends(get_current_user),
) -> Response:
	"""Return the uploaded resume PDF file for embedding in report exports."""
	logger.info("Resume file requested for report: job_id=%s uid=%s", job_id, current_user.uid)
	try:
		resume_file = get_resume_file(job_id, current_user.uid)
	except Exception as exc:
		logger.exception("Failed to load resume file for report: job_id=%s", job_id)
		raise HTTPException(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			detail="Unable to load resume file from PostgreSQL.",
		) from exc

	if resume_file is None:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			detail=f"No uploaded resume found for job_id '{job_id}'.",
		)

	filename = resume_file["filename"]
	encoded_filename = quote(filename)
	return Response(
		content=resume_file["file_data"],
		media_type=resume_file["content_type"],
		headers={
			"Content-Disposition": f"inline; filename*=UTF-8''{encoded_filename}",
		},
	)