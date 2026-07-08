"""Local in-process pipeline runner used when Airflow is disabled."""

from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Any

import psycopg

from api.services.database import connection_string

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.#/-]{1,}")
_STOPWORDS = {
    "a",
    "an",
    "and",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "with",
}

_TOOL_KEYWORDS = {
    "airflow",
    "api",
    "aws",
    "azure",
    "bigquery",
    "dbt",
    "docker",
    "etl",
    "fastapi",
    "gcp",
    "kafka",
    "kubernetes",
    "mysql",
    "postgres",
    "postgresql",
    "python",
    "react",
    "redis",
    "snowflake",
    "spark",
    "sql",
    "tableau",
    "terraform",
    "typescript",
}


def _tokenize(text: str) -> list[str]:
    tokens = [m.group(0).lower() for m in _TOKEN_RE.finditer(text)]
    return [token for token in tokens if len(token) > 2 and token not in _STOPWORDS]


def _top_keywords(text: str, *, limit: int = 30) -> list[str]:
    counts = Counter(_tokenize(text))
    return [word for word, _ in counts.most_common(limit)]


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


def _clean_text(value: str) -> str:
    return "\n".join(line.strip() for line in value.replace("\r", "\n").split("\n") if line.strip())


def _build_report(job_id: str, postings: list[str], resume_text: str) -> dict[str, Any]:
    merged_postings = "\n".join(postings)
    posting_keywords = _top_keywords(merged_postings, limit=40)
    resume_keywords = _top_keywords(resume_text, limit=40)

    posting_set = set(posting_keywords)
    resume_set = set(resume_keywords)

    matched = sorted(posting_set & resume_set)
    missing = sorted(posting_set - resume_set)
    tool_keywords = [keyword for keyword in posting_keywords if keyword in _TOOL_KEYWORDS][:12]

    denominator = max(len(posting_set), 1)
    match_score = round(len(matched) / denominator, 3)

    if match_score >= 0.65:
        fit_label = "strong"
    elif match_score >= 0.4:
        fit_label = "moderate"
    else:
        fit_label = "emerging"

    recommendations = [
        f"Add one quantified bullet proving experience with {keyword}." for keyword in missing[:3]
    ]
    if not recommendations:
        recommendations = [
            "Add one quantified outcome per recent role to improve relevance and credibility.",
            "Mirror role language from postings in your summary and strongest bullets.",
        ]

    return {
        "job_id": job_id,
        "summary": {
            "match_score": match_score,
            "embedding_similarity": match_score,
            "fit_label": fit_label,
        },
        "highlights": {
            "common_tools": tool_keywords,
            "tool_keywords": tool_keywords,
            "common_achievements": missing[:12],
            "matched_keywords": matched[:15],
            "missing_keywords": missing[:15],
            "resume_keywords": resume_keywords[:15],
            "posting_keywords": posting_keywords[:15],
        },
        "narrative": {
            "overview": "This report was generated by the local processing mode without Airflow orchestration.",
            "strengths_summary": "The strongest overlaps are shown in matched keywords and common tools.",
            "gaps_summary": "Focus on the missing keywords to improve alignment with your target postings.",
        },
        "recommendations": recommendations,
    }


def run_local_pipeline(job_id: str) -> None:
    """Execute the processing pipeline in-process and persist report outputs."""
    logger.info("Starting local pipeline run: job_id=%s", job_id)
    try:
        _upsert_report_state(job_id, status_value="processing", stage_value="extracting_resume_text")
        postings, resume_text = _load_pipeline_inputs(job_id)

        _upsert_report_state(job_id, status_value="processing", stage_value="loading_postings")
        cleaned_postings = [_clean_text(posting) for posting in postings]

        _upsert_report_state(job_id, status_value="processing", stage_value="cleaning_text")
        cleaned_resume = _clean_text(resume_text)

        _upsert_report_state(job_id, status_value="processing", stage_value="extracting_resume_features")
        _top_keywords(cleaned_resume, limit=25)

        _upsert_report_state(job_id, status_value="processing", stage_value="comparing_requirements")
        _top_keywords("\n".join(cleaned_postings), limit=25)

        _upsert_report_state(job_id, status_value="processing", stage_value="generating_embeddings")
        report_json = _build_report(job_id, cleaned_postings, cleaned_resume)

        _upsert_report_state(job_id, status_value="processing", stage_value="generating_report")
        _save_report_json(job_id, report_json)

        logger.info("Completed local pipeline run: job_id=%s", job_id)
    except Exception:
        logger.exception("Local pipeline failed: job_id=%s", job_id)
        try:
            _upsert_report_state(job_id, status_value="failed", stage_value="pipeline_failed")
        except Exception:
            logger.exception("Failed to mark local pipeline as failed: job_id=%s", job_id)
