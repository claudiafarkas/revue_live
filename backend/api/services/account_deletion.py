"""Delete user accounts and associated application data."""

from __future__ import annotations

import logging
import os
from typing import Any
from urllib import error, request

import psycopg

from api.services.admin import is_admin_user
from api.services.database import connection_string

logger = logging.getLogger(__name__)


class AccountDeletionError(Exception):
    """Raised when an account cannot be deleted."""

    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _delete_supabase_auth_user(user_uid: str) -> None:
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if not supabase_url or not service_role_key:
        raise AccountDeletionError(
            "Account deletion is not available right now. Please contact support.",
            status_code=503,
        )

    endpoint = f"{supabase_url}/auth/v1/admin/users/{user_uid}"
    req = request.Request(
        endpoint,
        headers={
            "Authorization": f"Bearer {service_role_key}",
            "apikey": service_role_key,
            "Accept": "application/json",
        },
        method="DELETE",
    )

    try:
        with request.urlopen(req, timeout=15) as resp:
            resp.read()
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        logger.warning(
            "Supabase auth user deletion failed: uid=%s status=%s body=%s",
            user_uid,
            exc.code,
            body,
        )
        if exc.code == 404:
            return
        raise AccountDeletionError(
            "Unable to delete your login account. Please try again or contact support.",
            status_code=502,
        ) from exc
    except (error.URLError, TimeoutError) as exc:
        logger.warning("Supabase auth user deletion unreachable: uid=%s reason=%s", user_uid, exc)
        raise AccountDeletionError(
            "Unable to reach authentication service. Please try again shortly.",
            status_code=503,
        ) from exc


def delete_user_account_data(user_uid: str) -> dict[str, int]:
    """Remove all application data owned by a user."""
    deleted_counts: dict[str, int] = {}

    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM credit_transactions WHERE user_uid = %s;", (user_uid,))
            deleted_counts["credit_transactions"] = cur.rowcount

            cur.execute("DELETE FROM stripe_checkout_events WHERE user_uid = %s;", (user_uid,))
            deleted_counts["stripe_checkout_events"] = cur.rowcount

            cur.execute("DELETE FROM job_batches WHERE user_uid = %s;", (user_uid,))
            deleted_counts["job_batches"] = cur.rowcount

            cur.execute("DELETE FROM user_credits WHERE user_uid = %s;", (user_uid,))
            deleted_counts["user_credits"] = cur.rowcount

            cur.execute("DELETE FROM user_profiles WHERE user_uid = %s;", (user_uid,))
            deleted_counts["user_profiles"] = cur.rowcount

    return deleted_counts


def delete_user_account(user_uid: str, *, email: str | None = None) -> dict[str, Any]:
    """Delete a user's auth record and all associated Revue data."""
    if is_admin_user(user_uid, email):
        raise AccountDeletionError("Admin accounts cannot be deleted from the app.", status_code=403)

    deleted_counts = delete_user_account_data(user_uid)
    _delete_supabase_auth_user(user_uid)

    logger.info("Deleted user account: uid=%s deleted=%s", user_uid, deleted_counts)
    return {
        "user_uid": user_uid,
        "deleted": deleted_counts,
    }
