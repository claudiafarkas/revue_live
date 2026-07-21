"""Append-only JSONL logging for resume–JD match analytics."""

from __future__ import annotations

import json
import logging
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_SCHEMA_VERSION = 1
_WRITE_LOCK = threading.Lock()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _match_log_dir() -> Path:
    raw = os.getenv("MATCH_LOG_DIR", "logs/matches").strip()
    return Path(raw)


def _daily_log_path(*, timestamp: datetime | None = None) -> Path:
    anchor = timestamp or datetime.now(timezone.utc)
    partition = os.getenv("MATCH_LOG_PARTITION", "daily").strip().lower()
    base = _match_log_dir()
    if partition == "single":
        return base / "matches.jsonl"
    day = anchor.strftime("%Y-%m-%d")
    return base / f"matches-{day}.jsonl"


def _extract_gemini_output(payload: dict[str, Any], report_json: dict[str, Any]) -> dict[str, Any]:
    llm_analysis = payload.get("llm_analysis")
    llm_dict = llm_analysis if isinstance(llm_analysis, dict) else {}

    summary = report_json.get("summary") if isinstance(report_json.get("summary"), dict) else {}
    comparison = payload.get("comparison") if isinstance(payload.get("comparison"), dict) else {}

    reasoning_parts: list[str] = []
    for key in ("overview", "fit_assessment", "strengths_summary", "gaps_summary"):
        value = llm_dict.get(key)
        if isinstance(value, str) and value.strip():
            reasoning_parts.append(value.strip())

    narrative = llm_dict.get("narrative")
    if isinstance(narrative, dict):
        for key in ("overview", "strengths_summary", "gaps_summary"):
            value = narrative.get(key)
            if isinstance(value, str) and value.strip():
                reasoning_parts.append(value.strip())

    return {
        "match_score": summary.get("match_score") if isinstance(summary.get("match_score"), (int, float)) else comparison.get("match_score"),
        "embedding_similarity": summary.get("embedding_similarity"),
        "fit_label": summary.get("fit_label"),
        "llm_enhanced": summary.get("llm_enhanced"),
        "llm_status": summary.get("llm_status"),
        "llm_model": summary.get("llm_model") or payload.get("llm_model_used"),
        "gemini_reasoning": "\n\n".join(reasoning_parts) if reasoning_parts else None,
        "matched_keywords": comparison.get("matched_keywords") if isinstance(comparison.get("matched_keywords"), list) else [],
        "missing_keywords": comparison.get("missing_keywords") if isinstance(comparison.get("missing_keywords"), list) else [],
        "llm_raw": llm_dict if llm_dict else None,
    }


def build_match_log_record(
    *,
    job_id: str,
    user_id: str | None,
    session_id: str | None,
    report_tier: str | None,
    target_posting_index: int | None,
    resume_text: str,
    job_descriptions: list[str],
    payload: dict[str, Any],
    report_json: dict[str, Any],
    match_id: str | None = None,
) -> dict[str, Any]:
    """Build a structured match log record suitable for JSONL export."""
    return {
        "schema_version": _SCHEMA_VERSION,
        "match_id": match_id or str(uuid.uuid4()),
        "job_id": job_id,
        "user_id": user_id,
        "session_id": session_id or job_id,
        "timestamp": _utc_now_iso(),
        "report_tier": report_tier,
        "target_posting_index": target_posting_index,
        "input": {
            "resume_text": resume_text,
            "job_descriptions": job_descriptions,
        },
        "output": _extract_gemini_output(payload, report_json),
        "feedback": None,
    }


def append_match_log(record: dict[str, Any]) -> Path | None:
    """Append one match record to the JSONL log file. Returns the file path on success."""
    log_path = _daily_log_path()
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))

    try:
        with _WRITE_LOCK:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(line)
                handle.write("\n")
        logger.info(
            "Match log appended: match_id=%s job_id=%s path=%s",
            record.get("match_id"),
            record.get("job_id"),
            log_path,
        )
        return log_path
    except Exception:
        logger.exception(
            "Failed to append match log: job_id=%s match_id=%s",
            record.get("job_id"),
            record.get("match_id"),
        )
        return None


def log_pipeline_match(
    *,
    job_id: str,
    user_id: str | None,
    report_tier: str | None,
    target_posting_index: int | None,
    resume_text: str,
    job_descriptions: list[str],
    payload: dict[str, Any],
    report_json: dict[str, Any],
) -> None:
    """Convenience wrapper used by the pipeline after report generation."""
    record = build_match_log_record(
        job_id=job_id,
        user_id=user_id,
        session_id=job_id,
        report_tier=report_tier,
        target_posting_index=target_posting_index,
        resume_text=resume_text,
        job_descriptions=job_descriptions,
        payload=payload,
        report_json=report_json,
    )
    append_match_log(record)
