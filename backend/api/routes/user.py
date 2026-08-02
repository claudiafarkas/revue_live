"""Routes for user credits and workflow tier selection."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from api.schemas.account import (
    AbandonSignupRequest,
    AbandonSignupResponse,
    AccountDeleteResponse,
    SignupStatusResponse,
)
from api.schemas.credits import (
    CreditBundleResponse,
    CreditTransactionResponse,
    CreditTransactionsResponse,
    UserCreditsResponse,
    WorkflowStartRequest,
    WorkflowStartResponse,
)
from api.services.database import list_credit_transactions
from api.services.auth import AuthenticatedUser, get_current_user, require_verified_user
from api.services.admin import is_admin_user
from api.services.account_deletion import (
    AccountDeletionError,
    abandon_unverified_signup,
    delete_user_account,
    get_signup_status,
)
from api.services.credits import (
    WorkflowEligibilityError,
    build_workflow_start_payload,
    get_user_credits_snapshot,
)
from api.services.tiers import CREDIT_BUNDLES, normalize_report_tier
from api.services.rate_limit import limiter

router = APIRouter(prefix="/user", tags=["user"])
logger = logging.getLogger(__name__)


@router.get("/credits", response_model=UserCreditsResponse)
def get_user_credits_route(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UserCreditsResponse:
    """Return trial credits remaining and paid credit balance."""
    snapshot = get_user_credits_snapshot(current_user.uid, email=current_user.email)
    admin = is_admin_user(current_user.uid, current_user.email)
    trial_reports_used = 0 if admin else max(0, snapshot.trial_reports_included - snapshot.free_reports_remaining)
    return UserCreditsResponse(
        free_reports_remaining=snapshot.free_reports_remaining,
        credit_balance=snapshot.credit_balance,
        trial_reports_included=snapshot.trial_reports_included,
        trial_reports_used=trial_reports_used,
        is_admin=admin,
    )


@router.get("/bundles", response_model=list[CreditBundleResponse])
def list_credit_bundles_route() -> list[CreditBundleResponse]:
    """Return configured credit bundle definitions."""
    return [
        CreditBundleResponse(
            bundle_id=bundle.bundle_id,
            name=bundle.name,
            credits=bundle.credits,
            bonus_credits=bundle.bonus_credits,
            total_credits=bundle.total_credits,
            price_cents=bundle.price_cents,
            description=bundle.description,
        )
        for bundle in CREDIT_BUNDLES
    ]


@router.get("/transactions", response_model=CreditTransactionsResponse)
def list_credit_transactions_route(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CreditTransactionsResponse:
    """Return credit ledger rows for the authenticated user's account page."""
    try:
        items = list_credit_transactions(current_user.uid)
    except Exception:
        logger.exception("Failed to load credit transactions: uid=%s", current_user.uid)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to read credit transactions from PostgreSQL.",
        ) from None

    return CreditTransactionsResponse(
        items=[CreditTransactionResponse(**item) for item in items],
    )


@router.post("/workflow/start", response_model=WorkflowStartResponse)
def start_workflow_route(
    payload: WorkflowStartRequest,
    current_user: AuthenticatedUser = Depends(require_verified_user),
) -> WorkflowStartResponse:
    """Validate tier eligibility and return posting limits before job postings."""
    try:
        workflow_tier = normalize_report_tier(payload.workflow_tier)
        start_payload = build_workflow_start_payload(
            current_user.uid,
            workflow_tier,
            email=current_user.email,
        )
    except WorkflowEligibilityError as exc:
        logger.info(
            "Workflow start rejected: uid=%s tier=%s reason=%s",
            current_user.uid,
            payload.workflow_tier,
            exc,
        )
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    logger.info(
        "Workflow start accepted: uid=%s tier=%s credit_cost=%s",
        current_user.uid,
        start_payload["workflow_tier"],
        start_payload["credit_cost"],
    )
    return WorkflowStartResponse(**start_payload)


@router.get("/signup-status", response_model=SignupStatusResponse)
@limiter.limit("30/hour")
def signup_status_route(
    request: Request,
    email: str = Query(..., min_length=3, max_length=320),
) -> SignupStatusResponse:
    """Check whether an email is waiting on confirmation, already verified, or not found."""
    try:
        result = get_signup_status(email)
    except AccountDeletionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to check signup status: email=%s", email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to check signup status.",
        ) from exc

    return SignupStatusResponse(email=result["email"], status=result["status"])


@router.post("/abandon-signup", response_model=AbandonSignupResponse)
@limiter.limit("10/hour")
def abandon_signup_route(
    request: Request,
    payload: AbandonSignupRequest,
) -> AbandonSignupResponse:
    """Remove an unverified signup so the same email can register again."""
    logger.info("Abandon signup requested: email=%s", payload.email)
    try:
        result = abandon_unverified_signup(str(payload.email))
    except AccountDeletionError as exc:
        logger.info("Abandon signup rejected: email=%s reason=%s", payload.email, exc)
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to abandon signup: email=%s", payload.email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to clear this signup.",
        ) from exc

    return AbandonSignupResponse(
        email=result["email"],
        cleared=bool(result["cleared"]),
        detail=result.get(
            "detail",
            "We removed the unfinished signup for this email. You can create a fresh account now.",
        ),
    )


@router.delete("/account", response_model=AccountDeleteResponse)
def delete_account_route(
    current_user: AuthenticatedUser = Depends(require_verified_user),
) -> AccountDeleteResponse:
    """Permanently delete the authenticated user's account and stored data."""
    logger.info("Account deletion requested: uid=%s", current_user.uid)
    try:
        result = delete_user_account(current_user.uid, email=current_user.email)
    except AccountDeletionError as exc:
        logger.info("Account deletion rejected: uid=%s reason=%s", current_user.uid, exc)
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to delete account: uid=%s", current_user.uid)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete account.",
        ) from exc

    return AccountDeleteResponse(user_uid=result["user_uid"])
