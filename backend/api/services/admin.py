"""Dev admin helpers for overriding trial credit limits."""

from __future__ import annotations

import os


def _parse_env_list(name: str) -> frozenset[str]:
    raw = os.getenv(name, "")
    return frozenset(part.strip().lower() for part in raw.split(",") if part.strip())


def _app_env() -> str:
    return os.getenv("APP_ENV", "local").strip().lower()


def is_admin_user(user_uid: str, email: str | None = None) -> bool:
    """Return True when the user is configured as a dev admin."""
    admin_uids = _parse_env_list("REVUE_ADMIN_UIDS")

    if user_uid.strip().lower() in admin_uids:
        return True

    # Email allowlist is local-only; production/staging require explicit UIDs.
    if _app_env() in {"staging", "production"}:
        return False

    admin_emails = _parse_env_list("REVUE_ADMIN_EMAILS")
    if email and email.strip().lower() in admin_emails:
        return True
    return False


def admin_env_configured() -> bool:
    """Return True when at least one admin allowlist entry is configured."""
    if _parse_env_list("REVUE_ADMIN_UIDS"):
        return True
    if _app_env() in {"staging", "production"}:
        return False
    return bool(_parse_env_list("REVUE_ADMIN_EMAILS"))
