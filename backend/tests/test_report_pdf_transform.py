"""Tests for PDF-only report de-duplication transform."""

from __future__ import annotations

from api.schemas.report_pdf import ReportPdfDocument
from api.services.report_pdf_builder import build_merged_report_pdf_html
from api.services.report_pdf_transform import transform_report_for_pdf


def _rich_pdf_document() -> ReportPdfDocument:
    bio = "Your resume reads as a data-focused engineer with repeated SQL and Python evidence."
    positioning = "Your resume reads as a data-focused engineer with repeated SQL and Python evidence and should emphasize orchestration next."
    return ReportPdfDocument.model_validate(
        {
            "job_id": "revue-test123456",
            "status": "completed",
            "stage": "report_ready",
            "access": {
                "report_tier": "premium",
                "target_role_tab": "full",
                "rewrite_tab": "full",
                "interview_tab": "full",
                "pdf_download": True,
            },
            "report_summary": {
                "match_score": "64%",
                "embedding_similarity": "68%",
                "combined_fit_score": "66%",
                "fit_label": "MODERATE",
            },
            "core_sections": [
                {
                    "title": "Overall Assessment",
                    "body": bio + " You show analytics depth across multiple roles.",
                },
                {
                    "title": "Most Common Tools and Requirements",
                    "items": ["python", "sql", "airflow"],
                },
                {
                    "title": "Where Your Resume Is Strongest",
                    "items": ["python", "sql"],
                },
                {
                    "title": "What's Missing or Under-Emphasized",
                    "items": ["airflow", "dbt"],
                },
            ],
            "recommendation_section": {
                "title": "Recommended Next Steps",
                "items": ["Add one orchestration bullet with measurable impact."],
            },
            "role_guidance": {
                "primary_role": "Data Engineer",
                "current_resume_read": bio,
                "better_fit_roles": ["Analytics Engineer"],
                "pivot_summary": "Add orchestration evidence.",
                "pivot_tips": ["Document one Airflow pipeline."],
            },
            "grouped_recommendations": {
                "others": ["Add one orchestration bullet with measurable impact."],
            },
            "matched_keywords": ["python", "sql"],
            "missing_keywords": ["airflow", "dbt"],
            "rewrite_recommendations": [
                {
                    "before": "Built dashboards.",
                    "after": "Built SQL-backed dashboards for 4 stakeholders.",
                    "why": "Adds scope and tools.",
                }
            ],
            "premium_target_role": {
                "positioning_statement": positioning,
                "pivot_plan": [
                    {
                        "phase": "Week 1",
                        "timeframe": "Days 1-7",
                        "focus": "Add orchestration proof.",
                        "actions": ["Action one", "Action two", "Action three"],
                    }
                ],
            },
            "premium_rewrite": {
                "glance": {
                    "overall": "72",
                    "label": "Strong",
                    "headline": "Recruiters can scan your tools quickly.",
                },
                "deep_dive": {"summary": "Needs stronger impact metrics.", "sections": []},
                "ats_resume_text": "FULL RESUME TEXT " * 200,
            },
            "interview_prep": {
                "chosen_jd": {
                    "role_title": "Data Engineer",
                    "preview": "We need Python and SQL. " * 40,
                    "explicitly_chosen": True,
                },
                "paths": {
                    "primary_label": "Technical",
                    "primary_questions": ["Q1", "Q2", "Q3"],
                    "secondary_label": "Behavioral",
                    "secondary_questions": ["Q4", "Q5", "Q6"],
                },
                "personalized": {
                    "strengths": ["python"],
                    "gap_questions": ["How would you add orchestration?"],
                    "jd_specific_questions": ["Describe Airflow experience."],
                    "talking_points": ["Quantify dashboard impact.", "Extra point"],
                },
            },
            "target_role_snapshot": {
                "top_strengths": ["python"],
                "top_gaps": ["airflow"],
            },
            "source_documents": {
                "resume_text": "FULL RESUME TEXT " * 200,
                "postings": ["Posting body " * 100],
            },
            "active_fit_band": {"label": "Moderate", "guidance": "Good baseline alignment."},
            "legend_guidance": "Focus on missing high-signal requirements.",
            "fit_guide_body": "Match Score tracks keyword overlap with your postings; Alignment Similarity tracks broader experience fit.",
        }
    )


def test_transform_deduplicates_bio_and_caps_interview_questions() -> None:
    view = transform_report_for_pdf(_rich_pdf_document())

    assert view.overview.bio
    assert len(view.overview.highlight_bullets) == 3
    assert view.interview is not None
    assert len(view.interview.questions) <= 5
    assert len(view.interview.talking_points) <= 3
    assert view.rewrite is not None
    assert view.rewrite.glance is not None


def test_transform_skips_overlapping_positioning_and_limits_pivot_actions() -> None:
    view = transform_report_for_pdf(_rich_pdf_document())

    assert view.target_role is not None
    assert view.target_role.positioning_statement is None
    assert view.target_role.pivot_plan
    assert len(view.target_role.pivot_plan[0].actions) <= 2


def test_pdf_html_excludes_fit_legend_and_raw_resume() -> None:
    html = build_merged_report_pdf_html(_rich_pdf_document())

    assert "Fit Legend" not in html
    assert "FULL RESUME TEXT" not in html
    assert "Priority takeaways" in html
    assert "As shown in your Overview" in html
