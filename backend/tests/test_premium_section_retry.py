"""Tests for premium section retry guards."""

from __future__ import annotations

from unittest.mock import patch

from api.services.premium_llm import generate_premium_sections_for_job


def test_generate_premium_sections_skips_failed_cache(monkeypatch) -> None:
    failed_record = {
        "status": "failed",
        "generated_at": "2026-01-01T00:00:00+00:00",
        "source": "error",
        "error": "Gemini unavailable",
    }
    context = {
        "job_id": "revue-test123456",
        "report_json": {
            "premium_sections": {
                "rewrite_tip": failed_record,
            }
        },
    }

    monkeypatch.setattr(
        "api.services.premium_sections.load_report_generation_context",
        lambda *_args, **_kwargs: context,
    )

    with patch("api.services.premium_llm.generate_premium_section") as generate_mock:
        with patch("api.services.premium_sections.persist_premium_section") as persist_mock:
            results = generate_premium_sections_for_job(
                "revue-test123456",
                ["rewrite_tip"],
                user_uid="user-1",
            )

    assert results["rewrite_tip"] == failed_record
    generate_mock.assert_not_called()
    persist_mock.assert_not_called()
