"""Tests for account deletion authorization."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.user import router as user_router
from api.services.account_deletion import AccountDeletionError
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


@pytest.fixture
def abandon_signup_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    from slowapi import _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from slowapi.middleware import SlowAPIMiddleware

    from api.services.rate_limit import limiter

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    limiter.enabled = False

    app = FastAPI()
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)
    app.include_router(user_router, prefix="/api")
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


def test_abandon_signup_route_clears_unverified_user(
    abandon_signup_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "api.routes.user.abandon_unverified_signup",
        lambda email: {
            "email": email,
            "cleared": True,
            "detail": "We removed the unfinished signup for this email. You can create a fresh account now.",
        },
    )

    response = abandon_signup_client.post(
        "/api/user/abandon-signup",
        json={"email": "pending@example.com"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["email"] == "pending@example.com"
    assert payload["cleared"] is True


def test_abandon_signup_route_rejects_verified_user(
    abandon_signup_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise_verified(_email: str) -> None:
        raise AccountDeletionError(
            "This email is already verified. Sign in instead of creating a new account.",
            status_code=400,
        )

    monkeypatch.setattr("api.routes.user.abandon_unverified_signup", _raise_verified)

    response = abandon_signup_client.post(
        "/api/user/abandon-signup",
        json={"email": "verified@example.com"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "This email is already verified. Sign in instead of creating a new account."


def test_signup_status_route_reports_pending_user(
    abandon_signup_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "api.routes.user.get_signup_status",
        lambda email: {"email": email, "status": "pending_verification"},
    )

    response = abandon_signup_client.get("/api/user/signup-status", params={"email": "pending@example.com"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["email"] == "pending@example.com"
    assert payload["status"] == "pending_verification"


def test_signup_status_route_reports_missing_user(
    abandon_signup_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "api.routes.user.get_signup_status",
        lambda email: {"email": email, "status": "not_found"},
    )

    response = abandon_signup_client.get("/api/user/signup-status", params={"email": "missing@example.com"})

    assert response.status_code == 200
    assert response.json()["status"] == "not_found"
