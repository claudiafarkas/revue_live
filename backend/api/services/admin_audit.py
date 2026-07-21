"""Admin action audit logging."""

from __future__ import annotations

import logging
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from api.services.database import connection_string

logger = logging.getLogger(__name__)


def log_admin_action(
    *,
    admin_uid: str,
    admin_email: str | None,
    action: str,
    target_user_uid: str | None = None,
    details: dict[str, Any] | None = None,
) -> int | None:
    """Append an admin audit log row and return its id."""
    try:
        with psycopg.connect(connection_string()) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO admin_audit_log (
                        admin_uid,
                        admin_email,
                        action,
                        target_user_uid,
                        details
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (
                        admin_uid,
                        admin_email,
                        action,
                        target_user_uid,
                        Jsonb(details) if details else None,
                    ),
                )
                row = cur.fetchone()
        audit_id = int(row[0]) if row else None
        logger.info(
            "Admin action logged: id=%s action=%s admin_uid=%s target=%s",
            audit_id,
            action,
            admin_uid,
            target_user_uid,
        )
        return audit_id
    except Exception:
        logger.exception(
            "Failed to write admin audit log: action=%s admin_uid=%s",
            action,
            admin_uid,
        )
        return None


def list_admin_audit_log(*, limit: int = 100) -> list[dict[str, Any]]:
    """Return recent admin audit entries, newest first."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id,
                    admin_uid,
                    admin_email,
                    action,
                    target_user_uid,
                    details,
                    created_at
                FROM admin_audit_log
                ORDER BY created_at DESC
                LIMIT %s;
                """,
                (limit,),
            )
            rows = cur.fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        details = row[5] if isinstance(row[5], dict) else None
        items.append(
            {
                "id": int(row[0]),
                "admin_uid": row[1],
                "admin_email": row[2],
                "action": row[3],
                "target_user_uid": row[4],
                "details": details,
                "created_at": row[6].isoformat() if row[6] else "",
            }
        )
    return items
