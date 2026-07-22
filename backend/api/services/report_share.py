"""Sanitize report payloads for anonymous share links."""

from __future__ import annotations

import re
from typing import Any

_REWRITE_LINE = re.compile(
    r'^Rewrite\s+"[\s\S]+?"\s*->\s*"[\s\S]+?"\s*\|\s*Why:\s*[\s\S]+$',
    re.IGNORECASE,
)


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _sanitize_highlights(highlights: dict[str, Any]) -> dict[str, Any]:
    allowed_keys = (
        "common_tools",
        "tool_keywords",
        "common_achievements",
        "section_three_strengths",
        "matched_keywords",
        "missing_keywords",
        "posting_keywords",
        "resume_keywords",
        "domain_matches",
    )
    sanitized: dict[str, Any] = {}
    for key in allowed_keys:
        value = highlights.get(key)
        if isinstance(value, list):
            sanitized[key] = value
        elif isinstance(value, dict) and key == "domain_matches":
            sanitized[key] = value
    return sanitized


def _sanitize_narrative(narrative: dict[str, Any]) -> dict[str, Any]:
    role_positioning = _as_dict(narrative.get("role_positioning"))
    safe_role_positioning: dict[str, Any] = {}
    current_resume_read = role_positioning.get("current_resume_read")
    if isinstance(current_resume_read, str) and current_resume_read.strip():
        safe_role_positioning["current_resume_read"] = current_resume_read.strip()

    sanitized: dict[str, Any] = {}
    for key in ("overview", "strengths_summary", "gaps_summary", "resume_experience_level", "posting_experience_level"):
        value = narrative.get(key)
        if isinstance(value, str) and value.strip():
            sanitized[key] = value.strip()

    if safe_role_positioning:
        sanitized["role_positioning"] = safe_role_positioning

    return sanitized


def _sanitize_recommendations(recommendations: list[Any]) -> list[str]:
    sanitized: list[str] = []
    for item in recommendations:
        if not isinstance(item, str):
            continue
        text = item.strip()
        if not text or _REWRITE_LINE.match(text):
            continue
        sanitized.append(text)
    return sanitized


def _sanitize_summary(summary: dict[str, Any]) -> dict[str, Any]:
    sanitized: dict[str, Any] = {}

    match_score = summary.get("match_score")
    if isinstance(match_score, (int, float)):
        sanitized["match_score"] = float(match_score)

    embedding_similarity = summary.get("embedding_similarity")
    if isinstance(embedding_similarity, (int, float)):
        sanitized["embedding_similarity"] = float(embedding_similarity)

    fit_label = summary.get("fit_label")
    if isinstance(fit_label, str) and fit_label.strip():
        sanitized["fit_label"] = fit_label.strip()

    return sanitized


def build_shared_overview(report_json: dict[str, Any] | None) -> dict[str, Any]:
    """Return overview-only report content with no premium-tab leakage."""
    payload = _as_dict(report_json)
    highlights = _sanitize_highlights(_as_dict(payload.get("highlights")))
    narrative = _sanitize_narrative(_as_dict(payload.get("narrative")))
    summary = _sanitize_summary(_as_dict(payload.get("summary")))
    recommendations = _sanitize_recommendations(_as_list(payload.get("recommendations")))

    sanitized = {
        "summary": summary,
        "highlights": highlights,
        "narrative": narrative,
        "recommendations": recommendations,
    }
    # Never expose cached premium sections on public share links.
    return sanitized
