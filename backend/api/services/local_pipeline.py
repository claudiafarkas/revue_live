"""Local in-process pipeline runner used when Airflow is disabled."""

from __future__ import annotations

import logging
from typing import Any

import psycopg

from api.services.database import connection_string
from api.services.match_logger import log_pipeline_match
from api.services.pipeline_tasks.clean_text import clean_pipeline_inputs
from api.services.pipeline_tasks.compare_resume import compare_pipeline_inputs
from api.services.pipeline_tasks.extract_resume_features import extract_resume_features_from_payload
from api.services.pipeline_tasks.generate_embeddings import generate_embeddings_from_payload
from api.services.pipeline_tasks.generate_report import generate_report_from_payload
from api.services.on_demand_llm import trigger_premium_sections_after_pipeline
from api.services.pipeline_tasks.llm_analysis import analyze_with_llm

logger = logging.getLogger(__name__)


def _load_pipeline_inputs(job_id: str) -> tuple[list[str], str]:
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT posting_text
                FROM job_postings
                WHERE job_id = %s
                ORDER BY posting_index ASC;
                """,
                (job_id,),
            )
            postings = [row[0] for row in cur.fetchall() if row and isinstance(row[0], str) and row[0].strip()]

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
            row = cur.fetchone()

    if not postings:
        raise ValueError(f"No job postings found for job_id '{job_id}'")
    if row is None or row[0] is None:
        raise ValueError(f"No resume bytes found for job_id '{job_id}'")

    # Import lazily to avoid circular imports at module load time.
    from api.services.database import _extract_resume_text_from_bytes

    resume_text = _extract_resume_text_from_bytes(row[0])
    if not resume_text:
        raise ValueError(f"Resume extraction returned empty text for job_id '{job_id}'")

    return postings, resume_text


def _upsert_report_state(job_id: str, *, status_value: str, stage_value: str) -> None:
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO reports (job_id, user_uid, status, stage)
                VALUES (
                    %s,
                    COALESCE((SELECT user_uid FROM job_batches WHERE job_id = %s), 'legacy'),
                    %s,
                    %s
                )
                ON CONFLICT (job_id)
                DO UPDATE SET
                    status = EXCLUDED.status,
                    stage = EXCLUDED.stage,
                    report_json = CASE WHEN EXCLUDED.status = 'processing' THEN NULL ELSE reports.report_json END,
                    updated_at = NOW();
                """,
                (job_id, job_id, status_value, stage_value),
            )


def _save_report_json(job_id: str, report_json: dict[str, Any]) -> None:
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO reports (job_id, user_uid, status, stage, report_json, generated_at)
                VALUES (
                    %s,
                    COALESCE((SELECT user_uid FROM job_batches WHERE job_id = %s), 'legacy'),
                    'completed',
                    'report_ready',
                    %s::jsonb,
                    NOW()
                )
                ON CONFLICT (job_id)
                DO UPDATE SET
                    status = EXCLUDED.status,
                    stage = EXCLUDED.stage,
                    report_json = EXCLUDED.report_json,
                    generated_at = EXCLUDED.generated_at,
                    updated_at = NOW();
                """,
                (job_id, job_id, psycopg.types.json.Jsonb(report_json)),
            )


def _load_job_metadata(job_id: str) -> dict[str, Any]:
    with psycopg.connect(connection_string()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user_uid, workflow_tier, target_posting_index
                FROM job_batches
                WHERE job_id = %s;
                """,
                (job_id,),
            )
            row = cur.fetchone()
    if row is None:
        return {"user_uid": None, "report_tier": None, "target_posting_index": None}
    return {
        "user_uid": row[0],
        "report_tier": row[1],
        "target_posting_index": row[2] if isinstance(row[2], int) else None,
    }


def _run_legacy_pipeline_chain(job_id: str, postings: list[str], resume_text: str) -> tuple[dict[str, Any], dict[str, Any]]:
    payload: dict[str, Any] = {
        "job_id": job_id,
        "postings": postings,
        "resume_text": resume_text,
    }

    _upsert_report_state(job_id, status_value="processing", stage_value="loading_postings")
    _upsert_report_state(job_id, status_value="processing", stage_value="cleaning_text")
    payload = clean_pipeline_inputs(payload)

    _upsert_report_state(job_id, status_value="processing", stage_value="extracting_resume_features")
    payload = extract_resume_features_from_payload(payload)

    _upsert_report_state(job_id, status_value="processing", stage_value="comparing_requirements")
    payload = compare_pipeline_inputs(payload)

    _upsert_report_state(job_id, status_value="processing", stage_value="analyzing_with_llm")
    payload = analyze_with_llm(payload)

    _upsert_report_state(job_id, status_value="processing", stage_value="generating_embeddings")
    payload = generate_embeddings_from_payload(payload)

    _upsert_report_state(job_id, status_value="processing", stage_value="generating_report")
    payload = generate_report_from_payload(payload)

    report_json = payload.get("report_json")
    if not isinstance(report_json, dict):
        raise RuntimeError("Legacy pipeline did not produce report_json")

    summary = report_json.get("summary")
    if not isinstance(summary, dict):
        summary = {}
        report_json["summary"] = summary
    summary["llm_enhanced"] = bool(payload.get("llm_analysis"))
    summary["llm_status"] = "enhanced" if payload.get("llm_analysis") else str(payload.get("llm_skip_reason", "unknown"))
    llm_model_used = payload.get("llm_model_used")
    if isinstance(llm_model_used, str) and llm_model_used.strip():
        summary["llm_model"] = llm_model_used.strip()

    logger.info(
        "Local pipeline chain finished: job_id=%s llm_enhanced=%s llm_status=%s llm_model=%s",
        job_id,
        summary["llm_enhanced"],
        summary["llm_status"],
        summary.get("llm_model"),
    )

    return report_json, payload


def run_local_pipeline(job_id: str) -> None:
    """Execute the processing pipeline in-process and persist report outputs."""
    logger.info("Starting local pipeline run: job_id=%s", job_id)
    try:
        _upsert_report_state(job_id, status_value="processing", stage_value="extracting_resume_text")
        postings, resume_text = _load_pipeline_inputs(job_id)
        metadata = _load_job_metadata(job_id)

        report_json, pipeline_payload = _run_legacy_pipeline_chain(job_id, postings, resume_text)
        _save_report_json(job_id, report_json)

        log_pipeline_match(
            job_id=job_id,
            user_id=metadata.get("user_uid") if isinstance(metadata.get("user_uid"), str) else None,
            report_tier=metadata.get("report_tier") if isinstance(metadata.get("report_tier"), str) else None,
            target_posting_index=metadata.get("target_posting_index"),
            resume_text=resume_text,
            job_descriptions=postings,
            payload=pipeline_payload,
            report_json=report_json,
        )

        trigger_premium_sections_after_pipeline(job_id)

        logger.info("Completed local pipeline run: job_id=%s", job_id)
    except Exception:
        logger.exception("Local pipeline failed: job_id=%s", job_id)
        try:
            _upsert_report_state(job_id, status_value="failed", stage_value="pipeline_failed")
        except Exception:
            logger.exception("Failed to mark local pipeline as failed: job_id=%s", job_id)
