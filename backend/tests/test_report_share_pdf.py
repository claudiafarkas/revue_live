"""Tests for shared report sanitization and PDF rendering."""

from __future__ import annotations

from api.services.report_pdf import render_report_pdf
from api.services.report_share import build_shared_overview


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
    assert overview["summary"]["match_score"] == 0.42
    assert "llm_enhanced" not in overview["summary"]
    assert overview["narrative"]["role_positioning"]["current_resume_read"].startswith("Your resume")
    assert "better_fit_roles" not in overview["narrative"]["role_positioning"]
    assert "pivot_tips" not in overview["narrative"]["role_positioning"]
    assert len(overview["recommendations"]) == 1
    assert overview["recommendations"][0].startswith("Add one quantified")


def test_build_shared_overview_scrubs_internal_summary_metadata() -> None:
    payload = _sample_report_json()
    payload["summary"] = {
        **payload["summary"],
        "llm_status": "enhanced",
        "llm_model": "gemini-2.5-flash",
        "internal_debug_token": "secret",
    }

    overview = build_shared_overview(payload)

    assert set(overview["summary"].keys()) == {"match_score", "embedding_similarity", "fit_label"}
    assert "llm_status" not in overview["summary"]
    assert "internal_debug_token" not in overview["summary"]


def test_render_report_pdf_returns_bytes() -> None:
    html = """<!doctype html>
<html><head><meta charset="utf-8"><title>Test</title></head>
<body><h1>Overview tab</h1><p>Section content</p></body></html>"""
    pdf_bytes = render_report_pdf(html)

    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")


def test_render_report_pdf_blocks_remote_resources() -> None:
    html = """<!doctype html>
<html><body><img src="https://example.com/logo.png" alt="logo"><p>ok</p></body></html>"""
    pdf_bytes = render_report_pdf(html)

    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")
