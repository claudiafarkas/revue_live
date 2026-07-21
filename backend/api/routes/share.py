"""Routes for public shared report views."""

import logging

from fastapi import APIRouter, HTTPException, Request, status

from api.schemas.share import SharedReportOverview, SharedReportResponse
from api.services.database import get_shared_report_by_token
from api.services.rate_limit import limiter
from api.services.report_share import build_shared_overview

router = APIRouter(prefix="/share", tags=["share"])
logger = logging.getLogger(__name__)


@router.get("/{token}", response_model=SharedReportResponse)
@limiter.limit("120/hour")
def get_shared_report_route(request: Request, token: str) -> SharedReportResponse:
    """Return overview-only report content for a public share link."""
    logger.info("Shared report requested")
    try:
        snapshot = get_shared_report_by_token(token)
    except Exception as exc:
        logger.exception("Failed to load shared report")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to load shared report.",
        ) from exc

    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This share link is invalid or has expired.",
        )

    if snapshot.get("expired"):
        expires_at = snapshot.get("expires_at")
        expires_label = expires_at.isoformat() if expires_at else "unknown"
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail=f"This shared report expired on {expires_label}.",
        )

    report_json = snapshot.get("report_json")
    if not isinstance(report_json, dict) or not report_json:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Shared report content is not available yet.",
        )

    overview = build_shared_overview(report_json)
    return SharedReportResponse(
        job_id=snapshot["job_id"],
        status=snapshot["status"],
        stage=snapshot["stage"],
        overview=SharedReportOverview(**overview),
    )
