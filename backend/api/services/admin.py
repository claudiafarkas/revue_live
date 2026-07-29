"""Dev admin helpers for overriding trial credit limits."""

from __future__ import annotations

import os


def _parse_env_list(name: str) -> frozenset[str]:
    raw = os.getenv(name, "")
    return frozenset(part.strip().lower() for part in raw.split(",") if part.strip())


def is_admin_user(user_uid: str, email: str | None = None) -> bool:
    """Return True when the user is configured as a dev admin."""
    admin_uids = _parse_env_list("REVUE_ADMIN_UIDS")

    if user_uid.strip().lower() in admin_uids:
        return True

    admin_emails = _parse_env_list("REVUE_ADMIN_EMAILS")
    if email and email.strip().lower() in admin_emails:
        return True
    return False


def admin_env_configured() -> bool:
    """Return True when at least one admin allowlist entry is configured."""
    return bool(_parse_env_list("REVUE_ADMIN_UIDS") or _parse_env_list("REVUE_ADMIN_EMAILS"))
