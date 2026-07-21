"""Persist user email from auth tokens for admin search."""

from __future__ import annotations

import logging

import psycopg

from api.services.database import connection_string

logger = logging.getLogger(__name__)


def upsert_user_profile(user_uid: str, email: str | None) -> None:
    """Best-effort upsert of user email seen during authenticated API calls."""
    if not user_uid.strip():
        return

    normalized_email = email.strip().lower() if isinstance(email, str) and email.strip() else None

    try:
        with psycopg.connect(connection_string()) as conn:
            with conn.cursor() as cur:
                if normalized_email:
                    cur.execute(
                        """
                        INSERT INTO user_profiles (user_uid, email)
                        VALUES (%s, %s)
                        ON CONFLICT (user_uid)
                        DO UPDATE SET
                            email = EXCLUDED.email,
                            updated_at = NOW()
                        WHERE user_profiles.email IS DISTINCT FROM EXCLUDED.email;
                        """,
                        (user_uid, normalized_email),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO user_profiles (user_uid)
                        VALUES (%s)
                        ON CONFLICT (user_uid) DO NOTHING;
                        """,
                        (user_uid,),
                    )
    except Exception:
        logger.exception("Failed to upsert user profile: user_uid=%s", user_uid)
