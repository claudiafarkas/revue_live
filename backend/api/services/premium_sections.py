"""Premium report sections: tier mapping, caching, and content filtering."""

from __future__ import annotations

import copy
import logging
import re
from datetime import datetime, timezone
from typing import Any, Literal

import psycopg

from api.services.database import connection_string
from api.services.tiers import ReportTier, tier_rank

logger = logging.getLogger(__name__)

_REWRITE_LINE = re.compile(
    r'^Rewrite\s+"[\s\S]+?"\s*->\s*"[\s\S]+?"\s*\|\s*Why:\s*[\s\S]+$',
    re.IGNORECASE,
)

PremiumSectionKey = Literal[
    "target_role_snapshot",
    "target_role_deep_dive",
    "rewrite_tip",
    "rewrite_workspace",
    "interview_prep",
]

MID_SECTIONS: frozenset[PremiumSectionKey] = frozenset({"target_role_snapshot", "rewrite_tip"})
PREMIUM_ONLY_SECTIONS: frozenset[PremiumSectionKey] = frozenset(
    {"target_role_deep_dive", "rewrite_workspace", "interview_prep"}
)
ALL_PREMIUM_SECTIONS: frozenset[PremiumSectionKey] = MID_SECTIONS | PREMIUM_ONLY_SECTIONS

SECTION_ROUTE_ALIASES: dict[str, PremiumSectionKey] = {
    "target-role-snapshot": "target_role_snapshot",
    "target-role-deep-dive": "target_role_deep_dive",
    "rewrite-tip": "rewrite_tip",
    "rewrite-workspace": "rewrite_workspace",
    "interview-prep": "interview_prep",
}

SectionStatus = Literal["pending", "ready", "failed", "skipped"]


class PremiumSectionError(Exception):
    """Raised when premium section generation or access is denied."""

    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def normalize_section_route(section_route: str) -> PremiumSectionKey:
    """Map URL segment to an internal premium section key."""
    normalized = section_route.strip().lower().replace("_", "-")
    key = SECTION_ROUTE_ALIASES.get(normalized)
    if key is None:
        raise PremiumSectionError(
            f"Unknown premium section '{section_route}'. "
            f"Expected one of: {', '.join(SECTION_ROUTE_ALIASES)}.",
            status_code=404,
        )
    return key


def sections_for_tier(report_tier: ReportTier) -> set[PremiumSectionKey]:
    """Return premium section keys unlocked at a given report tier."""
    rank = tier_rank(report_tier)
    unlocked: set[PremiumSectionKey] = set()
    if rank >= tier_rank("mid"):
        unlocked |= set(MID_SECTIONS)
    if rank >= tier_rank("premium"):
        unlocked |= set(PREMIUM_ONLY_SECTIONS)
    return unlocked


_SECTION_ORDER: tuple[PremiumSectionKey, ...] = (
    "target_role_snapshot",
    "target_role_deep_dive",
    "rewrite_tip",
    "rewrite_workspace",
    "interview_prep",
)


def ordered_sections_for_tier(report_tier: ReportTier) -> list[PremiumSectionKey]:
    """Return unlocked premium sections in stable generation order."""
    unlocked = sections_for_tier(report_tier)
    return [key for key in _SECTION_ORDER if key in unlocked]


def sections_to_generate(from_tier: ReportTier, to_tier: ReportTier) -> list[PremiumSectionKey]:
    """Return section keys that should be generated when upgrading between tiers."""
    needed = sections_for_tier(to_tier) - sections_for_tier(from_tier)
    return [key for key in _SECTION_ORDER if key in needed]


def minimum_tier_for_section(section_key: PremiumSectionKey) -> ReportTier:
    """Return the minimum tier required to access a premium section."""
    if section_key in MID_SECTIONS:
        return "mid"
    return "premium"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _empty_premium_sections() -> dict[str, Any]:
    return {}


def get_premium_sections(report_json: dict[str, Any] | None) -> dict[str, Any]:
    """Return the premium_sections object from a report payload."""
    payload = _as_dict(report_json)
    sections = payload.get("premium_sections")
    return _as_dict(sections)


def get_section_record(
    report_json: dict[str, Any] | None,
    section_key: PremiumSectionKey,
) -> dict[str, Any] | None:
    """Return one cached premium section record, if present."""
    sections = get_premium_sections(report_json)
    record = sections.get(section_key)
    return _as_dict(record) if record else None


def is_section_ready(report_json: dict[str, Any] | None, section_key: PremiumSectionKey) -> bool:
    """Return True when a section exists and has ready status."""
    record = get_section_record(report_json, section_key)
    return bool(record and record.get("status") == "ready" and isinstance(record.get("content"), dict))


def build_section_record(
    *,
    status: SectionStatus,
    content: dict[str, Any] | None = None,
    error: str | None = None,
    source: str = "gemini",
) -> dict[str, Any]:
    """Build a premium section cache record."""
    record: dict[str, Any] = {
        "status": status,
        "generated_at": _utc_now_iso(),
        "source": source,
    }
    if content is not None:
        record["content"] = content
    if error:
        record["error"] = error
    return record


def load_report_generation_context(job_id: str, *, user_uid: str | None = None) -> dict[str, Any] | None:
    """Load report JSON and source documents needed for on-demand LLM generation."""
    logger.info("Loading premium generation context: job_id=%s user_uid=%s", job_id, user_uid)
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            if user_uid:
                cur.execute(
                    """
                    SELECT status, stage, report_json, report_tier, expires_at
                    FROM reports
                    WHERE job_id = %s AND user_uid = %s;
                    """,
                    (job_id, user_uid),
                )
            else:
                cur.execute(
                    """
                    SELECT status, stage, report_json, report_tier, expires_at
                    FROM reports
                    WHERE job_id = %s;
                    """,
                    (job_id,),
                )
            row = cur.fetchone()
            if row is None:
                return None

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
                WHERE job_id = %s;
                """,
                (job_id,),
            )
            target_row = cur.fetchone()
            target_posting_index = target_row[0] if target_row and isinstance(target_row[0], int) else None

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

    resume_text = ""
    if resume_row is not None and resume_row[0] is not None:
        from api.services.database import _extract_resume_text_from_bytes

        try:
            resume_text = _extract_resume_text_from_bytes(resume_row[0]) or ""
        except Exception:
            logger.exception("Failed to extract resume text for premium generation: job_id=%s", job_id)

    report_json = row[2] if isinstance(row[2], dict) else {}
    return {
        "job_id": job_id,
        "status": row[0],
        "stage": row[1],
        "report_json": report_json,
        "report_tier": row[3],
        "expires_at": row[4],
        "resume_text": resume_text,
        "postings": postings,
        "target_posting_index": target_posting_index,
    }


def persist_premium_section(
    job_id: str,
    section_key: PremiumSectionKey,
    record: dict[str, Any],
) -> None:
    """Merge one premium section record into report_json.premium_sections."""
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT report_json
                FROM reports
                WHERE job_id = %s;
                """,
                (job_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise PremiumSectionError(f"Unknown job_id '{job_id}'.", status_code=404)

            report_json = _as_dict(row[0])
            premium_sections = get_premium_sections(report_json)
            premium_sections[section_key] = record
            report_json["premium_sections"] = premium_sections

            cur.execute(
                """
                UPDATE reports
                SET report_json = %s::jsonb, updated_at = NOW()
                WHERE job_id = %s;
                """,
                (psycopg.types.json.Jsonb(report_json), job_id),
            )

    logger.info(
        "Persisted premium section: job_id=%s section=%s status=%s",
        job_id,
        section_key,
        record.get("status"),
    )


def filter_report_json_for_tier(report_json: dict[str, Any], report_tier: ReportTier) -> dict[str, Any]:
    """Return a tier-filtered copy of report_json with locked content redacted."""
    filtered = copy.deepcopy(report_json)
    unlocked = sections_for_tier(report_tier)
    premium_sections = get_premium_sections(filtered)

    if premium_sections:
        sanitized_sections: dict[str, Any] = {}
        for key, record in premium_sections.items():
            if key not in ALL_PREMIUM_SECTIONS:
                continue
            section_key = key  # type: ignore[assignment]
            if section_key in unlocked:
                sanitized_sections[key] = record
            else:
                sanitized_sections[key] = {
                    "status": "locked",
                    "generated_at": record.get("generated_at"),
                }

        if sanitized_sections:
            filtered["premium_sections"] = sanitized_sections
        else:
            filtered.pop("premium_sections", None)
    else:
        filtered.pop("premium_sections", None)

    narrative = _as_dict(filtered.get("narrative"))
    if narrative:
        filtered["narrative"] = _filter_narrative_for_tier(narrative, report_tier)

    recommendations = filtered.get("recommendations")
    if isinstance(recommendations, list):
        filtered["recommendations"] = _filter_recommendations_for_tier(recommendations, report_tier)

    return filtered


def _filter_narrative_for_tier(narrative: dict[str, Any], report_tier: ReportTier) -> dict[str, Any]:
    """Redact role-positioning fields that belong to higher tiers."""
    rank = tier_rank(report_tier)
    role_positioning = _as_dict(narrative.get("role_positioning"))
    safe_role_positioning: dict[str, Any] = {}

    current_resume_read = role_positioning.get("current_resume_read")
    if isinstance(current_resume_read, str) and current_resume_read.strip():
        safe_role_positioning["current_resume_read"] = current_resume_read.strip()

    if rank >= tier_rank("mid"):
        better_fit_roles = role_positioning.get("better_fit_roles")
        if isinstance(better_fit_roles, list):
            safe_role_positioning["better_fit_roles"] = [
                role for role in better_fit_roles if isinstance(role, str) and role.strip()
            ]

    if rank >= tier_rank("premium"):
        pivot_summary = role_positioning.get("pivot_summary")
        if isinstance(pivot_summary, str) and pivot_summary.strip():
            safe_role_positioning["pivot_summary"] = pivot_summary.strip()

        pivot_tips = role_positioning.get("pivot_tips")
        if isinstance(pivot_tips, list):
            safe_role_positioning["pivot_tips"] = [
                tip for tip in pivot_tips if isinstance(tip, str) and tip.strip()
            ]

    sanitized = copy.deepcopy(narrative)
    if safe_role_positioning:
        sanitized["role_positioning"] = safe_role_positioning
    else:
        sanitized.pop("role_positioning", None)
    return sanitized


def _filter_recommendations_for_tier(recommendations: list[Any], report_tier: ReportTier) -> list[str]:
    """Remove premium rewrite recommendations for tiers below Premium."""
    if tier_rank(report_tier) >= tier_rank("premium"):
        return [item.strip() for item in recommendations if isinstance(item, str) and item.strip()]

    sanitized: list[str] = []
    for item in recommendations:
        if not isinstance(item, str):
            continue
        text = item.strip()
        if not text or _REWRITE_LINE.match(text):
            continue
        sanitized.append(text)
    return sanitized


def assert_section_access(report_tier: ReportTier, section_key: PremiumSectionKey) -> None:
    """Raise when the report tier cannot access a premium section."""
    required = minimum_tier_for_section(section_key)
    if tier_rank(report_tier) < tier_rank(required):
        raise PremiumSectionError(
            f"Report tier '{report_tier}' cannot access '{section_key}'. Requires {required} or above.",
            status_code=402,
        )
