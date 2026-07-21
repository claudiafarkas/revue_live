"""Admin-only API routes (env allowlist, 404 for unauthorized)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.schemas.admin import (
    AdminAuditLogItem,
    AdminAuditLogResponse,
    AdminCreditTransactionItem,
    AdminCreditTransactionsResponse,
    AdminDashboardResponse,
    AdminGrantCreditsRequest,
    AdminGrantCreditsResponse,
    AdminPipelineFailureItem,
    AdminPipelineStatsResponse,
    AdminReportItem,
    AdminReportsResponse,
    AdminUserSearchResponse,
    AdminUserSearchResult,
)
from api.services.admin import is_admin_user
from api.services.admin_audit import list_admin_audit_log, log_admin_action
from api.services.admin_queries import (
    get_admin_dashboard_metrics,
    list_all_credit_transactions,
    list_all_reports,
    list_pipeline_failures,
    search_users,
)
from api.services.auth import AuthenticatedUser, get_current_user
from api.services.credits import AdminGrantError, admin_grant_credits

router = APIRouter(prefix="/admin", tags=["admin"])
logger = logging.getLogger(__name__)


def require_admin(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    """Return the current user when they are an env-configured admin; otherwise 404."""
    if not is_admin_user(current_user.uid, current_user.email):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return current_user


@router.get("/dashboard", response_model=AdminDashboardResponse)
def admin_dashboard_route(
    _admin: AuthenticatedUser = Depends(require_admin),
) -> AdminDashboardResponse:
    """Aggregate platform metrics for the admin dashboard."""
    try:
        metrics = get_admin_dashboard_metrics()
    except Exception:
        logger.exception("Failed to load admin dashboard metrics")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to load dashboard metrics.",
        ) from None
    return AdminDashboardResponse(**metrics)


@router.get("/users/search", response_model=AdminUserSearchResponse)
def admin_search_users_route(
    q: str = Query(..., min_length=1, max_length=200),
    limit: int = Query(20, ge=1, le=100),
    _admin: AuthenticatedUser = Depends(require_admin),
) -> AdminUserSearchResponse:
    """Search users by email or uid fragment."""
    try:
        items = search_users(query=q, limit=limit)
    except Exception:
        logger.exception("Admin user search failed: q=%s", q)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to search users.",
        ) from None
    return AdminUserSearchResponse(items=[AdminUserSearchResult(**item) for item in items])


@router.post("/users/{user_uid}/grant-credits", response_model=AdminGrantCreditsResponse)
def admin_grant_credits_route(
    user_uid: str,
    payload: AdminGrantCreditsRequest,
    admin: AuthenticatedUser = Depends(require_admin),
) -> AdminGrantCreditsResponse:
    """Manually grant credits to a user."""
    try:
        result = admin_grant_credits(
            target_user_uid=user_uid,
            amount=payload.amount,
            description=payload.description,
        )
    except AdminGrantError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except Exception:
        logger.exception("Admin credit grant failed: target=%s", user_uid)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to grant credits.",
        ) from None

    log_admin_action(
        admin_uid=admin.uid,
        admin_email=admin.email,
        action="grant_credits",
        target_user_uid=user_uid,
        details={
            "amount": payload.amount,
            "description": payload.description,
            "new_balance": result["credit_balance"],
        },
    )

    return AdminGrantCreditsResponse(
        user_uid=user_uid,
        amount_granted=payload.amount,
        credit_balance=result["credit_balance"],
    )


@router.get("/reports", response_model=AdminReportsResponse)
def admin_list_reports_route(
    limit: int = Query(100, ge=1, le=500),
    _admin: AuthenticatedUser = Depends(require_admin),
) -> AdminReportsResponse:
    """List reports across all users."""
    try:
        items = list_all_reports(limit=limit)
    except Exception:
        logger.exception("Admin report list failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to load reports.",
        ) from None
    return AdminReportsResponse(items=[AdminReportItem(**item) for item in items])


@router.get("/credit-transactions", response_model=AdminCreditTransactionsResponse)
def admin_credit_transactions_route(
    limit: int = Query(100, ge=1, le=500),
    _admin: AuthenticatedUser = Depends(require_admin),
) -> AdminCreditTransactionsResponse:
    """List credit transactions across all users."""
    try:
        items = list_all_credit_transactions(limit=limit)
    except Exception:
        logger.exception("Admin credit transaction list failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to load credit transactions.",
        ) from None
    return AdminCreditTransactionsResponse(
        items=[AdminCreditTransactionItem(**item) for item in items],
    )


@router.get("/pipeline-stats", response_model=AdminPipelineStatsResponse)
def admin_pipeline_stats_route(
    limit: int = Query(50, ge=1, le=200),
    _admin: AuthenticatedUser = Depends(require_admin),
) -> AdminPipelineStatsResponse:
    """Return pipeline failures and average processing time."""
    try:
        stats = list_pipeline_failures(limit=limit)
    except Exception:
        logger.exception("Admin pipeline stats failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to load pipeline stats.",
        ) from None
    return AdminPipelineStatsResponse(
        failures=[AdminPipelineFailureItem(**item) for item in stats["failures"]],
        avg_processing_seconds=stats["avg_processing_seconds"],
        completed_report_count=stats["completed_report_count"],
    )


@router.get("/audit-log", response_model=AdminAuditLogResponse)
def admin_audit_log_route(
    limit: int = Query(100, ge=1, le=500),
    _admin: AuthenticatedUser = Depends(require_admin),
) -> AdminAuditLogResponse:
    """Return recent admin audit log entries."""
    try:
        items = list_admin_audit_log(limit=limit)
    except Exception:
        logger.exception("Admin audit log load failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to load audit log.",
        ) from None
    return AdminAuditLogResponse(items=[AdminAuditLogItem(**item) for item in items])
