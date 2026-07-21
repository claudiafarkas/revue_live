"""Tests for report version compare."""

from api.services.report_compare import (
    build_heuristic_compare_narrative,
    resolve_compare_access,
    _compute_diffs,
    _keyword_set,
)


def test_resolve_compare_access_uses_lower_tier() -> None:
    assert resolve_compare_access("premium", "premium") == "full"
    assert resolve_compare_access("premium", "basic") == "score_delta"
    assert resolve_compare_access("trial", "premium") == "none"


def test_compute_keyword_and_gap_diffs() -> None:
    diffs = _compute_diffs(
        {
            "matched_keywords": ["Python", "SQL"],
            "missing_keywords": ["Airflow", "dbt"],
        },
        {
            "matched_keywords": ["Python", "SQL", "Tableau"],
            "missing_keywords": ["dbt"],
        },
    )

    assert "Tableau" in diffs["keywords_gained"]
    assert "Airflow" in diffs["gaps_resolved"]
    assert "dbt" in diffs["missing_b"]
    assert "Airflow" not in diffs["gaps_new"]


def test_heuristic_narrative_mentions_improvement() -> None:
    content = build_heuristic_compare_narrative(
        score_delta={"combined_delta_pct": 8},
        diffs={
            "keywords_gained": ["Tableau"],
            "gaps_resolved": ["Airflow"],
            "gaps_new": [],
        },
    )

    assert "8 points" in content["narrative"]
    assert any("keyword" in point.lower() or "gap" in point.lower() for point in content["summary_points"])


def test_keyword_set_normalizes_case() -> None:
    values = _keyword_set([" Python ", "SQL", "python"])
    assert values == {"python", "sql"}
