"""User credits, workflow eligibility, and tier consumption helpers."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import psycopg

from api.services.database import connection_string
from api.services.admin import is_admin_user
from api.services.on_demand_llm import trigger_on_demand_llm
from api.services.tiers import (
    TRIAL_REPORTS_INCLUDED,
    ReportTier,
    TIER_CREDIT_COST,
    build_access_map,
    get_posting_limits,
    normalize_report_tier,
    tier_rank,
    upgrade_credit_delta,
    validate_posting_count,
)

logger = logging.getLogger(__name__)


class WorkflowEligibilityError(Exception):
    """Raised when a user cannot start a workflow at the requested tier."""

    def __init__(self, message: str, *, status_code: int = 402) -> None:
        super().__init__(message)
        self.status_code = status_code


class CreditConsumptionError(Exception):
    """Raised when credits cannot be consumed for a workflow."""

    def __init__(self, message: str, *, status_code: int = 402) -> None:
        super().__init__(message)
        self.status_code = status_code


class ReportUpgradeError(Exception):
    """Raised when a report cannot be upgraded."""

    def __init__(self, message: str, *, status_code: int = 402) -> None:
        super().__init__(message)
        self.status_code = status_code


class ReportShareError(Exception):
    """Raised when a share link cannot be generated."""

    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


class AdminGrantError(Exception):
    """Raised when an admin credit grant cannot be applied."""

    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class UserCreditsSnapshot:
    """Current credits state for a user."""

    user_uid: str
    free_reports_remaining: int
    credit_balance: int
    trial_reports_included: int = TRIAL_REPORTS_INCLUDED


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def compute_expires_at(report_tier: ReportTier, *, generated_at: datetime | None = None) -> datetime | None:
    """Return report expiry timestamp for a tier."""
    if report_tier in {"trial", "premium"}:
        return None
    anchor = generated_at or _utc_now()
    return anchor + timedelta(days=30)


def ensure_user_credits_row(user_uid: str) -> UserCreditsSnapshot:
    """Create a user_credits row when missing and return the current snapshot."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO user_credits (user_uid)
                VALUES (%s)
                ON CONFLICT (user_uid) DO NOTHING;
                """,
                (user_uid,),
            )
            cur.execute(
                """
                SELECT free_reports_remaining, credit_balance
                FROM user_credits
                WHERE user_uid = %s;
                """,
                (user_uid,),
            )
            row = cur.fetchone()

    if row is None:
        raise RuntimeError(f"Unable to initialize credits row for user_uid={user_uid}")

    return UserCreditsSnapshot(
        user_uid=user_uid,
        free_reports_remaining=int(row[0]),
        credit_balance=int(row[1]),
    )


def apply_admin_trial_override(snapshot: UserCreditsSnapshot, *, enabled: bool) -> UserCreditsSnapshot:
    """Restore full trial allowance for admin users without mutating stored credits."""
    if not enabled:
        return snapshot

    return UserCreditsSnapshot(
        user_uid=snapshot.user_uid,
        free_reports_remaining=snapshot.trial_reports_included,
        credit_balance=snapshot.credit_balance,
        trial_reports_included=TRIAL_REPORTS_INCLUDED,
    )


def get_user_credits_snapshot(user_uid: str, *, email: str | None = None) -> UserCreditsSnapshot:
    """Return credits snapshot, creating the default row when needed."""
    snapshot = ensure_user_credits_row(user_uid)
    return apply_admin_trial_override(snapshot, enabled=is_admin_user(user_uid, email))


def check_workflow_eligibility(
    user_uid: str,
    workflow_tier: ReportTier,
    *,
    email: str | None = None,
) -> UserCreditsSnapshot:
    """Validate that a user can start a workflow at the requested tier."""
    snapshot = get_user_credits_snapshot(user_uid, email=email)
    required_credits = TIER_CREDIT_COST[workflow_tier]
    admin = is_admin_user(user_uid, email)

    if workflow_tier == "trial":
        if snapshot.free_reports_remaining <= 0 and not admin:
            raise WorkflowEligibilityError(
                "You have used all free trial reports. Choose Basic, Mid, or Premium to continue.",
            )
        return snapshot

    if admin:
        return snapshot

    if snapshot.credit_balance < required_credits:
        raise WorkflowEligibilityError(
            f"Insufficient credits for a {workflow_tier} report. "
            f"Requires {required_credits} credit(s); you have {snapshot.credit_balance}.",
        )

    return snapshot


@dataclass(frozen=True)
class CreditPurchaseResult:
    """Result of granting purchased credits from Stripe."""

    user_uid: str
    credits_granted: int
    credit_balance: int
    already_processed: bool


def grant_purchased_credits(
    user_uid: str,
    *,
    credits: int,
    product_id: str,
    description: str,
    stripe_session_id: str,
    stripe_event_id: str,
) -> CreditPurchaseResult:
    """Grant credits idempotently after a successful Stripe checkout session."""
    if credits <= 0:
        raise ValueError("credits must be positive")

    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO user_credits (user_uid)
                VALUES (%s)
                ON CONFLICT (user_uid) DO NOTHING;
                """,
                (user_uid,),
            )
            cur.execute(
                """
                INSERT INTO stripe_checkout_events (
                    stripe_event_id,
                    stripe_session_id,
                    user_uid,
                    product_id,
                    credits_granted
                )
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (stripe_event_id) DO NOTHING
                RETURNING stripe_event_id;
                """,
                (stripe_event_id, stripe_session_id, user_uid, product_id, credits),
            )
            inserted_event = cur.fetchone()
            if inserted_event is None:
                cur.execute(
                    """
                    SELECT credit_balance
                    FROM user_credits
                    WHERE user_uid = %s;
                    """,
                    (user_uid,),
                )
                balance_row = cur.fetchone()
                balance = int(balance_row[0]) if balance_row is not None else 0
                conn.commit()
                logger.info(
                    "Stripe checkout already processed: event_id=%s session_id=%s uid=%s",
                    stripe_event_id,
                    stripe_session_id,
                    user_uid,
                )
                return CreditPurchaseResult(
                    user_uid=user_uid,
                    credits_granted=0,
                    credit_balance=balance,
                    already_processed=True,
                )

            cur.execute(
                """
                UPDATE user_credits
                SET
                    credit_balance = credit_balance + %s,
                    updated_at = NOW()
                WHERE user_uid = %s
                RETURNING credit_balance;
                """,
                (credits, user_uid),
            )
            balance_row = cur.fetchone()
            if balance_row is None:
                raise RuntimeError(f"Unable to update credit balance for user_uid={user_uid}")

            bundle_id = product_id if product_id in {"job_search", "full_search"} else None
            cur.execute(
                """
                INSERT INTO credit_transactions (
                    user_uid,
                    amount,
                    transaction_type,
                    bundle_id,
                    description
                )
                VALUES (%s, %s, 'purchase', %s, %s);
                """,
                (user_uid, credits, bundle_id, description),
            )
            conn.commit()

    new_balance = int(balance_row[0])
    logger.info(
        "Granted purchased credits: uid=%s product_id=%s credits=%d balance=%d session_id=%s",
        user_uid,
        product_id,
        credits,
        new_balance,
        stripe_session_id,
    )
    return CreditPurchaseResult(
        user_uid=user_uid,
        credits_granted=credits,
        credit_balance=new_balance,
        already_processed=False,
    )


def build_workflow_start_payload(
    user_uid: str,
    workflow_tier: ReportTier,
    *,
    email: str | None = None,
) -> dict[str, Any]:
    """Return workflow start response fields after eligibility checks."""
    snapshot = check_workflow_eligibility(user_uid, workflow_tier, email=email)
    limits = get_posting_limits(workflow_tier)
    return {
        "workflow_tier": workflow_tier,
        "credit_cost": TIER_CREDIT_COST[workflow_tier],
        "posting_min": limits.min_count,
        "posting_max": limits.max_count,
        "free_reports_remaining": snapshot.free_reports_remaining,
        "credit_balance": snapshot.credit_balance,
        "trial_reports_included": snapshot.trial_reports_included,
    }


def consume_workflow_credits(user_uid: str, job_id: str, *, email: str | None = None) -> ReportTier:
    """Consume credits for a workflow once, setting report tier and expiry metadata."""
    admin = is_admin_user(user_uid, email)

    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT workflow_tier, credits_consumed
                FROM job_batches
                WHERE job_id = %s AND user_uid = %s;
                """,
                (job_id, user_uid),
            )
            batch_row = cur.fetchone()
            if batch_row is None:
                raise CreditConsumptionError("Unknown workflow for current user.", status_code=404)

            workflow_tier = normalize_report_tier(batch_row[0])
            credits_consumed = bool(batch_row[1])
            if credits_consumed:
                cur.execute(
                    """
                    SELECT report_tier
                    FROM reports
                    WHERE job_id = %s AND user_uid = %s;
                    """,
                    (job_id, user_uid),
                )
                report_row = cur.fetchone()
                if report_row is None:
                    raise CreditConsumptionError("Report tracking row missing for workflow.", status_code=500)
                return normalize_report_tier(report_row[0])

            cur.execute(
                """
                INSERT INTO user_credits (user_uid)
                VALUES (%s)
                ON CONFLICT (user_uid) DO NOTHING;
                """,
                (user_uid,),
            )

            if workflow_tier == "trial":
                if admin:
                    logger.info(
                        "Admin trial override: skipping free report decrement uid=%s job_id=%s",
                        user_uid,
                        job_id,
                    )
                else:
                    cur.execute(
                        """
                        UPDATE user_credits
                        SET
                            free_reports_remaining = free_reports_remaining - 1,
                            updated_at = NOW()
                        WHERE user_uid = %s
                          AND free_reports_remaining > 0
                        RETURNING free_reports_remaining;
                        """,
                        (user_uid,),
                    )
                    updated = cur.fetchone()
                    if updated is None:
                        raise CreditConsumptionError(
                            "No free trial reports remaining. Choose a paid report type to continue.",
                        )
                    amount = -1
                    transaction_type = "spend"
                    description = f"Trial report consumed for {job_id}"
                    cur.execute(
                        """
                        INSERT INTO credit_transactions (
                            user_uid,
                            amount,
                            transaction_type,
                            report_job_id,
                            description
                        )
                        VALUES (%s, %s, %s, %s, %s);
                        """,
                        (user_uid, amount, transaction_type, job_id, description),
                    )
            else:
                required_credits = TIER_CREDIT_COST[workflow_tier]
                if admin:
                    logger.info(
                        "Admin override: skipping paid credit deduction uid=%s job_id=%s workflow_tier=%s",
                        user_uid,
                        job_id,
                        workflow_tier,
                    )
                else:
                    cur.execute(
                        """
                        UPDATE user_credits
                        SET
                            credit_balance = credit_balance - %s,
                            updated_at = NOW()
                        WHERE user_uid = %s
                          AND credit_balance >= %s
                        RETURNING credit_balance;
                        """,
                        (required_credits, user_uid, required_credits),
                    )
                    updated = cur.fetchone()
                    if updated is None:
                        raise CreditConsumptionError(
                            f"Insufficient credits for a {workflow_tier} report.",
                        )
                    amount = -required_credits
                    transaction_type = "spend"
                    description = f"{workflow_tier} report consumed for {job_id}"

                    cur.execute(
                        """
                        INSERT INTO credit_transactions (
                            user_uid,
                            amount,
                            transaction_type,
                            report_job_id,
                            description
                        )
                        VALUES (%s, %s, %s, %s, %s);
                        """,
                        (user_uid, amount, transaction_type, job_id, description),
                    )

            expires_at = compute_expires_at(workflow_tier)
            cur.execute(
                """
                UPDATE job_batches
                SET credits_consumed = TRUE
                WHERE job_id = %s;
                """,
                (job_id,),
            )
            cur.execute(
                """
                UPDATE reports
                SET
                    report_tier = %s,
                    expires_at = %s,
                    updated_at = NOW()
                WHERE job_id = %s AND user_uid = %s;
                """,
                (workflow_tier, expires_at, job_id, user_uid),
            )

    logger.info(
        "Consumed workflow credits: job_id=%s user_uid=%s workflow_tier=%s",
        job_id,
        user_uid,
        workflow_tier,
    )
    return workflow_tier


def get_report_access(job_id: str, user_uid: str) -> dict[str, Any] | None:
    """Return access map and expiry metadata for a report."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT report_tier, expires_at, status
                FROM reports
                WHERE job_id = %s AND user_uid = %s;
                """,
                (job_id, user_uid),
            )
            row = cur.fetchone()

    if row is None:
        return None

    report_tier = normalize_report_tier(row[0])
    expires_at = row[1]
    status = row[2]
    expired = bool(expires_at and expires_at <= _utc_now())

    access = build_access_map(report_tier)
    access.update(
        {
            "job_id": job_id,
            "status": status,
            "expires_at": expires_at.isoformat() if expires_at else None,
            "expired": expired,
        }
    )
    return access


def upgrade_report_tier(
    job_id: str,
    user_uid: str,
    target_tier: ReportTier,
    *,
    email: str | None = None,
) -> dict[str, Any]:
    """Upgrade an existing report tier, deducting the credit difference."""
    admin = is_admin_user(user_uid, email)
    normalized_target = normalize_report_tier(target_tier)

    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT report_tier, expires_at, status
                FROM reports
                WHERE job_id = %s AND user_uid = %s;
                """,
                (job_id, user_uid),
            )
            row = cur.fetchone()
            if row is None:
                raise ReportUpgradeError("Unknown report for current user.", status_code=404)

            current_tier = normalize_report_tier(row[0])
            status = row[2]
            expires_at = row[1]
            if expires_at and expires_at <= _utc_now():
                raise ReportUpgradeError(
                    "This report has expired. Generate a new report to continue.",
                    status_code=410,
                )

            if tier_rank(normalized_target) <= tier_rank(current_tier):
                raise ReportUpgradeError(
                    f"Cannot upgrade from {current_tier} to {normalized_target}. Choose a higher tier.",
                    status_code=400,
                )

            credits_required = upgrade_credit_delta(current_tier, normalized_target)

            cur.execute(
                """
                INSERT INTO user_credits (user_uid)
                VALUES (%s)
                ON CONFLICT (user_uid) DO NOTHING;
                """,
                (user_uid,),
            )

            if admin:
                logger.info(
                    "Admin override: skipping upgrade credit deduction uid=%s job_id=%s target_tier=%s",
                    user_uid,
                    job_id,
                    normalized_target,
                )
                credit_balance = None
            else:
                cur.execute(
                    """
                    UPDATE user_credits
                    SET
                        credit_balance = credit_balance - %s,
                        updated_at = NOW()
                    WHERE user_uid = %s
                      AND credit_balance >= %s
                    RETURNING credit_balance;
                    """,
                    (credits_required, user_uid, credits_required),
                )
                updated = cur.fetchone()
                if updated is None:
                    raise ReportUpgradeError(
                        f"Insufficient credits to upgrade to {normalized_target}. "
                        f"Requires {credits_required} additional credit(s).",
                    )
                credit_balance = int(updated[0])

                cur.execute(
                    """
                    INSERT INTO credit_transactions (
                        user_uid,
                        amount,
                        transaction_type,
                        report_job_id,
                        description
                    )
                    VALUES (%s, %s, %s, %s, %s);
                    """,
                    (
                        user_uid,
                        -credits_required,
                        "upgrade",
                        job_id,
                        f"Upgraded report {job_id} from {current_tier} to {normalized_target}",
                    ),
                )

            new_expires_at = compute_expires_at(normalized_target)
            cur.execute(
                """
                UPDATE reports
                SET
                    report_tier = %s,
                    expires_at = %s,
                    updated_at = NOW()
                WHERE job_id = %s AND user_uid = %s;
                """,
                (normalized_target, new_expires_at, job_id, user_uid),
            )

    if credit_balance is None:
        snapshot = get_user_credits_snapshot(user_uid, email=email)
        credit_balance = snapshot.credit_balance

    trigger_on_demand_llm(job_id, current_tier, normalized_target)

    access = build_access_map(normalized_target)
    access.update(
        {
            "job_id": job_id,
            "status": status,
            "expires_at": new_expires_at.isoformat() if new_expires_at else None,
            "expired": False,
        }
    )

    logger.info(
        "Upgraded report tier: job_id=%s user_uid=%s from=%s to=%s credits_spent=%s",
        job_id,
        user_uid,
        current_tier,
        normalized_target,
        credits_required,
    )

    return {
        "job_id": job_id,
        "previous_tier": current_tier,
        "report_tier": normalized_target,
        "credits_spent": credits_required,
        "credit_balance": credit_balance,
        "access": access,
    }


def set_report_target_posting(
    job_id: str,
    user_uid: str,
    target_posting_index: int,
) -> dict[str, Any]:
    """Persist the primary posting index for a Premium report."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT report_tier, expires_at
                FROM reports
                WHERE job_id = %s AND user_uid = %s;
                """,
                (job_id, user_uid),
            )
            row = cur.fetchone()
            if row is None:
                raise ReportUpgradeError("Unknown report for current user.", status_code=404)

            report_tier = normalize_report_tier(row[0])
            expires_at = row[1]
            if expires_at and expires_at <= _utc_now():
                raise ReportUpgradeError(
                    "This report has expired. Generate a new report to continue.",
                    status_code=410,
                )

            if tier_rank(report_tier) < tier_rank("premium"):
                raise ReportUpgradeError(
                    "Target posting selection requires a Premium report.",
                    status_code=400,
                )

            cur.execute(
                """
                SELECT COUNT(*)
                FROM job_postings
                WHERE job_id = %s;
                """,
                (job_id,),
            )
            posting_count_row = cur.fetchone()
            posting_count = int(posting_count_row[0]) if posting_count_row else 0
            if posting_count == 0:
                raise ReportUpgradeError("This report has no saved job postings.", status_code=400)
            if target_posting_index >= posting_count:
                raise ReportUpgradeError(
                    f"target_posting_index must be between 0 and {posting_count - 1}.",
                    status_code=400,
                )

            cur.execute(
                """
                UPDATE job_batches
                SET target_posting_index = %s
                WHERE job_id = %s AND user_uid = %s;
                """,
                (target_posting_index, job_id, user_uid),
            )
            if cur.rowcount == 0:
                cur.execute(
                    """
                    INSERT INTO job_batches (job_id, user_uid, workflow_tier, target_posting_index)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (job_id)
                    DO UPDATE SET target_posting_index = EXCLUDED.target_posting_index;
                    """,
                    (job_id, user_uid, report_tier, target_posting_index),
                )

    logger.info(
        "Saved report target posting: job_id=%s user_uid=%s target_posting_index=%s",
        job_id,
        user_uid,
        target_posting_index,
    )
    return {
        "job_id": job_id,
        "target_posting_index": target_posting_index,
    }


def generate_report_share_token(job_id: str, user_uid: str) -> dict[str, str]:
    """Return an existing or newly created share token for a report."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT share_token, expires_at
                FROM reports
                WHERE job_id = %s AND user_uid = %s;
                """,
                (job_id, user_uid),
            )
            row = cur.fetchone()
            if row is None:
                raise ReportShareError("Unknown report for current user.", status_code=404)

            share_token = row[0]
            expires_at = row[1]
            if expires_at and expires_at <= _utc_now():
                raise ReportShareError(
                    "This report has expired. Generate a new report to share.",
                    status_code=410,
                )

            if share_token is None:
                share_token = uuid.uuid4()
                cur.execute(
                    """
                    UPDATE reports
                    SET
                        share_token = %s,
                        updated_at = NOW()
                    WHERE job_id = %s AND user_uid = %s;
                    """,
                    (share_token, job_id, user_uid),
                )

    token_str = str(share_token)
    return {
        "job_id": job_id,
        "share_token": token_str,
        "share_path": f"/share/{token_str}",
    }


def assert_posting_submission_allowed(workflow_tier: ReportTier, posting_count: int) -> None:
    """Validate posting count for a workflow tier."""
    validate_posting_count(workflow_tier, posting_count)


def admin_grant_credits(
    *,
    target_user_uid: str,
    amount: int,
    description: str | None = None,
) -> dict[str, int]:
    """Grant paid credits to a user and record an admin_grant ledger row."""
    normalized_uid = target_user_uid.strip()
    if not normalized_uid:
        raise AdminGrantError("User id is required.", status_code=400)
    if amount <= 0:
        raise AdminGrantError("Grant amount must be positive.", status_code=400)

    grant_description = description.strip() if isinstance(description, str) and description.strip() else f"Admin grant of {amount} credit(s)"

    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO user_credits (user_uid)
                VALUES (%s)
                ON CONFLICT (user_uid) DO NOTHING;
                """,
                (normalized_uid,),
            )
            cur.execute(
                """
                UPDATE user_credits
                SET
                    credit_balance = credit_balance + %s,
                    updated_at = NOW()
                WHERE user_uid = %s
                RETURNING credit_balance;
                """,
                (amount, normalized_uid),
            )
            row = cur.fetchone()
            if row is None:
                raise AdminGrantError("Unable to update user credits.", status_code=500)

            cur.execute(
                """
                INSERT INTO credit_transactions (
                    user_uid,
                    amount,
                    transaction_type,
                    description
                )
                VALUES (%s, %s, %s, %s);
                """,
                (normalized_uid, amount, "admin_grant", grant_description),
            )
            credit_balance = int(row[0])

    logger.info(
        "Admin granted credits: target_uid=%s amount=%s new_balance=%s",
        normalized_uid,
        amount,
        credit_balance,
    )
    return {"credit_balance": credit_balance}
