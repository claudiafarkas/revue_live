"""Tests for shared report sanitization and PDF export."""

from __future__ import annotations

from api.services.report_pdf import build_report_pdf_html, render_report_pdf
from api.services.report_share import build_shared_overview
from api.services.tiers import build_access_map


def _sample_report_json() -> dict:
    return {
        "summary": {
            "match_score": 0.42,
            "embedding_similarity": 0.61,
            "fit_label": "moderate",
            "llm_enhanced": True,
        },
        "highlights": {
            "section_three_strengths": ["sql", "python"],
            "matched_keywords": ["sql", "python", "tableau"],
            "missing_keywords": ["airflow", "dbt"],
            "tool_keywords": ["sql", "python"],
        },
        "narrative": {
            "overview": "Strong analytics baseline with room to deepen pipeline evidence.",
            "strengths_summary": "You show repeated SQL and Python overlap.",
            "gaps_summary": "Pipeline orchestration language is underrepresented.",
            "role_positioning": {
                "current_resume_read": "Your resume reads most clearly as a Data Analyst profile.",
                "better_fit_roles": ["Analytics Engineer", "BI Analyst"],
                "pivot_summary": "Strengthen orchestration proof next.",
                "pivot_tips": ["Add one Airflow bullet with measurable impact."],
            },
        },
        "recommendations": [
            'Rewrite "Built dashboards for stakeholders." -> "Built SQL-backed dashboards for 4 stakeholders." | Why: Adds scope and tools.',
            "Add one quantified bullet for each missing requirement.",
        ],
    }


def test_build_shared_overview_strips_premium_fields() -> None:
    overview = build_shared_overview(_sample_report_json())

    assert overview["summary"]["fit_label"] == "moderate"
    assert overview["narrative"]["role_positioning"]["current_resume_read"].startswith("Your resume")
    assert "better_fit_roles" not in overview["narrative"]["role_positioning"]
    assert "pivot_tips" not in overview["narrative"]["role_positioning"]
    assert len(overview["recommendations"]) == 1
    assert overview["recommendations"][0].startswith("Add one quantified")


def test_build_report_pdf_html_includes_tier_appendix_for_premium() -> None:
    html = build_report_pdf_html(
        job_id="job-123",
        status="completed",
        stage="report_ready",
        report_json=_sample_report_json(),
        access=build_access_map("premium"),
        source_documents={"resume_text": "Built dashboards with SQL.", "postings": ["Data Analyst role"]},
    )

    assert "Target Role" in html
    assert "Rewrite workspace" in html
    assert "Interview Prep" in html
    assert "Uploaded Resume Text" in html


def test_build_report_pdf_html_basic_is_overview_only() -> None:
    html = build_report_pdf_html(
        job_id="job-123",
        status="completed",
        stage="report_ready",
        report_json=_sample_report_json(),
        access=build_access_map("basic"),
    )

    assert "Overall Assessment" in html
    assert "Target Role" not in html
    assert "Quick-win rewrite" not in html
    assert "Rewrite workspace" not in html
    assert "Interview Prep" not in html


def test_build_report_pdf_html_mid_includes_snapshot_and_one_tip() -> None:
    html = build_report_pdf_html(
        job_id="job-123",
        status="completed",
        stage="report_ready",
        report_json=_sample_report_json(),
        access=build_access_map("mid"),
    )

    assert "Target Role — Snapshot" in html
    assert "Quick-win rewrite tip" in html
    assert "Rewrite workspace" not in html
    assert "Interview Prep" not in html


def test_build_report_pdf_html_basic_filters_action_recommendations() -> None:
    html = build_report_pdf_html(
        job_id="job-123",
        status="completed",
        stage="report_ready",
        report_json={
            **_sample_report_json(),
            "recommendations": [
                'Add bullet under Professional Experience: "Defined metrics library." | Why: Addresses governance.',
                "Keep this general recommendation.",
            ],
        },
        access=build_access_map("basic"),
    )

    assert "Keep this general recommendation." in html
    assert "Defined metrics library." not in html


def test_render_report_pdf_returns_bytes() -> None:
    html = build_report_pdf_html(
        job_id="job-123",
        status="completed",
        stage="report_ready",
        report_json=_sample_report_json(),
        access=build_access_map("basic"),
    )
    pdf_bytes = render_report_pdf(html)

    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")
