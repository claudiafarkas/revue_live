"""Read-only admin aggregation queries."""

from __future__ import annotations

import logging
from typing import Any

import psycopg

from api.services.database import connection_string

logger = logging.getLogger(__name__)


def _users_table_exists(cur: psycopg.Cursor[Any]) -> bool:
    cur.execute(
        """
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = current_schema()
          AND table_name = 'users';
        """
    )
    return cur.fetchone() is not None


def get_admin_dashboard_metrics() -> dict[str, Any]:
    """Return aggregate metrics for the admin dashboard."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM user_credits;")
            total_users = int(cur.fetchone()[0])

            cur.execute(
                """
                SELECT COUNT(*)
                FROM reports
                WHERE report_json IS NOT NULL
                  AND generated_at >= CURRENT_DATE;
                """
            )
            reports_today = int(cur.fetchone()[0])

            cur.execute(
                """
                SELECT COUNT(*)
                FROM reports
                WHERE report_json IS NOT NULL
                  AND generated_at >= date_trunc('week', CURRENT_DATE AT TIME ZONE 'UTC');
                """
            )
            reports_this_week = int(cur.fetchone()[0])

            cur.execute(
                """
                SELECT COALESCE(SUM(amount), 0)
                FROM credit_transactions
                WHERE transaction_type = 'purchase'
                  AND amount > 0;
                """
            )
            credits_purchased = int(cur.fetchone()[0])

            cur.execute(
                """
                SELECT COUNT(DISTINCT user_uid)
                FROM reports
                WHERE report_tier = 'trial'
                  AND status = 'completed'
                  AND report_json IS NOT NULL;
                """
            )
            trial_users = int(cur.fetchone()[0])

            cur.execute(
                """
                SELECT COUNT(DISTINCT user_uid)
                FROM reports
                WHERE report_tier <> 'trial'
                  AND status = 'completed'
                  AND report_json IS NOT NULL;
                """
            )
            paid_report_users = int(cur.fetchone()[0])

            cur.execute(
                """
                SELECT COUNT(DISTINCT t.user_uid)
                FROM reports t
                INNER JOIN reports p
                    ON p.user_uid = t.user_uid
                   AND p.report_tier <> 'trial'
                   AND p.status = 'completed'
                   AND p.report_json IS NOT NULL
                WHERE t.report_tier = 'trial'
                  AND t.status = 'completed'
                  AND t.report_json IS NOT NULL;
                """
            )
            trial_to_paid_users = int(cur.fetchone()[0])

    conversion_rate = round(trial_to_paid_users / trial_users, 4) if trial_users > 0 else None

    return {
        "total_users": total_users,
        "reports_today": reports_today,
        "reports_this_week": reports_this_week,
        "credits_purchased": credits_purchased,
        "credit_revenue_note": "Stripe revenue available in Stripe dashboard once Phase 7 billing is live.",
        "trial_users": trial_users,
        "paid_report_users": paid_report_users,
        "trial_to_paid_users": trial_to_paid_users,
        "trial_to_paid_conversion_rate": conversion_rate,
    }


def search_users(*, query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Search users by email or uid fragment."""
    normalized = query.strip().lower()
    if not normalized:
        return []

    pattern = f"%{normalized}%"

    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            legacy_users_sql = ""
            legacy_params: tuple[Any, ...] = ()
            if _users_table_exists(cur):
                legacy_users_sql = """
                    UNION
                    SELECT user_id AS user_uid, email
                    FROM users
                    WHERE LOWER(user_id) LIKE %s
                       OR LOWER(email) LIKE %s
                """
                legacy_params = (pattern, pattern)

            cur.execute(
                f"""
                WITH matched AS (
                    SELECT DISTINCT user_uid, email
                    FROM user_profiles
                    WHERE LOWER(user_uid) LIKE %s
                       OR LOWER(COALESCE(email, '')) LIKE %s
                    {legacy_users_sql}
                    UNION
                    SELECT DISTINCT user_uid, NULL::TEXT AS email
                    FROM user_credits
                    WHERE LOWER(user_uid) LIKE %s
                )
                SELECT
                    m.user_uid,
                    COALESCE(m.email, up.email) AS email,
                    uc.free_reports_remaining,
                    uc.credit_balance,
                    uc.updated_at
                FROM matched m
                LEFT JOIN user_profiles up ON up.user_uid = m.user_uid
                LEFT JOIN user_credits uc ON uc.user_uid = m.user_uid
                ORDER BY uc.updated_at DESC NULLS LAST, m.user_uid ASC
                LIMIT %s;
                """,
                (pattern, pattern, *legacy_params, pattern, limit),
            )
            rows = cur.fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        items.append(
            {
                "user_uid": row[0],
                "email": row[1],
                "free_reports_remaining": int(row[2]) if row[2] is not None else 0,
                "credit_balance": int(row[3]) if row[3] is not None else 0,
                "updated_at": row[4].isoformat() if row[4] else None,
            }
        )
    return items


def list_all_reports(*, limit: int = 100) -> list[dict[str, Any]]:
    """Return global report list for admin."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            users_join = ""
            email_expr = "up.email"
            if _users_table_exists(cur):
                users_join = "LEFT JOIN users u ON u.user_id = r.user_uid"
                email_expr = "COALESCE(up.email, u.email)"

            cur.execute(
                f"""
                SELECT
                    r.job_id,
                    r.user_uid,
                    {email_expr} AS email,
                    r.report_tier,
                    r.status,
                    r.stage,
                    r.report_json,
                    r.expires_at,
                    r.generated_at,
                    r.created_at,
                    r.updated_at
                FROM reports r
                LEFT JOIN user_profiles up ON up.user_uid = r.user_uid
                {users_join}
                ORDER BY COALESCE(r.generated_at, r.updated_at, r.created_at) DESC
                LIMIT %s;
                """,
                (limit,),
            )
            rows = cur.fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        report_json = row[6] if isinstance(row[6], dict) else {}
        summary = report_json.get("summary") if isinstance(report_json.get("summary"), dict) else {}
        items.append(
            {
                "job_id": row[0],
                "user_uid": row[1],
                "email": row[2],
                "report_tier": row[3],
                "status": row[4],
                "stage": row[5],
                "llm_enhanced": summary.get("llm_enhanced"),
                "llm_status": summary.get("llm_status"),
                "llm_model": summary.get("llm_model"),
                "match_score": summary.get("match_score"),
                "expires_at": row[7].isoformat() if row[7] else None,
                "generated_at": row[8].isoformat() if row[8] else None,
                "created_at": row[9].isoformat() if row[9] else None,
                "updated_at": row[10].isoformat() if row[10] else None,
            }
        )
    return items


def list_all_credit_transactions(*, limit: int = 100) -> list[dict[str, Any]]:
    """Return global credit transaction log for admin."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            users_join = ""
            email_expr = "up.email"
            if _users_table_exists(cur):
                users_join = "LEFT JOIN users u ON u.user_id = ct.user_uid"
                email_expr = "COALESCE(up.email, u.email)"

            cur.execute(
                f"""
                SELECT
                    ct.id,
                    ct.user_uid,
                    {email_expr} AS email,
                    ct.amount,
                    ct.transaction_type,
                    ct.bundle_id,
                    ct.report_job_id,
                    ct.description,
                    ct.created_at
                FROM credit_transactions ct
                LEFT JOIN user_profiles up ON up.user_uid = ct.user_uid
                {users_join}
                ORDER BY ct.created_at DESC
                LIMIT %s;
                """,
                (limit,),
            )
            rows = cur.fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        items.append(
            {
                "id": int(row[0]),
                "user_uid": row[1],
                "email": row[2],
                "amount": int(row[3]),
                "transaction_type": row[4],
                "bundle_id": row[5],
                "report_job_id": row[6],
                "description": row[7],
                "created_at": row[8].isoformat() if row[8] else "",
            }
        )
    return items


def list_pipeline_failures(*, limit: int = 50) -> dict[str, Any]:
    """Return failed pipeline jobs and average processing time for completed reports."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            users_join = ""
            email_expr = "up.email"
            if _users_table_exists(cur):
                users_join = "LEFT JOIN users u ON u.user_id = r.user_uid"
                email_expr = "COALESCE(up.email, u.email)"

            cur.execute(
                f"""
                SELECT
                    r.job_id,
                    r.user_uid,
                    {email_expr} AS email,
                    r.report_tier,
                    r.status,
                    r.stage,
                    r.created_at,
                    r.updated_at
                FROM reports r
                LEFT JOIN user_profiles up ON up.user_uid = r.user_uid
                {users_join}
                WHERE r.status = 'failed'
                   OR r.stage = 'pipeline_failed'
                ORDER BY r.updated_at DESC NULLS LAST
                LIMIT %s;
                """,
                (limit,),
            )
            failure_rows = cur.fetchall()

            cur.execute(
                """
                SELECT
                    AVG(EXTRACT(EPOCH FROM (generated_at - created_at))) AS avg_seconds,
                    COUNT(*) AS completed_count
                FROM reports
                WHERE status = 'completed'
                  AND generated_at IS NOT NULL
                  AND created_at IS NOT NULL;
                """
            )
            timing_row = cur.fetchone()

    failures: list[dict[str, Any]] = []
    for row in failure_rows:
        failures.append(
            {
                "job_id": row[0],
                "user_uid": row[1],
                "email": row[2],
                "report_tier": row[3],
                "status": row[4],
                "stage": row[5],
                "created_at": row[6].isoformat() if row[6] else None,
                "updated_at": row[7].isoformat() if row[7] else None,
            }
        )

    avg_seconds = float(timing_row[0]) if timing_row and timing_row[0] is not None else None
    completed_count = int(timing_row[1]) if timing_row else 0

    return {
        "failures": failures,
        "avg_processing_seconds": round(avg_seconds, 2) if avg_seconds is not None else None,
        "completed_report_count": completed_count,
    }
