"""Tests for shared report sanitization and PDF rendering."""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.main import create_app
from api.services.auth import AuthenticatedUser, get_current_user
from api.services.report_pdf import render_report_pdf
from api.services.report_pdf_builder import build_merged_report_pdf_html
from api.services.report_share import build_shared_overview
from api.schemas.report_pdf import ReportPdfDocument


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


def _sample_pdf_document() -> ReportPdfDocument:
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
                    "title": "Most Common Tools and Requirements",
                    "items": ["docker", "python", "sql", "aws", "azure", "api", "terraform", "kubernetes"],
                }
            ],
            "role_guidance": {
                "primary_role": "Data Engineer",
                "current_resume_read": "Your resume reads as a data-focused engineer.",
                "better_fit_roles": ["Analytics Engineer"],
                "pivot_summary": "Add orchestration evidence.",
                "pivot_tips": ["Document one Airflow pipeline."],
            },
            "rewrite_recommendations": [
                {
                    "before": "Built dashboards.",
                    "after": "Built SQL-backed dashboards for 4 stakeholders.",
                    "why": "Adds scope and tools.",
                }
            ],
            "interview_prep": {
                "chosen_jd": {"role_title": "Data Engineer", "preview": "We need Python and SQL."},
                "paths": {
                    "primary_label": "Technical",
                    "primary_questions": ["Walk through a pipeline you owned."],
                    "secondary_label": "Behavioral",
                    "secondary_questions": ["Tell me about a tradeoff."],
                },
                "personalized": {
                    "strengths": ["Python and SQL overlap"],
                    "gap_questions": ["How would you add orchestration?"],
                    "jd_specific_questions": ["Describe your Airflow experience."],
                    "talking_points": ["Quantify dashboard impact."],
                },
            },
            "active_fit_band": {"label": "Moderate"},
            "match_band": {"label": "Moderate"},
            "embedding_band": {"label": "Strong"},
            "legend_guidance": "Focus on missing high-signal requirements.",
            "fit_guide_title": "How to read these scores",
            "fit_guide_body": "Match Score plus Alignment Similarity form your Fit Level.",
        }
    )


def test_report_pdf_document_accepts_fit_band_objects_from_frontend() -> None:
    doc = ReportPdfDocument.model_validate(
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
            "active_fit_band": {
                "label": "Moderate",
                "minMatchScore": 0.4,
                "minEmbeddingSimilarity": 0.62,
                "guidance": "Good baseline alignment.",
            },
            "match_band": {
                "label": "Moderate",
                "minMatchScore": 0.4,
                "minEmbeddingSimilarity": 0.62,
                "guidance": "Keyword track guidance.",
            },
            "embedding_band": {
                "label": "Strong",
                "minMatchScore": 0.55,
                "minEmbeddingSimilarity": 0.75,
                "guidance": "Alignment track guidance.",
            },
            "unlock_hints": {
                "target_role": {"unlock_tier": "premium", "credit_cost": 0, "price_label": "$9.99"},
                "rewrite": {"unlock_tier": "premium", "credit_cost": 0, "price_label": "$9.99"},
                "interview": {"unlock_tier": "premium", "credit_cost": 0, "price_label": "$9.99"},
            },
            "interview_prep": {
                "chosen_jd": {
                    "index": 0,
                    "preview": "Python and SQL required.",
                    "role_title": None,
                    "explicitly_chosen": False,
                    "posting_label": None,
                },
                "paths": {
                    "primary_label": "Technical",
                    "primary_questions": ["Walk through a pipeline you owned."],
                    "secondary_label": "Behavioral",
                    "secondary_questions": [],
                },
                "personalized": {
                    "strengths": [],
                    "gap_questions": [],
                    "jd_specific_questions": [],
                    "talking_points": [],
                },
            },
        }
    )

    assert doc.active_fit_band["label"] == "Moderate"
    assert doc.match_band["minMatchScore"] == 0.4


def test_build_merged_report_pdf_html_separates_keywords() -> None:
    doc = _sample_pdf_document()
    html = build_merged_report_pdf_html(doc)

    assert "docker" in html
    assert "kubernetes" in html
    assert "dockerpython" not in html
    assert "Match Score" in html
    assert "Fit Level" in html
    assert "Target Role" in html
    assert "Rewrite" in html
    assert "Interview preparation" in html
    assert "Report ID" in html
    assert "score-table" in html


def test_structured_pdf_download_post_returns_pdf(monkeypatch) -> None:
    from api.routes import report as report_routes

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://app.example.com")
    monkeypatch.setenv("JWT_SECRET", "production-test-secret-with-enough-length")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")

    client = TestClient(create_app())
    client.app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        uid="user-1",
        email="user@example.com",
    )

    def _fake_access(job_id: str, uid: str) -> dict:
        return {
            "report_tier": "premium",
            "target_role_tab": "full",
            "rewrite_tab": "full",
            "interview_tab": "full",
            "pdf_download": True,
            "expired": False,
        }

    monkeypatch.setattr(report_routes, "get_report_access", _fake_access)

    payload = _sample_pdf_document().model_dump(mode="json")
    response = client.post(
        "/api/report/revue-test123456/download",
        json=payload,
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    assert response.headers.get("X-Report-Tier") == "premium"
