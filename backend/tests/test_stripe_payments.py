"""Tests for Stripe checkout and webhook credit grants."""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.services.auth import AuthenticatedUser, get_current_user


@pytest.fixture
def stripe_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_example")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_example")
    monkeypatch.setenv("STRIPE_PRICE_BASIC", "price_basic_test")
    monkeypatch.setenv("STRIPE_PRICE_MID", "price_mid_test")
    monkeypatch.setenv("STRIPE_PRICE_PREMIUM", "price_premium_test")
    monkeypatch.setenv("STRIPE_PRICE_BUNDLE_JOB_SEARCH", "price_job_search_test")
    monkeypatch.setenv("STRIPE_PRICE_BUNDLE_FULL_SEARCH", "price_full_search_test")
    return TestClient(create_app())


def test_payments_status_reports_configured_products(stripe_client: TestClient) -> None:
    response = stripe_client.get("/api/payments/status")
    assert response.status_code == 200
    body = response.json()
    assert body["checkout_enabled"] is True
    assert "basic" in body["configured_products"]
    assert "job_search" in body["configured_products"]


def test_checkout_session_requires_auth(stripe_client: TestClient) -> None:
    response = stripe_client.post("/api/payments/checkout-session", json={"product_id": "basic"})
    assert response.status_code == 401


def test_checkout_session_rejects_unknown_product(stripe_client: TestClient) -> None:
    def override_user() -> AuthenticatedUser:
        return AuthenticatedUser(uid="user-123", email="buyer@example.com")

    stripe_client.app.dependency_overrides[get_current_user] = override_user

    response = stripe_client.post("/api/payments/checkout-session", json={"product_id": "unknown"})
    assert response.status_code == 400
    assert "Unknown product_id" in response.json()["detail"]

    stripe_client.app.dependency_overrides.clear()


def test_checkout_session_returns_stripe_url(
    stripe_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeSession:
        id = "cs_test_123"
        url = "https://checkout.stripe.test/session/cs_test_123"

    def fake_create(**kwargs: Any) -> FakeSession:
        assert kwargs["mode"] == "payment"
        assert kwargs["metadata"]["user_uid"] == "user-123"
        assert kwargs["metadata"]["product_id"] == "basic"
        return FakeSession()

    monkeypatch.setattr("api.services.stripe_payments.stripe.checkout.Session.create", fake_create)

    def override_user() -> AuthenticatedUser:
        return AuthenticatedUser(uid="user-123", email="buyer@example.com")

    stripe_client.app.dependency_overrides[get_current_user] = override_user

    response = stripe_client.post("/api/payments/checkout-session", json={"product_id": "basic"})
    assert response.status_code == 200
    assert response.json()["url"] == "https://checkout.stripe.test/session/cs_test_123"

    stripe_client.app.dependency_overrides.clear()


def test_stripe_webhook_processes_checkout_completed(
    stripe_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    event = {
        "id": "evt_test_123",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_test_123",
                "payment_status": "paid",
                "metadata": {
                    "user_uid": "user-123",
                    "product_id": "basic",
                    "credits_to_grant": "1",
                },
            }
        },
    }

    monkeypatch.setattr(
        "api.routes.payments.construct_stripe_event",
        lambda payload, signature: event,
    )
    monkeypatch.setattr(
        "api.routes.payments.process_checkout_session_completed",
        lambda evt: {
            "status": "processed",
            "user_uid": "user-123",
            "credits_granted": 1,
            "credit_balance": 1,
        },
    )

    response = stripe_client.post(
        "/api/webhooks/stripe",
        data=json.dumps(event),
        headers={"Stripe-Signature": "test-signature"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["credits_granted"] == 1


def test_process_checkout_session_completed_uses_catalog_credits(monkeypatch: pytest.MonkeyPatch) -> None:
    from api.services.stripe_payments import process_checkout_session_completed

    calls: list[int] = []

    def fake_grant(user_uid: str, **kwargs: Any) -> Any:
        from api.services.credits import CreditPurchaseResult

        calls.append(kwargs["credits"])
        return CreditPurchaseResult(
            user_uid=user_uid,
            credits_granted=kwargs["credits"],
            credit_balance=kwargs["credits"],
            already_processed=False,
        )

    monkeypatch.setattr("api.services.stripe_payments.grant_purchased_credits", fake_grant)

    event = {
        "id": "evt_test_basic",
        "data": {
            "object": {
                "id": "cs_test_basic",
                "payment_status": "paid",
                "metadata": {
                    "user_uid": "user-abc",
                    "product_id": "mid",
                    "credits_to_grant": "2",
                },
            }
        },
    }

    result = process_checkout_session_completed(event)
    assert result["status"] == "processed"
    assert calls == [2]
