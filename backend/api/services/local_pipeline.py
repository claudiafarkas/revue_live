"""Local in-process pipeline runner used when Airflow is disabled."""

from __future__ import annotations

import json
import logging
import os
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

_GENERIC_TERMS = {
    "ability",
    "able",
    "across",
    "candidate",
    "candidates",
    "collaboration",
    "communication",
    "complex",
    "deliver",
    "develop",
    "experience",
    "familiarity",
    "improve",
    "knowledge",
    "maintain",
    "multiple",
    "problem",
    "problems",
    "quality",
    "requirements",
    "responsible",
    "role",
    "skills",
    "solution",
    "stakeholder",
    "stakeholders",
    "strong",
    "team",
    "teams",
    "tools",
    "work",
    "working",
}

_PHRASE_HINTS = {
    "rest api": "api",
    "restful api": "api",
    "restful apis": "api",
    "data pipeline": "pipeline",
    "data pipelines": "pipeline",
    "machine learning": "ml",
    "natural language processing": "nlp",
    "serverless": "serverless",
    "ci/cd": "ci/cd",
    "continuous integration": "ci/cd",
    "continuous delivery": "ci/cd",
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

_LLM_SYSTEM_PROMPT = (
    "You are a precise resume analyst. Return valid JSON only with keys: "
    "posting_requirements, matched_skills, missing_skills, overview, strengths_summary, gaps_summary, recommendations."
)

_LLM_USER_PROMPT_TEMPLATE = """
Analyze this resume against these job postings.

Return JSON with:
- posting_requirements: list[str]
- matched_skills: list[str]
- missing_skills: list[str]
- overview: string (2-4 sentences)
- strengths_summary: string (2-3 sentences)
- gaps_summary: string (2-3 sentences)
- recommendations: list[str] (3-7 actionable items, include rewrite-style when possible)

Resume:
{resume}

Job Postings:
{postings}
"""


def _tokenize(text: str) -> list[str]:
    tokens = [m.group(0).lower() for m in _TOKEN_RE.finditer(text)]
    return [token for token in tokens if len(token) > 2 and token not in _STOPWORDS]


def _top_keywords(text: str, *, limit: int = 30) -> list[str]:
    counts = Counter(_tokenize(text))
    return [word for word, _ in counts.most_common(limit)]


def _clean_keywords(values: list[str], *, limit: int = 40) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for raw in values:
        cleaned = raw.strip().lower()
        if not cleaned or len(cleaned) <= 2:
            continue
        if cleaned in _STOPWORDS or cleaned in _GENERIC_TERMS:
            continue
        if cleaned in seen:
            continue
        seen.add(cleaned)
        output.append(cleaned)
        if len(output) >= limit:
            break
    return output


def _extract_phrase_hits(text: str) -> list[str]:
    lowered = text.lower()
    found: list[str] = []
    for phrase, canonical in _PHRASE_HINTS.items():
        if phrase in lowered:
            found.append(canonical)
    return _clean_keywords(found, limit=20)


def _normalize_for_match(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def _is_match(requirement: str, resume_signals: set[str]) -> bool:
    if requirement in resume_signals:
        return True

    req_norm = _normalize_for_match(requirement)
    for signal in resume_signals:
        signal_norm = _normalize_for_match(signal)
        if not signal_norm:
            continue
        if req_norm == signal_norm:
            return True
        if len(req_norm) >= 4 and (req_norm in signal_norm or signal_norm in req_norm):
            return True
    return False


def _extract_requirements_from_postings(postings: list[str]) -> tuple[list[str], list[str]]:
    merged = "\n".join(postings)
    phrase_hits = _extract_phrase_hits(merged)
    token_hits = _clean_keywords(_top_keywords(merged, limit=80), limit=50)
    tool_hits = [keyword for keyword in phrase_hits + token_hits if keyword in _TOOL_KEYWORDS]
    requirements = _clean_keywords(phrase_hits + token_hits, limit=45)
    return requirements, _clean_keywords(tool_hits, limit=15)


def _extract_resume_signals(resume_text: str) -> tuple[list[str], list[str]]:
    phrase_hits = _extract_phrase_hits(resume_text)
    token_hits = _clean_keywords(_top_keywords(resume_text, limit=80), limit=50)
    tools = [keyword for keyword in phrase_hits + token_hits if keyword in _TOOL_KEYWORDS]
    signals = _clean_keywords(phrase_hits + token_hits, limit=50)
    return signals, _clean_keywords(tools, limit=15)


def _maybe_run_llm_analysis(resume_text: str, postings: list[str]) -> dict[str, Any] | None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        from google import genai  # type: ignore[import-not-found]
        from google.genai import types as genai_types  # type: ignore[import-not-found]
    except ImportError:
        logger.warning("GEMINI_API_KEY is set but google-genai is not installed; skipping LLM enhancement")
        return None

    prompt = _LLM_USER_PROMPT_TEMPLATE.format(
        resume=resume_text[:4000],
        postings=("\n---\n".join(postings))[:7000],
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=f"{_LLM_SYSTEM_PROMPT}\n\n{prompt}",
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.15,
                max_output_tokens=1800,
            ),
        )
        parsed = json.loads(response.text or "{}")
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        logger.exception("Local pipeline Gemini enhancement failed; continuing with heuristic report")

    return None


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


def _clean_text(value: str) -> str:
    return "\n".join(line.strip() for line in value.replace("\r", "\n").split("\n") if line.strip())


def _build_report(job_id: str, postings: list[str], resume_text: str) -> dict[str, Any]:
    posting_keywords, tool_keywords = _extract_requirements_from_postings(postings)
    resume_keywords, resume_tools = _extract_resume_signals(resume_text)

    resume_set = set(resume_keywords)
    matched = [keyword for keyword in posting_keywords if _is_match(keyword, resume_set)]
    missing = [keyword for keyword in posting_keywords if keyword not in matched]

    requirement_coverage = len(matched) / max(len(posting_keywords), 1)
    tool_overlap = len(set(tool_keywords) & set(resume_tools)) / max(len(tool_keywords), 1) if tool_keywords else 0.0
    embedding_similarity = round((requirement_coverage * 0.7) + (tool_overlap * 0.3), 3)
    match_score = round(requirement_coverage, 3)

    if match_score >= 0.65:
        fit_label = "strong"
    elif match_score >= 0.4:
        fit_label = "moderate"
    else:
        fit_label = "emerging"

    top_matched = matched[:4]
    top_missing = missing[:5]

    recommendations = [
        f'Rewrite "Worked on {keyword}." -> "Implemented {keyword} in production, improving [metric] by [X%]." | Why: adds measurable evidence for a key requirement.'
        for keyword in top_missing[:3]
    ]
    recommendations.extend(
        [
            f"Add one bullet showing scope, tooling, and measurable impact for {keyword}."
            for keyword in top_missing[3:5]
        ]
    )
    if not recommendations:
        recommendations = [
            "Add one quantified outcome per recent role to improve relevance and credibility.",
            "Mirror role language from postings in your summary and strongest bullets.",
            "Prioritize bullets that show ownership, scale, and measurable outcomes.",
        ]

    overview = (
        f"Your resume currently matches about {int(match_score * 100)}% of extracted posting requirements. "
        f"Strong overlaps include {', '.join(top_matched) if top_matched else 'a few baseline terms'}."
    )
    strengths_summary = (
        f"Detected strengths are concentrated around {', '.join(top_matched[:3]) if top_matched else 'core technical language'}. "
        "Keep these visible near the top of role bullets with metrics."
    )
    gaps_summary = (
        f"Under-emphasized requirements include {', '.join(top_missing[:4]) if top_missing else 'advanced role-specific requirements'}. "
        "Address these with concrete project evidence and tool-specific outcomes."
    )

    llm_analysis = _maybe_run_llm_analysis(resume_text, postings)
    if llm_analysis:
        llm_posting = _clean_keywords([value for value in llm_analysis.get("posting_requirements", []) if isinstance(value, str)], limit=45)
        llm_matched = _clean_keywords([value for value in llm_analysis.get("matched_skills", []) if isinstance(value, str)], limit=20)
        llm_missing = _clean_keywords([value for value in llm_analysis.get("missing_skills", []) if isinstance(value, str)], limit=20)

        if llm_posting:
            posting_keywords = llm_posting
        if llm_matched or llm_missing:
            matched = llm_matched or matched
            missing = llm_missing or missing
            match_score = round(len(matched) / max(len(posting_keywords), 1), 3)

        overview = str(llm_analysis.get("overview") or overview)
        strengths_summary = str(llm_analysis.get("strengths_summary") or strengths_summary)
        gaps_summary = str(llm_analysis.get("gaps_summary") or gaps_summary)

        llm_recommendations = [item.strip() for item in llm_analysis.get("recommendations", []) if isinstance(item, str) and item.strip()]
        if llm_recommendations:
            recommendations = llm_recommendations

        if match_score >= 0.65:
            fit_label = "strong"
        elif match_score >= 0.4:
            fit_label = "moderate"
        else:
            fit_label = "emerging"

    return {
        "job_id": job_id,
        "summary": {
            "match_score": match_score,
            "embedding_similarity": embedding_similarity,
            "fit_label": fit_label,
            "llm_enhanced": bool(llm_analysis),
        },
        "highlights": {
            "common_tools": tool_keywords[:12],
            "tool_keywords": tool_keywords[:12],
            "common_achievements": top_missing[:12],
            "matched_keywords": matched[:20],
            "missing_keywords": missing[:20],
            "resume_keywords": resume_keywords[:15],
            "posting_keywords": posting_keywords[:15],
            "posting_similarities": [embedding_similarity for _ in postings[:12]],
            "similarity_snapshot": {
                "semantic_similarity": embedding_similarity,
                "tool_overlap": round(tool_overlap, 3),
                "blended_similarity": embedding_similarity,
            },
        },
        "narrative": {
            "overview": overview,
            "strengths_summary": strengths_summary,
            "gaps_summary": gaps_summary,
            "role_positioning": {
                "current_resume_read": "Data/analytics profile with partial overlap to the target requirements.",
                "better_fit_roles": ["Data Analyst", "Analytics Engineer", "Data Engineer"],
                "pivot_summary": "To improve fit, emphasize direct requirement alignment and measurable outcomes per tool.",
                "pivot_tips": [
                    "Use one bullet per missing requirement with a concrete metric.",
                    "Mirror posting language for tools and responsibilities.",
                    "Move strongest matching bullets to the top of each role section.",
                ],
            },
        },
        "recommendations": recommendations[:7],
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
