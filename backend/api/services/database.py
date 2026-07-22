"""PostgreSQL persistence helpers for local Revue development."""

from __future__ import annotations

import logging
import os
import re
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from pypdf import PdfReader

from api.services.migrations import run_migrations

# Load environment variables from .env file in the project root
env_path = Path(__file__).resolve().parents[3] / ".env"
if env_path.exists():
    load_dotenv(env_path)

logger = logging.getLogger(__name__)

_WHITESPACE_RE = re.compile(r"\s+")
_CURRENT_READ_ROLE_PATTERNS = (
    re.compile(r"\bas\s+(?:an?|the)\s+([a-z][a-z0-9/\-\s]+?)(?:\s+profile\b|\s+role\b|\s+because\b|[.,;]|$)", re.IGNORECASE),
    re.compile(r"\breads\s+(?:most\s+clearly\s+)?as\s+([a-z][a-z0-9/\-\s]+?)(?:\s+profile\b|\s+role\b|\s+because\b|[.,;]|$)", re.IGNORECASE),
)


def check_database_ready() -> bool:
    """Return True if PostgreSQL is reachable for a lightweight readiness probe."""
    try:
        with psycopg.connect(connection_string()) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                row = cur.fetchone()
        return bool(row and row[0] == 1)
    except Exception:
        logger.exception("Database readiness check failed")
        return False


def connection_string(mask_password: bool = False) -> str:
    """Build a PostgreSQL connection string from environment variables."""
    required = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(f"Missing required DB environment variables: {', '.join(missing)}")

    host = os.environ["DB_HOST"]
    port = os.environ["DB_PORT"]
    db_name = os.environ["DB_NAME"]
    user = os.environ["DB_USER"]
    password = os.environ["DB_PASSWORD"]
    if mask_password:
        password = "***"

    params = f"host={host} port={port} dbname={db_name} user={user} password={password}"

    sslmode = os.getenv("DB_SSLMODE", "").strip()
    if not sslmode:
        app_env = os.getenv("APP_ENV", "local").strip().lower()
        sslmode = "require" if app_env in {"staging", "production"} else "prefer"

    if sslmode:
        params = f"{params} sslmode={sslmode}"

    return params


def initialize_database() -> None:
    """Apply SQL migrations to ensure required tables exist."""
    logger.info("Running database migrations")
    run_migrations(connection_string())
    logger.info("Database migrations finished")


def _clean_extracted_page_text(text: str) -> str:
    """Normalize extracted PDF text while preserving line structure."""
    if not text:
        return ""
    text = text.replace("\r", "\n")
    text = text.replace("\u00ad", "")
    text = text.replace("|", " ")
    cleaned_lines: list[str] = []
    for line in text.split("\n"):
        normalized = _WHITESPACE_RE.sub(" ", line).strip()
        if normalized:
            cleaned_lines.append(normalized)
    return "\n".join(cleaned_lines).strip()


def _extract_resume_text_from_bytes(file_data: bytes) -> str:
    """Extract plain text from uploaded resume PDF bytes."""
    reader = PdfReader(BytesIO(file_data))
    page_texts: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if not text:
            try:
                text = page.extract_text(extraction_mode="layout") or ""
            except TypeError:
                text = page.extract_text() or ""
        cleaned = _clean_extracted_page_text(text)
        if cleaned:
            page_texts.append(cleaned)
    return "\n".join(page_texts).strip()


def _normalize_role_label(value: str) -> str:
    """Convert a role phrase to a compact display label."""
    collapsed = _WHITESPACE_RE.sub(" ", value).strip(" .,:;-")
    if not collapsed:
        return ""
    words = collapsed.split(" ")
    return " ".join(word if word.isupper() else word.capitalize() for word in words)


def _extract_role_from_current_resume_read(value: str) -> str | None:
    """Extract role title from narrative text like 'reads most clearly as a Data Engineer profile'."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None

    for pattern in _CURRENT_READ_ROLE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        normalized = _normalize_role_label(match.group(1))
        if normalized:
            return normalized

    return None


def _get_table_columns(cur: psycopg.Cursor[Any], table_name: str) -> set[str]:
    """Return the visible column names for a table in the current schema."""
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = %s;
        """,
        (table_name,),
    )
    return {str(row[0]) for row in cur.fetchall()}


def _upsert_reports_tracking(
    cur: psycopg.Cursor[Any],
    *,
    job_id: str,
    user_uid: str,
    status_value: str,
    stage_value: str,
    report_tier: str | None = None,
) -> None:
    """Best-effort reports upsert that adapts to available columns."""
    columns = _get_table_columns(cur, "reports")
    if not columns:
        logger.warning("Skipping reports upsert because reports table is missing")
        return

    insert_columns = ["job_id"]
    insert_values: list[Any] = [job_id]
    update_clauses: list[str] = []

    if "user_uid" in columns:
        insert_columns.append("user_uid")
        insert_values.append(user_uid)
        update_clauses.append("user_uid = EXCLUDED.user_uid")

    if "status" in columns:
        insert_columns.append("status")
        insert_values.append(status_value)
        update_clauses.append("status = EXCLUDED.status")

    if "stage" in columns:
        insert_columns.append("stage")
        insert_values.append(stage_value)
        update_clauses.append("stage = EXCLUDED.stage")

    if report_tier is not None and "report_tier" in columns:
        insert_columns.append("report_tier")
        insert_values.append(report_tier)
        update_clauses.append("report_tier = EXCLUDED.report_tier")

    if "updated_at" in columns:
        update_clauses.append("updated_at = NOW()")

    placeholders = ", ".join(["%s"] * len(insert_columns))
    insert_column_sql = ", ".join(insert_columns)
    if update_clauses:
        conflict_sql = "DO UPDATE SET " + ", ".join(update_clauses)
    else:
        conflict_sql = "DO NOTHING"

    cur.execute(
        f"""
        INSERT INTO reports ({insert_column_sql})
        VALUES ({placeholders})
        ON CONFLICT (job_id)
        {conflict_sql};
        """,
        tuple(insert_values),
    )


def save_job_postings(
    job_id: str,
    user_uid: str,
    postings: list[str],
    *,
    workflow_tier: str = "trial",
    target_posting_index: int | None = None,
) -> None:
    """Persist a batch of postings under a generated job identifier."""
    logger.info(
        "Saving job postings: job_id=%s user_uid=%s posting_count=%d workflow_tier=%s",
        job_id,
        user_uid,
        len(postings),
        workflow_tier,
    )
    for attempt in (1, 2):
        try:
            with psycopg.connect(connection_string()) as conn:
                with conn.cursor() as cur:
                    batch_columns = _get_table_columns(cur, "job_batches")
                    if (
                        "user_uid" in batch_columns
                        and "workflow_tier" in batch_columns
                        and "target_posting_index" in batch_columns
                    ):
                        cur.execute(
                            """
                            INSERT INTO job_batches (job_id, user_uid, workflow_tier, target_posting_index)
                            VALUES (%s, %s, %s, %s)
                            ON CONFLICT (job_id)
                            DO UPDATE SET
                                user_uid = EXCLUDED.user_uid,
                                workflow_tier = EXCLUDED.workflow_tier,
                                target_posting_index = EXCLUDED.target_posting_index;
                            """,
                            (job_id, user_uid, workflow_tier, target_posting_index),
                        )
                    elif "user_uid" in batch_columns and "workflow_tier" in batch_columns:
                        cur.execute(
                            """
                            INSERT INTO job_batches (job_id, user_uid, workflow_tier)
                            VALUES (%s, %s, %s)
                            ON CONFLICT (job_id)
                            DO UPDATE SET
                                user_uid = EXCLUDED.user_uid,
                                workflow_tier = EXCLUDED.workflow_tier;
                            """,
                            (job_id, user_uid, workflow_tier),
                        )
                    elif "user_uid" in batch_columns:
                        cur.execute(
                            """
                            INSERT INTO job_batches (job_id, user_uid)
                            VALUES (%s, %s)
                            ON CONFLICT (job_id)
                            DO UPDATE SET user_uid = EXCLUDED.user_uid;
                            """,
                            (job_id, user_uid),
                        )
                    else:
                        cur.execute(
                            """
                            INSERT INTO job_batches (job_id)
                            VALUES (%s)
                            ON CONFLICT (job_id)
                            DO NOTHING;
                            """,
                            (job_id,),
                        )

                    rows = [(job_id, idx, posting) for idx, posting in enumerate(postings)]
                    cur.executemany(
                        """
                        INSERT INTO job_postings (job_id, posting_index, posting_text)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (job_id, posting_index)
                        DO UPDATE SET posting_text = EXCLUDED.posting_text;
                        """,
                        rows,
                    )
                    _upsert_reports_tracking(
                        cur,
                        job_id=job_id,
                        user_uid=user_uid,
                        status_value="awaiting_resume",
                        stage_value="postings_stored",
                        report_tier=workflow_tier,
                    )
            break
        except psycopg.errors.UndefinedTable:
            if attempt == 2:
                raise
            logger.warning("Detected missing tables while saving postings; running migrations and retrying")
            run_migrations(connection_string())
    logger.info("Saved job postings: job_id=%s user_uid=%s", job_id, user_uid)


def save_resume(
    job_id: str,
    user_uid: str,
    filename: str,
    content_type: str | None,
    file_data: bytes,
) -> bool:
    """Persist resume file data to PostgreSQL for an existing job_id.

    Returns False when the job_id does not exist or does not belong to the user.
    """
    logger.info(
        "Saving resume to PostgreSQL: job_id=%s user_uid=%s filename=%s byte_count=%d",
        job_id,
        user_uid,
        filename,
        len(file_data),
    )
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            batch_columns = _get_table_columns(cur, "job_batches")
            if "user_uid" in batch_columns:
                cur.execute("SELECT 1 FROM job_batches WHERE job_id = %s AND user_uid = %s;", (job_id, user_uid))
            else:
                logger.warning(
                    "job_batches.user_uid missing; falling back to job_id-only authorization check: job_id=%s",
                    job_id,
                )
                cur.execute("SELECT 1 FROM job_batches WHERE job_id = %s;", (job_id,))

            if cur.fetchone() is None:
                logger.warning("Cannot save resume for unknown or unauthorized job_id: job_id=%s user_uid=%s", job_id, user_uid)
                return False

            cur.execute(
                """
                INSERT INTO resumes (job_id, filename, content_type, file_data)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (job_id)
                DO UPDATE SET
                    filename = EXCLUDED.filename,
                    content_type = EXCLUDED.content_type,
                    file_data = EXCLUDED.file_data,
                    uploaded_at = NOW();
                """,
                (job_id, filename, content_type, file_data),
            )
            _upsert_reports_tracking(
                cur,
                job_id=job_id,
                user_uid=user_uid,
                status_value="queued_for_processing",
                stage_value="resume_stored",
            )

    logger.info("Saved resume metadata and queued processing: job_id=%s user_uid=%s", job_id, user_uid)
    return True


def get_workflow_pipeline_state(job_id: str, user_uid: str) -> dict[str, Any] | None:
    """Return credit and report status used to decide whether to queue processing."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT jb.credits_consumed, r.status, (r.report_json IS NOT NULL)
                FROM job_batches jb
                LEFT JOIN reports r
                    ON r.job_id = jb.job_id
                   AND r.user_uid = jb.user_uid
                WHERE jb.job_id = %s
                  AND jb.user_uid = %s;
                """,
                (job_id, user_uid),
            )
            row = cur.fetchone()

    if row is None:
        return None

    return {
        "credits_consumed": bool(row[0]),
        "report_status": row[1] if isinstance(row[1], str) else None,
        "report_available": bool(row[2]),
    }


def should_queue_pipeline_after_resume(pipeline_state: dict[str, Any] | None) -> bool:
    """Return True when a resume upload should trigger (or re-trigger) the pipeline."""
    if pipeline_state is None:
        return False

    report_status = pipeline_state.get("report_status")
    if report_status == "failed":
        return True

    if report_status == "processing":
        return False

    if report_status == "completed" and pipeline_state.get("report_available"):
        return False

    return True


def cleanup_orphan_job_batches(*, max_age_hours: int) -> int:
    """Delete stale workflows that never received a resume or completed report."""
    if max_age_hours < 1:
        raise ValueError("max_age_hours must be at least 1")

    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM job_batches AS jb
                WHERE jb.created_at < NOW() - (%s * INTERVAL '1 hour')
                  AND NOT EXISTS (
                      SELECT 1 FROM resumes AS r WHERE r.job_id = jb.job_id
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM reports AS rep
                      WHERE rep.job_id = jb.job_id
                        AND rep.report_json IS NOT NULL
                  )
                RETURNING jb.job_id;
                """,
                (max_age_hours,),
            )
            deleted = cur.fetchall()

    deleted_count = len(deleted)
    if deleted_count:
        logger.info("Deleted orphan job batches: count=%d max_age_hours=%d", deleted_count, max_age_hours)
    return deleted_count


def get_job_snapshot(job_id: str) -> dict[str, Any] | None:
    """Return a lightweight persistence snapshot for report status."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT created_at FROM job_batches WHERE job_id = %s;", (job_id,))
            job_row = cur.fetchone()
            if job_row is None:
                return None

            cur.execute("SELECT COUNT(*) FROM job_postings WHERE job_id = %s;", (job_id,))
            posting_count = int(cur.fetchone()[0])

            cur.execute("SELECT filename FROM resumes WHERE job_id = %s;", (job_id,))
            resume_row = cur.fetchone()

    return {
        "job_id": job_id,
        "posting_count": posting_count,
        "resume_filename": resume_row[0] if resume_row else None,
    }


def get_report_snapshot(job_id: str, user_uid: str) -> dict[str, Any] | None:
    """Return report-tracking fields for a job id."""
    logger.info("Loading report snapshot: job_id=%s user_uid=%s", job_id, user_uid)
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT status, stage, generated_at, report_json IS NOT NULL AS has_report_json
                FROM reports
                WHERE job_id = %s AND user_uid = %s;
                """,
                (job_id, user_uid),
            )
            row = cur.fetchone()

    if row is None:
        logger.info("No report snapshot found: job_id=%s", job_id)
        return None

    logger.info("Loaded report snapshot: job_id=%s status=%s stage=%s has_report=%s", job_id, row[0], row[1], bool(row[3]))
    return {
        "status": row[0],
        "stage": row[1],
        "generated_at": row[2],
        "report_available": bool(row[3]),
    }


def get_report_content(job_id: str, user_uid: str) -> dict[str, Any] | None:
    """Return full persisted report payload for a job id."""
    logger.info("Loading full report content: job_id=%s user_uid=%s", job_id, user_uid)
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT status, stage, report_json, report_tier, expires_at
                FROM reports
                WHERE job_id = %s AND user_uid = %s;
                """,
                (job_id, user_uid),
            )
            row = cur.fetchone()

            postings: list[str] = []
            resume_text: str | None = None
            target_posting_index: int | None = None
            if row is not None:
                cur.execute(
                    """
                    SELECT posting_text
                    FROM job_postings
                    WHERE job_id = %s
                    ORDER BY posting_index ASC;
                    """,
                    (job_id,),
                )
                postings = [posting_row[0] for posting_row in cur.fetchall() if isinstance(posting_row[0], str)]

                cur.execute(
                    """
                    SELECT target_posting_index
                    FROM job_batches
                    WHERE job_id = %s AND user_uid = %s;
                    """,
                    (job_id, user_uid),
                )
                target_row = cur.fetchone()
                if target_row is not None and isinstance(target_row[0], int):
                    target_posting_index = target_row[0]

                cur.execute(
                    """
                    SELECT file_data
                    FROM resumes
                    WHERE job_id = %s
                    ORDER BY uploaded_at DESC
                    LIMIT 1;
                    """,
                    (job_id,),
                )
                resume_row = cur.fetchone()
                if resume_row is not None and resume_row[0] is not None:
                    try:
                        resume_text = _extract_resume_text_from_bytes(resume_row[0])
                    except Exception:
                        logger.exception("Failed to extract resume text for report download: job_id=%s", job_id)

    if row is None:
        logger.info("No full report content found: job_id=%s", job_id)
        return None

    expires_at = row[4]
    if expires_at is not None and expires_at <= datetime.now(timezone.utc):
        logger.info("Report content expired: job_id=%s expires_at=%s", job_id, expires_at)
        return {
            "status": row[0],
            "stage": row[1],
            "report_json": None,
            "report_tier": row[3],
            "expired": True,
            "expires_at": expires_at,
            "source_documents": {
                "resume_text": resume_text,
                "postings": postings,
                "target_posting_index": target_posting_index,
            },
        }

    logger.info(
        "Loaded full report content: job_id=%s status=%s stage=%s has_report=%s",
        job_id,
        row[0],
        row[1],
        bool(row[2]),
    )
    return {
        "status": row[0],
        "stage": row[1],
        "report_json": row[2],
        "report_tier": row[3],
        "expired": False,
        "expires_at": expires_at,
        "source_documents": {
            "resume_text": resume_text,
            "postings": postings,
            "target_posting_index": target_posting_index,
        },
    }


def get_resume_file(job_id: str, user_uid: str) -> dict[str, Any] | None:
    """Return uploaded resume file bytes for an authorized user/job pair."""
    logger.info("Loading resume file for download: job_id=%s user_uid=%s", job_id, user_uid)
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.filename, r.content_type, r.file_data
                FROM resumes r
                JOIN job_batches jb ON jb.job_id = r.job_id
                WHERE r.job_id = %s AND jb.user_uid = %s
                ORDER BY r.uploaded_at DESC
                LIMIT 1;
                """,
                (job_id, user_uid),
            )
            row = cur.fetchone()

    if row is None:
        logger.info("No resume file found for download: job_id=%s", job_id)
        return None

    file_data = row[2]
    if isinstance(file_data, memoryview):
        file_data = file_data.tobytes()

    if not isinstance(file_data, (bytes, bytearray)):
        logger.warning("Unexpected resume file data type: job_id=%s type=%s", job_id, type(file_data).__name__)
        return None

    return {
        "filename": row[0] if isinstance(row[0], str) and row[0].strip() else "resume.pdf",
        "content_type": row[1] if isinstance(row[1], str) and row[1].strip() else "application/pdf",
        "file_data": bytes(file_data),
    }


def _pick_job_family_name(report_json: dict[str, Any]) -> str | None:
    """Extract a best-effort job family label from stored report content."""
    if not isinstance(report_json, dict):
        return None

    narrative = report_json.get("narrative") if isinstance(report_json.get("narrative"), dict) else {}
    role_positioning = narrative.get("role_positioning") if isinstance(narrative.get("role_positioning"), dict) else {}

    current_resume_read = role_positioning.get("current_resume_read")
    if isinstance(current_resume_read, str) and current_resume_read.strip():
        parsed_role = _extract_role_from_current_resume_read(current_resume_read)
        if parsed_role:
            return parsed_role

    better_fit_roles = role_positioning.get("better_fit_roles") if isinstance(role_positioning.get("better_fit_roles"), list) else []
    for role in better_fit_roles:
        if isinstance(role, str) and role.strip():
            return _normalize_role_label(role)

    return None


def list_workflow_history(user_uid: str, *, limit: int = 50) -> list[dict[str, Any]]:
    """Return report history rows for a user, newest first."""
    logger.info("Loading workflow history: user_uid=%s limit=%d", user_uid, limit)
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    r.job_id,
                    COALESCE(r.generated_at, r.updated_at, r.created_at) AS workflow_date,
                    rs.filename,
                    r.report_json,
                    r.report_tier,
                    r.expires_at
                FROM reports r
                LEFT JOIN resumes rs ON rs.job_id = r.job_id
                WHERE r.user_uid = %s
                  AND r.report_json IS NOT NULL
                ORDER BY COALESCE(r.generated_at, r.updated_at, r.created_at) DESC
                LIMIT %s;
                """,
                (user_uid, limit),
            )
            rows = cur.fetchall()

    history_items: list[dict[str, Any]] = []
    for row in rows:
        report_json = row[3] if isinstance(row[3], dict) else {}
        summary = report_json.get("summary") if isinstance(report_json.get("summary"), dict) else {}
        narrative = report_json.get("narrative") if isinstance(report_json.get("narrative"), dict) else {}
        job_family_name = _pick_job_family_name(report_json)

        recommendations = report_json.get("recommendations") if isinstance(report_json.get("recommendations"), list) else []
        recommendations = [item for item in recommendations if isinstance(item, str)]

        history_items.append(
            {
                "job_id": row[0],
                "workflow_date": row[1].isoformat() if row[1] else None,
                "resume_name": row[2] if isinstance(row[2], str) else None,
                "job_family_name": job_family_name,
                "report_tier": row[4] if isinstance(row[4], str) else "trial",
                "expires_at": row[5].isoformat() if row[5] else None,
                "fit_overview": {
                    "match_score": summary.get("match_score") if isinstance(summary.get("match_score"), (int, float)) else None,
                    "fit_level": summary.get("fit_label") if isinstance(summary.get("fit_label"), str) else None,
                    "alignment_similarity": summary.get("embedding_similarity") if isinstance(summary.get("embedding_similarity"), (int, float)) else None,
                },
                "report_preview": {
                    "overview": narrative.get("overview") if isinstance(narrative.get("overview"), str) else "",
                    "strengths_summary": narrative.get("strengths_summary") if isinstance(narrative.get("strengths_summary"), str) else "",
                    "gaps_summary": narrative.get("gaps_summary") if isinstance(narrative.get("gaps_summary"), str) else "",
                    "recommendations": recommendations[:4],
                },
            }
        )

    logger.info("Loaded workflow history rows: user_uid=%s count=%d", user_uid, len(history_items))
    return history_items


def list_credit_transactions(user_uid: str, *, limit: int = 50) -> list[dict[str, Any]]:
    """Return credit ledger rows for a user, newest first."""
    logger.info("Loading credit transactions: user_uid=%s limit=%d", user_uid, limit)
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id,
                    amount,
                    transaction_type,
                    bundle_id,
                    report_job_id,
                    description,
                    created_at
                FROM credit_transactions
                WHERE user_uid = %s
                ORDER BY created_at DESC
                LIMIT %s;
                """,
                (user_uid, limit),
            )
            rows = cur.fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        items.append(
            {
                "id": int(row[0]),
                "amount": int(row[1]),
                "transaction_type": row[2] if isinstance(row[2], str) else "unknown",
                "bundle_id": row[3] if isinstance(row[3], str) else None,
                "report_job_id": row[4] if isinstance(row[4], str) else None,
                "description": row[5] if isinstance(row[5], str) else None,
                "created_at": row[6].isoformat() if row[6] else "",
            }
        )

    logger.info("Loaded credit transactions: user_uid=%s count=%d", user_uid, len(items))
    return items


def get_shared_report_by_token(share_token: str) -> dict[str, Any] | None:
    """Return report metadata and content for a public share token."""
    logger.info("Loading shared report by token")
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT job_id, status, stage, report_json, expires_at
                FROM reports
                WHERE share_token = %s;
                """,
                (share_token,),
            )
            row = cur.fetchone()

    if row is None:
        logger.info("Shared report not found for token")
        return None

    expires_at = row[4]
    expired = bool(expires_at and expires_at <= datetime.now(timezone.utc))
    report_json = row[3] if isinstance(row[3], dict) else None

    return {
        "job_id": row[0],
        "status": row[1],
        "stage": row[2],
        "report_json": report_json,
        "expired": expired,
        "expires_at": expires_at,
    }