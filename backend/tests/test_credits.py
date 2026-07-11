"""Tests for report expiry calculation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from api.services.credits import compute_expires_at


def test_compute_expires_at_for_basic_and_mid() -> None:
    generated_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    basic_expiry = compute_expires_at("basic", generated_at=generated_at)
    mid_expiry = compute_expires_at("mid", generated_at=generated_at)

    assert basic_expiry == generated_at + timedelta(days=30)
    assert mid_expiry == generated_at + timedelta(days=30)


def test_compute_expires_at_for_trial_and_premium() -> None:
    assert compute_expires_at("trial") is None
    assert compute_expires_at("premium") is None
