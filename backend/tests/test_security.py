"""Security-focused route and workflow guard tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.services.database import should_queue_pipeline_after_resume
from api.services.jwt_auth import supabase_user_email_verified


@pytest.fixture
def production_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://app.example.com")
    monkeypatch.setenv("JWT_SECRET", "production-test-secret-with-enough-length")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    return TestClient(create_app())


def test_legacy_auth_routes_removed(production_client: TestClient) -> None:
    paths = {getattr(route, "path", "") for route in production_client.app.routes}

    assert "/api/auth/signup" not in paths
    assert "/api/auth/login" not in paths
    assert production_client.get("/api/auth/signup").status_code == 404
    assert production_client.get("/api/auth/login").status_code == 404


def test_openapi_docs_disabled_in_production(production_client: TestClient) -> None:
    assert production_client.app.openapi_url is None
    assert production_client.get("/docs").status_code == 404
    assert production_client.get("/redoc").status_code == 404
    assert production_client.get("/openapi.json").status_code == 404

    root = production_client.get("/")
    assert root.status_code == 200
    assert "docs" not in root.json()


def test_openapi_docs_enabled_in_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "local")
    client = TestClient(create_app())

    assert client.app.openapi_url == "/openapi.json"
    assert client.get("/docs").status_code == 200


def test_should_queue_pipeline_after_resume_matrix() -> None:
    assert should_queue_pipeline_after_resume(None) is False

    awaiting_state = {"credits_consumed": True, "report_status": "queued_for_processing", "report_available": False}
    assert should_queue_pipeline_after_resume(awaiting_state) is True

    completed_state = {"credits_consumed": True, "report_status": "completed", "report_available": True}
    assert should_queue_pipeline_after_resume(completed_state) is False

    processing_state = {"credits_consumed": True, "report_status": "processing", "report_available": False}
    assert should_queue_pipeline_after_resume(processing_state) is False

    failed_state = {"credits_consumed": True, "report_status": "failed", "report_available": False}
    assert should_queue_pipeline_after_resume(failed_state) is True


def test_supabase_user_email_verified_requires_confirmation_timestamp() -> None:
    assert supabase_user_email_verified({"email_confirmed_at": "2026-01-01T00:00:00Z"}) is True
    assert supabase_user_email_verified({"confirmed_at": "2026-01-01T00:00:00Z"}) is True
    assert supabase_user_email_verified({"email": "user@example.com"}) is False


def test_workflow_start_requires_verified_email_in_production(
    production_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from api.services.auth import AuthenticatedUser, get_current_user

    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-role-key")

    production_client.app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        uid="user-1",
        email="user@example.com",
    )

    def _reject_unverified(_token: str) -> None:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please confirm your email before starting or upgrading a report workflow.",
        )

    monkeypatch.setattr("api.services.auth.assert_supabase_email_verified", _reject_unverified)

    response = production_client.post(
        "/api/user/workflow/start",
        json={"workflow_tier": "trial"},
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 403
    assert "confirm your email" in response.json()["detail"].lower()


def test_pdf_download_rejects_client_html_post(monkeypatch: pytest.MonkeyPatch) -> None:
    from api.routes import report as report_routes
    from api.services.auth import AuthenticatedUser, get_current_user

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
            "report_tier": "mid",
            "target_role_tab": "snapshot",
            "rewrite_tab": "one_tip",
            "interview_tab": "teaser",
            "pdf_download": True,
            "expired": False,
        }

    monkeypatch.setattr(report_routes, "get_report_access", _fake_access)

    response = client.post(
        "/api/report/revue-test123456/download",
        json={"html": "<html><body><p>test</p></body></html>"},
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 400


def test_connection_string_requires_ssl_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    from api.services.database import connection_string

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DB_HOST", "db.example.com")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "revue")
    monkeypatch.setenv("DB_USER", "revue")
    monkeypatch.setenv("DB_PASSWORD", "secret")
    monkeypatch.delenv("DB_SSLMODE", raising=False)

    assert "sslmode=require" in connection_string()


def test_connection_string_prefers_ssl_in_local(monkeypatch: pytest.MonkeyPatch) -> None:
    from api.services.database import connection_string

    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "5434")
    monkeypatch.setenv("DB_NAME", "revue")
    monkeypatch.setenv("DB_USER", "revue")
    monkeypatch.setenv("DB_PASSWORD", "secret")
    monkeypatch.delenv("DB_SSLMODE", raising=False)

    assert "sslmode=prefer" in connection_string()


def test_shared_report_response_omits_job_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://app.example.com")
    monkeypatch.setenv("JWT_SECRET", "production-test-secret-with-enough-length")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")

    sample_json = {
        "summary": {"match_score": 0.5, "embedding_similarity": 0.6, "fit_label": "moderate"},
        "highlights": {"matched_keywords": ["python"]},
        "narrative": {"overview": "Overview text."},
        "recommendations": [],
    }

    monkeypatch.setattr(
        "api.routes.share.get_shared_report_by_token",
        lambda _token: {
            "job_id": "revue-secret123456",
            "status": "completed",
            "stage": "report_ready",
            "report_json": sample_json,
            "expired": False,
        },
    )

    client = TestClient(create_app())
    response = client.get("/api/share/test-token-123")
    assert response.status_code == 200
    body = response.json()
    assert "job_id" not in body
    assert body["status"] == "completed"
    assert body["overview"]["summary"]["fit_label"] == "moderate"


def test_request_body_size_limit_rejects_oversized_payload(production_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAX_REQUEST_BODY_BYTES", "1024")

    client = TestClient(create_app())
    response = client.post(
        "/api/user/workflow/start",
        content=b"x" * 1500,
        headers={
            "Authorization": "Bearer test-token",
            "Content-Type": "application/json",
            "Content-Length": "1500",
        },
    )
    assert response.status_code == 413


def test_job_postings_consumes_workflow_credits(monkeypatch: pytest.MonkeyPatch) -> None:
    from api.services.auth import AuthenticatedUser, require_verified_user

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://app.example.com")
    monkeypatch.setenv("JWT_SECRET", "production-test-secret-with-enough-length")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")

    consumed: list[str] = []

    monkeypatch.setattr("api.routes.job_postings.save_job_postings", lambda **_kwargs: None)
    monkeypatch.setattr(
        "api.routes.job_postings.check_workflow_eligibility",
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(
        "api.routes.job_postings.consume_workflow_credits",
        lambda _uid, job_id, **_: consumed.append(job_id) or "trial",
    )

    client = TestClient(create_app())
    client.app.dependency_overrides[require_verified_user] = lambda: AuthenticatedUser(
        uid="user-1",
        email="user@example.com",
    )

    response = client.post(
        "/api/job-postings",
        json={
            "postings": ["a" * 80, "b" * 80, "c" * 80],
            "workflow_tier": "trial",
        },
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 202
    assert len(consumed) == 1
    assert consumed[0].startswith("revue-")
