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
                "items": ["Add one orchestration bullet with measurable impact. | Why: Closes the top posting gap."],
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
                },
                {
                    "before": "Used Python.",
                    "after": "Used Python to automate ETL for 2 pipelines.",
                    "why": "Adds orchestration context.",
                },
            ],
            "premium_target_role": {
                "positioning_statement": positioning,
                "pivot_plan": [
                    {
                        "phase": "Week 1",
                        "timeframe": "Days 1-7",
                        "focus": "Add orchestration proof.",
                        "actions": [
                            {"text": "Action one", "sub_points": ["Example bullet", "Keyword: Airflow"]},
                            "Action two",
                            "Action three",
                        ],
                    },
                    {
                        "phase": "Week 4",
                        "timeframe": "Days 22-28",
                        "focus": "Finalize portfolio narrative.",
                        "actions": ["Action A", "Action B"],
                    },
                ],
            },
            "premium_rewrite": {
                "glance": {
                    "overall": "84",
                    "label": "Strong",
                    "headline": "Recruiters can scan your tools quickly.",
                    "signals": [
                        {"label": "6-second scan", "score": "84", "note": "Role story is visible."},
                        {"label": "Keyword alignment", "score": "100", "note": "Posting keywords represented."},
                        {"label": "Impact evidence", "score": "75", "note": "Add more metrics."},
                    ],
                },
                "deep_dive": {
                    "intro": "Needs stronger impact metrics.",
                    "scoreSections": [
                        {
                            "label": "6-second scan",
                            "score": 84,
                            "whatDrivesIt": "Role story is visible.",
                            "focusNext": "Lead with target role and one metric.",
                        }
                    ],
                    "resumeSections": [
                        {
                            "title": "Summary / headline",
                            "present": True,
                            "read": "Summary is concise.",
                            "suggestion": "Open with target role and one metric.",
                        }
                    ],
                },
                "ats_resume_text": "SUMMARY\nData engineer with SQL and Python depth.",
                "formatting_notes": ["Use a single-column layout."],
                "keywords_added": ["airflow"],
            },
            "interview_prep": {
                "chosen_jd": {
                    "role_title": "Data Engineer",
                    "preview": "We need Python and SQL.",
                    "explicitly_chosen": True,
                },
                "paths": {
                    "primary_label": "Technical",
                    "primary_questions": ["Q1", "Q2", "Q3", "Q4"],
                    "secondary_label": "Behavioral",
                    "secondary_questions": ["Q5", "Q6", "Q7"],
                },
                "personalized": {
                    "strengths": ["python"],
                    "gap_questions": ["How would you add orchestration?"],
                    "jd_specific_questions": ["Describe Airflow experience."],
                    "talking_points": ["Quantify dashboard impact.", "Extra point"],
                },
                "tool_prep": [
                    {
                        "tool": "Python",
                        "status_label": "Ready",
                        "practice_ideas": ["Review pandas groupby patterns."],
                    }
                ],
                "questions_to_ask": {
                    "jd_specific": ["How does the team use Airflow today?"],
                    "general": ["What does success look like in the first 90 days?"],
                },
            },
            "target_role_snapshot": {
                "top_strengths": ["python"],
                "top_gaps": ["airflow"],
                "posting_similarities": [0.73, 0.82, 0.73],
                "target_posting_label": "Data Engineer at Acme",
                "target_posting_fit_score": 0.82,
            },
            "source_documents": {
                "resume_text": "Jane Doe\nData Engineer\nBuilt dashboards.",
                "postings": ["We need Python and SQL.", "Looking for Airflow experience."],
                "target_posting_index": 0,
            },
            "active_fit_band": {"label": "Moderate", "guidance": "Good baseline alignment."},
            "match_band": {"label": "Moderate", "guidance": "Keyword track guidance."},
            "embedding_band": {"label": "Strong", "guidance": "Alignment track guidance."},
            "legend_guidance": "Focus on missing high-signal requirements.",
            "fit_guide_title": "How to read these scores",
            "fit_guide_body": "Match Score tracks keyword overlap with your postings; Alignment Similarity tracks broader experience fit.",
            "fit_bands": [
                {
                    "label": "Moderate",
                    "min_match_score": 0.4,
                    "min_embedding_similarity": 0.62,
                    "guidance": "Good baseline alignment.",
                }
            ],
            "fit_scores": {"match_score": 0.64, "embedding_similarity": 0.68},
        }
    )


def test_transform_preserves_unique_content() -> None:
    view = transform_report_for_pdf(_rich_pdf_document())

    assert view.overview.bio
    assert len(view.overview.highlight_bullets) == 3
    assert view.fit_scoring is not None
    assert view.fit_scoring.guide_body
    assert view.target_role is not None
    assert view.target_role.primary_role == "Data Engineer"
    assert len(view.target_role.pivot_plan) == 2
    assert len(view.target_role.pivot_plan[0].actions) == 3
    assert view.target_role.pivot_plan[0].actions[0].text == "Action one"
    assert len(view.target_role.pivot_plan[0].actions[0].sub_points) == 2
    assert len(view.target_role.posting_similarities) == 3
    assert view.target_role.posting_similarities[1].score == "82%"
    assert view.rewrite is not None
    assert len(view.rewrite.rewrites) == 2
    assert view.rewrite.glance is not None
    assert len(view.rewrite.glance.signals) == 3
    assert len(view.interview.tool_prep) == 1
    assert view.interview.questions_to_ask.jd_specific
    assert view.rewrite.deep_dive is not None
    assert len(view.rewrite.deep_dive.score_sections) == 1
    assert len(view.rewrite.deep_dive.resume_sections) == 1
    assert view.rewrite.ats_resume_text
    assert view.interview is not None
    assert len(view.interview.paths) == 2
    assert len(view.interview.paths[0].questions) == 4
    assert view.interview.strengths
    assert view.interview.jd_specific_questions
    assert view.source_documents is not None
    assert view.source_documents.resume_text
    assert len(view.source_documents.postings) == 2


def test_transform_skips_overlapping_positioning_only() -> None:
    view = transform_report_for_pdf(_rich_pdf_document())

    assert view.target_role is not None
    assert view.target_role.positioning_statement is None


def test_pdf_html_is_comprehensive_black_and_white_deliverable() -> None:
    html = build_merged_report_pdf_html(_rich_pdf_document())

    assert "Your Revue.ai Report" in html
    assert "Table of Contents" in html
    assert "toc-table" in html
    assert "toc-name-main" in html
    assert "toc-name-child" in html
    assert "toc-row-main" in html
    assert "toc-row-child" in html
    assert "i." in html
    assert "subsection-heading" in html
    assert "section-rule" in html
    assert "At a Glance" in html
    assert "glance-section" in html
    assert "toc-sheet" in html
    assert "inline-label" in html
    assert "cover-meta-line" in html
    assert "Generated:" in html
    assert "tab-heading" in html
    assert "nested-item" in html
    assert "mono-doc" in html
    assert "header_content" in html
    assert "footer_content" in html
    assert "pdf:pagenumber" in html
    assert "Fit Legend" in html
    assert "How to read these scores" in html
    assert "Overall Assessment" in html
    assert "Role Snapshot" in html
    assert "Identified role family:" in html
    assert "Most Common Tools and Requirements" in html
    assert "Revue Rewrite tab" not in html
    assert "Revue Interview Prep tab" not in html
    assert "additional questions available" not in html
    assert "Posting similarity scores" in html
    assert "6-second scan" in html
    assert "Deeper Read" in html
    assert "Score breakdown" in html
    assert "Resume section read" in html
    assert "Resume Scan Review" in html
    assert "ATS-Friendly Resume Draft" in html
    assert "Technical" in html
    assert "Lead with these strengths" in html
    assert "Questions mapped to this JD" in html
    assert "Tools to Practice" in html
    assert "Questions to Ask Them" in html
    assert "Your uploaded materials" in html
    assert "Uploaded resume" in html
    assert "Job posting 1" in html
    assert "source-prose" in html
    assert "ats-resume-doc" in html
    assert "cover-logo" in html
    assert "fit-scoring-table" in html
    assert "84%" in html
    assert "rec-why-line" in html
    assert "Example bullet" in html
    assert "PTSans" in html
    assert "5d7767" in html
    assert "running-meta" not in html
