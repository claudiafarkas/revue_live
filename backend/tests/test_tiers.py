"""Tests for tier limits and feature access maps."""

from __future__ import annotations

import pytest

from api.services.tiers import (
    TRIAL_REPORTS_INCLUDED,
    build_access_map,
    get_posting_limits,
    upgrade_credit_delta,
    validate_posting_count,
)


def test_trial_reports_included() -> None:
    assert TRIAL_REPORTS_INCLUDED == 1


def test_posting_limits_by_tier() -> None:
    assert get_posting_limits("trial").max_count == 3
    assert get_posting_limits("basic").max_count == 3
    assert get_posting_limits("mid").max_count == 5
    assert get_posting_limits("premium").max_count == 10
    assert get_posting_limits("trial").min_count == 3


def test_validate_posting_count_rejects_trial_overflow() -> None:
    with pytest.raises(ValueError, match="at most 3"):
        validate_posting_count("trial", 4)


def test_validate_posting_count_rejects_below_minimum() -> None:
    with pytest.raises(ValueError, match="at least 3"):
        validate_posting_count("premium", 2)


def test_access_map_unlocks_features_by_tier() -> None:
    trial = build_access_map("trial")
    basic = build_access_map("basic")
    mid = build_access_map("mid")
    premium = build_access_map("premium")

    assert trial["pdf_download"] is False
    assert basic["pdf_download"] is False
    assert mid["pdf_download"] is True
    assert premium["pdf_download"] is True
    assert trial["target_role_tab"] == "teaser"
    assert basic["target_role_tab"] == "teaser"
    assert mid["target_role_tab"] == "snapshot"
    assert premium["target_role_tab"] == "full"
    assert trial["rewrite_tab"] == "teaser"
    assert basic["rewrite_tab"] == "teaser"
    assert mid["rewrite_tab"] == "one_tip"
    assert premium["rewrite_tab"] == "full"
    assert trial["interview_tab"] == "none"
    assert basic["interview_tab"] == "none"
    assert mid["interview_tab"] == "teaser"
    assert premium["interview_tab"] == "full"
    assert basic["version_compare"] == "score_delta"
    assert premium["version_compare"] == "full"
    assert premium["storage_days"] is None
    assert basic["storage_days"] == 30


def test_upgrade_credit_delta() -> None:
    assert upgrade_credit_delta("basic", "mid") == 1
    assert upgrade_credit_delta("basic", "premium") == 2
    assert upgrade_credit_delta("mid", "premium") == 1

    with pytest.raises(ValueError):
        upgrade_credit_delta("premium", "mid")
