"""Tests for account deletion authorization."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.user import router as user_router
from api.services.auth import AuthenticatedUser, require_verified_user


@pytest.fixture
def delete_account_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("REVUE_ADMIN_EMAILS", "admin@example.com")
    monkeypatch.setenv("REVUE_ADMIN_UIDS", "")

    app = FastAPI()
    app.include_router(user_router, prefix="/api")

    def _verified_user() -> AuthenticatedUser:
        return AuthenticatedUser(uid="user-123", email="user@example.com")

    app.dependency_overrides[require_verified_user] = _verified_user

    monkeypatch.setattr(
        "api.routes.user.delete_user_account",
        lambda user_uid, email=None: {"user_uid": user_uid, "deleted": {}},
    )

    return TestClient(app)


def test_delete_account_route_deletes_current_user(delete_account_client: TestClient) -> None:
    response = delete_account_client.delete("/api/user/account")

    assert response.status_code == 200
    payload = response.json()
    assert payload["user_uid"] == "user-123"
    assert payload["detail"] == "Account deleted successfully."


def test_delete_account_blocks_admin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REVUE_ADMIN_EMAILS", "admin@example.com")
    monkeypatch.setenv("REVUE_ADMIN_UIDS", "")

    app = FastAPI()
    app.include_router(user_router, prefix="/api")

    def _admin_user() -> AuthenticatedUser:
        return AuthenticatedUser(uid="admin-uid", email="admin@example.com")

    app.dependency_overrides[require_verified_user] = _admin_user

    client = TestClient(app)
    response = client.delete("/api/user/account")

    assert response.status_code == 403
