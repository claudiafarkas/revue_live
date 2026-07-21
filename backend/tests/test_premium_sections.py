"""Tests for premium section tier mapping and content filtering."""

from __future__ import annotations

import pytest

from api.services.premium_sections import (
    filter_report_json_for_tier,
    normalize_section_route,
    ordered_sections_for_tier,
    sections_for_tier,
    sections_to_generate,
)
from api.services.premium_llm import (
    _build_interview_prep_heuristic,
    _build_rewrite_tip_heuristic,
    _build_target_role_snapshot_heuristic,
)


def test_sections_for_tier_unlock_matrix() -> None:
    assert sections_for_tier("trial") == set()
    assert sections_for_tier("basic") == set()
    assert sections_for_tier("mid") == {"target_role_snapshot", "rewrite_tip"}
    assert sections_for_tier("premium") == {
        "target_role_snapshot",
        "rewrite_tip",
        "target_role_deep_dive",
        "rewrite_workspace",
        "interview_prep",
    }


def test_sections_to_generate_on_upgrade_paths() -> None:
    assert sections_to_generate("trial", "mid") == ["target_role_snapshot", "rewrite_tip"]
    assert sections_to_generate("basic", "mid") == ["target_role_snapshot", "rewrite_tip"]
    assert sections_to_generate("mid", "premium") == [
        "target_role_deep_dive",
        "rewrite_workspace",
        "interview_prep",
    ]
    assert sections_to_generate("trial", "premium") == ordered_sections_for_tier("premium")


def test_normalize_section_route_aliases() -> None:
    assert normalize_section_route("target-role-snapshot") == "target_role_snapshot"
    assert normalize_section_route("interview_prep") == "interview_prep"

    with pytest.raises(Exception):
        normalize_section_route("unknown-section")


def test_filter_report_json_for_tier_redacts_locked_sections() -> None:
    report_json = {
        "summary": {"fit_label": "moderate"},
        "premium_sections": {
            "target_role_snapshot": {
                "status": "ready",
                "generated_at": "2026-01-01T00:00:00+00:00",
                "content": {"snapshot_summary": "secret mid content"},
            },
            "interview_prep": {
                "status": "ready",
                "generated_at": "2026-01-01T00:00:00+00:00",
                "content": {"paths": {"primary_questions": ["Q1"]}},
            },
        },
    }

    mid_filtered = filter_report_json_for_tier(report_json, "mid")
    mid_sections = mid_filtered["premium_sections"]
    assert mid_sections["target_role_snapshot"]["content"]["snapshot_summary"] == "secret mid content"
    assert mid_sections["interview_prep"]["status"] == "locked"
    assert "content" not in mid_sections["interview_prep"]

    premium_filtered = filter_report_json_for_tier(report_json, "premium")
    assert premium_filtered["premium_sections"]["interview_prep"]["content"]["paths"]["primary_questions"] == ["Q1"]


def test_filter_report_json_for_tier_redacts_role_positioning_and_rewrites() -> None:
    report_json = {
        "narrative": {
            "role_positioning": {
                "current_resume_read": "Reads as analyst today.",
                "better_fit_roles": ["Analytics Engineer", "BI Analyst"],
                "pivot_summary": "Premium pivot summary.",
                "pivot_tips": ["Tip one", "Tip two"],
            }
        },
        "recommendations": [
            "Add SQL evidence to your summary.",
            'Rewrite "Built dashboards" -> "Built SQL dashboards" | Why: Adds keyword coverage.',
        ],
    }

    trial_filtered = filter_report_json_for_tier(report_json, "trial")
    trial_rp = trial_filtered["narrative"]["role_positioning"]
    assert trial_rp == {"current_resume_read": "Reads as analyst today."}
    assert trial_filtered["recommendations"] == ["Add SQL evidence to your summary."]

    mid_filtered = filter_report_json_for_tier(report_json, "mid")
    mid_rp = mid_filtered["narrative"]["role_positioning"]
    assert mid_rp["better_fit_roles"] == ["Analytics Engineer", "BI Analyst"]
    assert "pivot_summary" not in mid_rp
    assert "pivot_tips" not in mid_rp

    premium_filtered = filter_report_json_for_tier(report_json, "premium")
    premium_rp = premium_filtered["narrative"]["role_positioning"]
    assert premium_rp["pivot_summary"] == "Premium pivot summary."
    assert len(premium_filtered["recommendations"]) == 2


def test_heuristic_generators_use_posting_similarities() -> None:
    context = {
        "job_id": "revue-test",
        "resume_text": "Built SQL dashboards for stakeholders.",
        "postings": ["Need SQL and Python", "Need Airflow pipelines"],
        "report_json": {
            "summary": {"match_score": 0.55, "fit_label": "moderate"},
            "highlights": {
                "posting_similarities": [0.41, 0.63],
                "section_three_strengths": ["sql", "python"],
                "missing_keywords": ["airflow", "dbt"],
                "matched_keywords": ["sql", "python"],
            },
            "recommendations": [],
        },
    }

    snapshot = _build_target_role_snapshot_heuristic(context)
    assert snapshot["target_posting_index"] == 1
    assert snapshot["posting_similarities"] == [0.41, 0.63]
    assert snapshot["top_gaps"] == ["airflow", "dbt"]

    rewrite = _build_rewrite_tip_heuristic(context)
    assert rewrite["before"]
    assert rewrite["after"]
    assert rewrite["why"]

    interview = _build_interview_prep_heuristic(context)
    assert interview["chosen_jd"]["index"] == 1
    assert interview["paths"]["primary_questions"]
