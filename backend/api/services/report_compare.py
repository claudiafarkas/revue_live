"""Build tier-gated diffs and narrative between two user-owned reports."""

from __future__ import annotations

import copy
import logging
from typing import Any, Literal

import psycopg

from api.services.database import connection_string, get_report_content
from api.services.tiers import ReportTier, build_access_map, normalize_report_tier, tier_rank

logger = logging.getLogger(__name__)

CompareAccess = Literal["none", "score_delta", "full"]


class ReportCompareError(Exception):
    """Raised when compare cannot be built."""

    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _normalize_keyword(value: str) -> str:
    return " ".join(value.strip().lower().split())


def _keyword_set(values: Any) -> set[str]:
    result: set[str] = set()
    for item in _as_list(values):
        if isinstance(item, str) and item.strip():
            result.add(_normalize_keyword(item))
    return result


def _sorted_keywords(values: set[str]) -> list[str]:
    return sorted(value.title() for value in values if value)


def resolve_compare_access(
    tier_a: ReportTier,
    tier_b: ReportTier,
    *,
    admin_preview_tier: ReportTier | None = None,
) -> CompareAccess:
    """Return compare access based on the lower tier of the two reports."""
    if admin_preview_tier is not None:
        access = build_access_map(admin_preview_tier)
        level = access.get("version_compare", "none")
        if level in {"none", "score_delta", "full"}:
            return level  # type: ignore[return-value]
        return "none"

    min_tier = tier_a if tier_rank(tier_a) <= tier_rank(tier_b) else tier_b
    access = build_access_map(min_tier)
    level = access.get("version_compare", "none")
    if level in {"none", "score_delta", "full"}:
        return level  # type: ignore[return-value]
    return "none"


def _summary_scores(summary: dict[str, Any]) -> dict[str, float | None]:
    match = summary.get("match_score")
    alignment = summary.get("embedding_similarity")
    combined: float | None = None
    if isinstance(match, (int, float)) and isinstance(alignment, (int, float)):
        combined = (float(match) + float(alignment)) / 2
    return {
        "match_score": float(match) if isinstance(match, (int, float)) else None,
        "embedding_similarity": float(alignment) if isinstance(alignment, (int, float)) else None,
        "combined_score": combined,
        "fit_label": summary.get("fit_label") if isinstance(summary.get("fit_label"), str) else None,
    }


def _compute_diffs(highlights_a: dict[str, Any], highlights_b: dict[str, Any]) -> dict[str, Any]:
    matched_a = _keyword_set(highlights_a.get("matched_keywords"))
    matched_b = _keyword_set(highlights_b.get("matched_keywords"))
    missing_a = _keyword_set(highlights_a.get("missing_keywords"))
    missing_b = _keyword_set(highlights_b.get("missing_keywords"))

    return {
        "keywords_gained": _sorted_keywords(matched_b - matched_a),
        "keywords_lost": _sorted_keywords(matched_a - matched_b),
        "gaps_resolved": _sorted_keywords(missing_a - missing_b),
        "gaps_new": _sorted_keywords(missing_b - missing_a),
        "matched_a": _sorted_keywords(matched_a),
        "matched_b": _sorted_keywords(matched_b),
        "missing_a": _sorted_keywords(missing_a),
        "missing_b": _sorted_keywords(missing_b),
    }


def build_heuristic_compare_narrative(
    *,
    score_delta: dict[str, Any],
    diffs: dict[str, Any],
) -> dict[str, Any]:
    combined_delta = score_delta.get("combined_delta_pct")
    paragraphs: list[str] = []

    if isinstance(combined_delta, int):
        if combined_delta > 0:
            paragraphs.append(
                f"Report B improves the combined fit average by {combined_delta} points versus Report A."
            )
        elif combined_delta < 0:
            paragraphs.append(
                f"Report B scores {abs(combined_delta)} points lower on the combined fit average than Report A."
            )
        else:
            paragraphs.append("Both reports land on the same combined fit average.")

    gained = diffs.get("keywords_gained") or []
    resolved = diffs.get("gaps_resolved") or []
    new_gaps = diffs.get("gaps_new") or []

    if gained:
        paragraphs.append(
            f"New matched keywords in Report B include {', '.join(gained[:6])}"
            f"{'' if len(gained) <= 6 else ', and others'}."
        )
    if resolved:
        paragraphs.append(
            f"Report B resolves prior gaps around {', '.join(resolved[:6])}"
            f"{'' if len(resolved) <= 6 else ', and others'}."
        )
    if new_gaps:
        paragraphs.append(
            f"Report B still leaves new gaps on {', '.join(new_gaps[:6])}"
            f"{'' if len(new_gaps) <= 6 else ', and others'}."
        )

    if not paragraphs:
        paragraphs.append("Run both reports against similar postings to surface meaningful keyword and gap movement.")

    summary_points: list[str] = []
    if gained:
        summary_points.append(f"+{len(gained)} keyword{'s' if len(gained) != 1 else ''} gained")
    if resolved:
        summary_points.append(f"{len(resolved)} gap{'s' if len(resolved) != 1 else ''} resolved")
    if new_gaps:
        summary_points.append(f"{len(new_gaps)} new gap{'s' if len(new_gaps) != 1 else ''}")

    return {
        "narrative": " ".join(paragraphs),
        "summary_points": summary_points,
    }


def _get_compare_cache(report_json: dict[str, Any], compare_with_job_id: str) -> dict[str, Any] | None:
    cache_root = _as_dict(report_json.get("compare_cache"))
    record = cache_root.get(compare_with_job_id)
    return _as_dict(record) if record else None


def _persist_compare_cache(job_id: str, compare_with_job_id: str, record: dict[str, Any]) -> None:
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
                return

            report_json = _as_dict(row[0])
            cache_root = _as_dict(report_json.get("compare_cache"))
            cache_root[compare_with_job_id] = record
            report_json["compare_cache"] = cache_root

            cur.execute(
                """
                UPDATE reports
                SET report_json = %s::jsonb, updated_at = NOW()
                WHERE job_id = %s;
                """,
                (psycopg.types.json.Jsonb(report_json), job_id),
            )


def _load_narrative(
    *,
    user_uid: str,
    job_a: str,
    job_b: str,
    report_b_json: dict[str, Any],
    score_delta: dict[str, Any],
    diffs: dict[str, Any],
    context_a: dict[str, Any],
    context_b: dict[str, Any],
) -> dict[str, Any]:
    cached = _get_compare_cache(report_b_json, job_a)
    if cached and cached.get("status") == "ready" and isinstance(cached.get("content"), dict):
        return {
            "status": "ready",
            "source": cached.get("source", "cache"),
            "content": cached["content"],
        }

    from api.services.premium_llm import generate_version_compare_narrative

    try:
        record = generate_version_compare_narrative(
            context_a=context_a,
            context_b=context_b,
            score_delta=score_delta,
            diffs=diffs,
        )
    except Exception:
        logger.exception("Version compare LLM failed: job_a=%s job_b=%s", job_a, job_b)
        record = {
            "status": "ready",
            "source": "heuristic",
            "content": build_heuristic_compare_narrative(score_delta=score_delta, diffs=diffs),
        }

    _persist_compare_cache(job_b, job_a, record)
    return {
        "status": record.get("status", "ready"),
        "source": record.get("source", "heuristic"),
        "content": record.get("content")
        if isinstance(record.get("content"), dict)
        else build_heuristic_compare_narrative(score_delta=score_delta, diffs=diffs),
    }


def build_report_compare(
    user_uid: str,
    job_a: str,
    job_b: str,
    *,
    admin_preview_tier: ReportTier | None = None,
) -> dict[str, Any]:
    """Return tier-gated compare payload for two owned reports (A = earlier, B = later)."""
    if job_a == job_b:
        raise ReportCompareError("Choose two different reports to compare.")

    payload_a = get_report_content(job_a, user_uid)
    payload_b = get_report_content(job_b, user_uid)

    if payload_a is None:
        raise ReportCompareError(f"Unknown job_id '{job_a}'.", status_code=404)
    if payload_b is None:
        raise ReportCompareError(f"Unknown job_id '{job_b}'.", status_code=404)

    tier_a = normalize_report_tier(payload_a.get("report_tier"))
    tier_b = normalize_report_tier(payload_b.get("report_tier"))
    compare_access = resolve_compare_access(tier_a, tier_b, admin_preview_tier=admin_preview_tier)

    report_json_a = _as_dict(payload_a.get("report_json"))
    report_json_b = _as_dict(payload_b.get("report_json"))
    if not report_json_a or not report_json_b:
        raise ReportCompareError("One or both reports have no generated content yet.", status_code=409)

    summary_a = _summary_scores(_as_dict(report_json_a.get("summary")))
    summary_b = _summary_scores(_as_dict(report_json_b.get("summary")))
    diffs = _compute_diffs(_as_dict(report_json_a.get("highlights")), _as_dict(report_json_b.get("highlights")))

    combined_a = summary_a["combined_score"]
    combined_b = summary_b["combined_score"]
    combined_delta_pct = None
    if isinstance(combined_a, float) and isinstance(combined_b, float):
        combined_delta_pct = round((combined_b - combined_a) * 100)

    match_delta_pct = None
    if isinstance(summary_a["match_score"], float) and isinstance(summary_b["match_score"], float):
        match_delta_pct = round((summary_b["match_score"] - summary_a["match_score"]) * 100)

    alignment_delta_pct = None
    if isinstance(summary_a["embedding_similarity"], float) and isinstance(summary_b["embedding_similarity"], float):
        alignment_delta_pct = round((summary_b["embedding_similarity"] - summary_a["embedding_similarity"]) * 100)

    score_delta = {
        "combined_a_pct": round(combined_a * 100) if isinstance(combined_a, float) else None,
        "combined_b_pct": round(combined_b * 100) if isinstance(combined_b, float) else None,
        "combined_delta_pct": combined_delta_pct,
        "match_delta_pct": match_delta_pct,
        "alignment_delta_pct": alignment_delta_pct,
        "fit_label_a": summary_a["fit_label"].upper() if summary_a["fit_label"] else None,
        "fit_label_b": summary_b["fit_label"].upper() if summary_b["fit_label"] else None,
    }

    response: dict[str, Any] = {
        "job_a": job_a,
        "job_b": job_b,
        "report_tier_a": tier_a,
        "report_tier_b": tier_b,
        "compare_access": compare_access,
        "score_delta": score_delta if compare_access != "none" else None,
        "keyword_diff": None,
        "gap_diff": None,
        "narrative": None,
    }

    if compare_access == "none":
        response["keyword_diff"] = {
            "teaser": True,
            "keywords_gained_count": len(diffs["keywords_gained"]),
            "gaps_resolved_count": len(diffs["gaps_resolved"]),
        }
        response["gap_diff"] = {
            "teaser": True,
            "gaps_new_count": len(diffs["gaps_new"]),
            "gaps_resolved_count": len(diffs["gaps_resolved"]),
        }
        return response

    response["keyword_diff"] = {
        "keywords_gained": diffs["keywords_gained"],
        "keywords_lost": diffs["keywords_lost"],
        "matched_a": diffs["matched_a"],
        "matched_b": diffs["matched_b"],
    }
    response["gap_diff"] = {
        "gaps_resolved": diffs["gaps_resolved"],
        "gaps_new": diffs["gaps_new"],
        "missing_a": diffs["missing_a"],
        "missing_b": diffs["missing_b"],
    }

    if compare_access == "full":
        docs_a = _as_dict(payload_a.get("source_documents"))
        docs_b = _as_dict(payload_b.get("source_documents"))
        context_a = {
            "job_id": job_a,
            "report_json": copy.deepcopy(report_json_a),
            "postings": [item for item in _as_list(docs_a.get("postings")) if isinstance(item, str)],
        }
        context_b = {
            "job_id": job_b,
            "report_json": copy.deepcopy(report_json_b),
            "postings": [item for item in _as_list(docs_b.get("postings")) if isinstance(item, str)],
        }
        response["narrative"] = _load_narrative(
            user_uid=user_uid,
            job_a=job_a,
            job_b=job_b,
            report_b_json=report_json_b,
            score_delta=score_delta,
            diffs=diffs,
            context_a=context_a,
            context_b=context_b,
        )
    else:
        response["narrative"] = {
            "status": "locked",
            "unlock_tier": "premium",
            "teaser": build_heuristic_compare_narrative(score_delta=score_delta, diffs=diffs),
        }

    return response
