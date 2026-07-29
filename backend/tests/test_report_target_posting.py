"""Tests for report target posting selection after Premium upgrade."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.report import router as report_router
from api.services.auth import AuthenticatedUser, require_verified_user


@pytest.fixture
def target_posting_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    app = FastAPI()
    app.include_router(report_router, prefix="/api")

    def _verified_user() -> AuthenticatedUser:
        return AuthenticatedUser(uid="user-123", email="user@example.com")

    app.dependency_overrides[require_verified_user] = _verified_user

    monkeypatch.setattr(
        "api.routes.report.set_report_target_posting",
        lambda job_id, user_uid, target_posting_index: {
            "job_id": job_id,
            "target_posting_index": target_posting_index,
        },
    )

    return TestClient(app)


def test_set_report_target_posting_route_returns_saved_index(target_posting_client: TestClient) -> None:
    response = target_posting_client.post(
        "/api/report/job-abc123/target-posting",
        json={"target_posting_index": 2},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["job_id"] == "job-abc123"
    assert payload["target_posting_index"] == 2


def test_set_report_target_posting_route_rejects_invalid_index(target_posting_client: TestClient) -> None:
    response = target_posting_client.post(
        "/api/report/job-abc123/target-posting",
        json={"target_posting_index": -1},
    )

    assert response.status_code == 422
