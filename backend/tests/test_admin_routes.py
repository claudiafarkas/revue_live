"""Tests for admin API authorization and match JSONL logging."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.admin import require_admin, router as admin_router
from api.services.auth import AuthenticatedUser
from api.services.match_logger import append_match_log, build_match_log_record


@pytest.fixture
def admin_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("REVUE_ADMIN_EMAILS", "admin@example.com")
    monkeypatch.setenv("REVUE_ADMIN_UIDS", "")

    app = FastAPI()
    app.include_router(admin_router, prefix="/api")

    def _override_admin() -> AuthenticatedUser:
        return AuthenticatedUser(uid="admin-uid", email="admin@example.com")

    app.dependency_overrides[require_admin] = _override_admin

    monkeypatch.setattr(
        "api.routes.admin.get_admin_dashboard_metrics",
        lambda: {
            "total_users": 3,
            "reports_today": 1,
            "reports_this_week": 2,
            "credits_purchased": 0,
            "credit_revenue_note": "Stripe revenue available in Stripe dashboard once Phase 7 billing is live.",
            "trial_users": 2,
            "paid_report_users": 1,
            "trial_to_paid_users": 1,
            "trial_to_paid_conversion_rate": 0.5,
        },
    )

    return TestClient(app)


@pytest.fixture
def non_admin_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("REVUE_ADMIN_EMAILS", "admin@example.com")
    monkeypatch.setenv("REVUE_ADMIN_UIDS", "")

    app = FastAPI()
    app.include_router(admin_router, prefix="/api")
    return TestClient(app)


def test_admin_dashboard_requires_auth(non_admin_client: TestClient) -> None:
    response = non_admin_client.get("/api/admin/dashboard")
    assert response.status_code == 401


def test_admin_dashboard_returns_404_for_non_admin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REVUE_ADMIN_EMAILS", "admin@example.com")
    monkeypatch.setenv("REVUE_ADMIN_UIDS", "")

    from api.services.auth import get_current_user

    app = FastAPI()
    app.include_router(admin_router, prefix="/api")

    def _non_admin() -> AuthenticatedUser:
        return AuthenticatedUser(uid="regular-user", email="user@example.com")

    app.dependency_overrides[get_current_user] = _non_admin
    client = TestClient(app)

    response = client.get("/api/admin/dashboard", headers={"Authorization": "Bearer fake-token"})
    assert response.status_code == 404


def test_admin_dashboard_ok_for_admin(admin_client: TestClient) -> None:
    response = admin_client.get("/api/admin/dashboard")
    assert response.status_code == 200
    body = response.json()
    assert body["total_users"] == 3
    assert body["reports_today"] == 1
    assert body["trial_to_paid_conversion_rate"] == 0.5


def test_build_match_log_record_includes_feedback_placeholder() -> None:
    record = build_match_log_record(
        job_id="job-123",
        user_id="user-abc",
        session_id="job-123",
        report_tier="basic",
        target_posting_index=0,
        resume_text="Senior engineer with Python experience.",
        job_descriptions=["Looking for a Python backend engineer."],
        payload={
            "comparison": {
                "match_score": 0.72,
                "matched_keywords": ["python"],
                "missing_keywords": ["kubernetes"],
            },
            "llm_analysis": {
                "overview": "Strong Python alignment.",
                "fit_assessment": "moderate",
            },
            "llm_model_used": "gemini-2.5-flash",
        },
        report_json={
            "summary": {
                "match_score": 0.72,
                "llm_enhanced": True,
                "llm_status": "enhanced",
                "llm_model": "gemini-2.5-flash",
            }
        },
        match_id="match-fixed-id",
    )

    assert record["match_id"] == "match-fixed-id"
    assert record["user_id"] == "user-abc"
    assert record["session_id"] == "job-123"
    assert record["feedback"] is None
    assert record["input"]["resume_text"].startswith("Senior engineer")
    assert record["output"]["gemini_reasoning"] == "Strong Python alignment.\n\nmoderate"
    assert record["schema_version"] == 1


def test_append_match_log_writes_jsonl(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MATCH_LOG_DIR", str(tmp_path))
    monkeypatch.setenv("MATCH_LOG_PARTITION", "single")

    record = build_match_log_record(
        job_id="job-999",
        user_id="user-999",
        session_id="job-999",
        report_tier="trial",
        target_posting_index=None,
        resume_text="Resume body",
        job_descriptions=["JD body"],
        payload={"comparison": {"match_score": 0.5}},
        report_json={"summary": {"match_score": 0.5}},
        match_id="match-999",
    )

    log_path = append_match_log(record)
    assert log_path is not None
    assert log_path.exists()

    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    parsed = json.loads(lines[0])
    assert parsed["match_id"] == "match-999"
    assert parsed["job_id"] == "job-999"
