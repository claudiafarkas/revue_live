"""Tests for report upgrade credit calculations."""

from __future__ import annotations

import pytest

from api.services.tiers import upgrade_credit_delta


def test_upgrade_credit_delta_paths() -> None:
    assert upgrade_credit_delta("trial", "basic") == 1
    assert upgrade_credit_delta("trial", "mid") == 2
    assert upgrade_credit_delta("trial", "premium") == 3
    assert upgrade_credit_delta("basic", "mid") == 1
    assert upgrade_credit_delta("basic", "premium") == 2
    assert upgrade_credit_delta("mid", "premium") == 1

    with pytest.raises(ValueError):
        upgrade_credit_delta("premium", "mid")
