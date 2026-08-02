"""Delete user accounts and associated application data."""

from __future__ import annotations

import logging
import os
from json import loads
from typing import Any
from urllib import error, parse, request

import psycopg

from api.services.admin import is_admin_user
from api.services.database import connection_string
from api.services.supabase_keys import supabase_service_headers

logger = logging.getLogger(__name__)


class AccountDeletionError(Exception):
    """Raised when an account cannot be deleted."""

    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _supabase_admin_config() -> tuple[str, str]:
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not supabase_url or not service_role_key:
        raise AccountDeletionError(
            "Account cleanup is not available right now. Please contact support.",
            status_code=503,
        )
    return supabase_url, service_role_key


def _is_supabase_email_verified(user: dict[str, Any]) -> bool:
    for key in ("email_confirmed_at", "confirmed_at"):
        value = user.get(key)
        if value:
            return True
    return False


def _find_supabase_user_by_email(email: str) -> dict[str, Any] | None:
    supabase_url, service_role_key = _supabase_admin_config()
    normalized = email.strip().lower()
    page = 1
    per_page = 200

    while page <= 5:
        query = parse.urlencode({"page": page, "per_page": per_page})
        endpoint = f"{supabase_url}/auth/v1/admin/users?{query}"
        req = request.Request(
            endpoint,
            headers=supabase_service_headers(service_role_key),
            method="GET",
        )

        try:
            with request.urlopen(req, timeout=15) as resp:
                body = resp.read().decode("utf-8")
                payload = loads(body) if body else {}
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            logger.warning(
                "Supabase admin user lookup failed: email=%s status=%s body=%s",
                normalized,
                exc.code,
                body,
            )
            raise AccountDeletionError(
                "Unable to look up this signup right now. Please try again shortly.",
                status_code=502,
            ) from exc
        except (error.URLError, TimeoutError) as exc:
            logger.warning("Supabase admin user lookup unreachable: email=%s reason=%s", normalized, exc)
            raise AccountDeletionError(
                "Unable to reach authentication service. Please try again shortly.",
                status_code=503,
            ) from exc

        users = payload.get("users") if isinstance(payload, dict) else None
        if not isinstance(users, list):
            return None

        for user in users:
            if not isinstance(user, dict):
                continue
            user_email = user.get("email")
            if isinstance(user_email, str) and user_email.strip().lower() == normalized:
                return user

        if len(users) < per_page:
            break
        page += 1

    return None


def _delete_supabase_auth_user(user_uid: str) -> None:
    supabase_url, service_role_key = _supabase_admin_config()

    endpoint = f"{supabase_url}/auth/v1/admin/users/{user_uid}"
    req = request.Request(
        endpoint,
        headers=supabase_service_headers(service_role_key),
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


def abandon_unverified_signup(email: str) -> dict[str, Any]:
    """Delete an unverified Supabase user so the email can sign up again."""
    normalized = email.strip().lower()
    if not normalized or "@" not in normalized:
        raise AccountDeletionError("Enter a valid email address.", status_code=400)

    user = _find_supabase_user_by_email(normalized)
    if user is None:
        return {
            "email": normalized,
            "cleared": False,
            "detail": "No unfinished signup was found for this email. You can create a new account now.",
        }

    user_uid = user.get("id")
    if not isinstance(user_uid, str) or not user_uid:
        raise AccountDeletionError("Unable to look up this signup.", status_code=502)

    if _is_supabase_email_verified(user):
        raise AccountDeletionError(
            "This email is already verified. Sign in instead of creating a new account.",
            status_code=400,
        )

    deleted_counts = delete_user_account_data(user_uid)
    _delete_supabase_auth_user(user_uid)

    logger.info(
        "Abandoned unverified signup: email=%s uid=%s deleted=%s",
        normalized,
        user_uid,
        deleted_counts,
    )
    return {
        "email": normalized,
        "cleared": True,
        "detail": "We removed the unfinished signup for this email. You can create a fresh account now.",
    }


def get_signup_status(email: str) -> dict[str, str]:
    """Return whether an email has a pending, verified, or missing signup."""
    normalized = email.strip().lower()
    if not normalized or "@" not in normalized:
        raise AccountDeletionError("Enter a valid email address.", status_code=400)

    user = _find_supabase_user_by_email(normalized)
    if user is None:
        return {"email": normalized, "status": "not_found"}

    if _is_supabase_email_verified(user):
        return {"email": normalized, "status": "verified"}

    return {"email": normalized, "status": "pending_verification"}
