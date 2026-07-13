"""Tests for dev admin trial overrides."""

from __future__ import annotations

import pytest

from api.services.admin import is_admin_user
from api.services.credits import UserCreditsSnapshot, apply_admin_trial_override, check_workflow_eligibility


def test_is_admin_user_matches_email(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REVUE_ADMIN_EMAILS", "Dev@Example.com")
    monkeypatch.setenv("REVUE_ADMIN_UIDS", "")

    assert is_admin_user("any-uid", "dev@example.com") is True
    assert is_admin_user("any-uid", "other@example.com") is False


def test_is_admin_user_matches_uid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REVUE_ADMIN_EMAILS", "")
    monkeypatch.setenv("REVUE_ADMIN_UIDS", "USER-123")

    assert is_admin_user("user-123", None) is True
    assert is_admin_user("user-456", None) is False


def test_apply_admin_trial_override_restores_full_trial() -> None:
    snapshot = UserCreditsSnapshot(
        user_uid="user-123",
        free_reports_remaining=0,
        credit_balance=4,
        trial_reports_included=3,
    )

    overridden = apply_admin_trial_override(snapshot, enabled=True)

    assert overridden.free_reports_remaining == 3
    assert overridden.credit_balance == 4


def test_admin_can_start_paid_workflow_without_credits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REVUE_ADMIN_EMAILS", "admin@example.com")
    monkeypatch.setenv("REVUE_ADMIN_UIDS", "")

    snapshot = UserCreditsSnapshot(
        user_uid="admin-uid",
        free_reports_remaining=3,
        credit_balance=0,
        trial_reports_included=3,
    )

    monkeypatch.setattr(
        "api.services.credits.get_user_credits_snapshot",
        lambda user_uid, email=None: snapshot,
    )

    result = check_workflow_eligibility("admin-uid", "premium", email="admin@example.com")

    assert result == snapshot
