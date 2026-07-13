"""On-demand LLM content generation after report tier upgrades (Phase 8 hook)."""

from __future__ import annotations

import logging

from api.services.tiers import ReportTier

logger = logging.getLogger(__name__)


def trigger_on_demand_llm(job_id: str, from_tier: ReportTier, to_tier: ReportTier) -> None:
    """Queue premium content generation for newly unlocked report features.

    Phase 8 will implement the actual LLM pipeline. For now we log the request so
    upgrades succeed without blocking on async generation.
    """
    logger.info(
        "On-demand LLM requested: job_id=%s from_tier=%s to_tier=%s",
        job_id,
        from_tier,
        to_tier,
    )
