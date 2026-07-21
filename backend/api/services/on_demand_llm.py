"""On-demand LLM content generation after report tier upgrades (Phase 8)."""

from __future__ import annotations

import logging

from api.services.premium_llm import ensure_premium_sections_for_tier, generate_premium_sections_for_job
from api.services.premium_sections import sections_to_generate
from api.services.tiers import ReportTier, normalize_report_tier, tier_rank

logger = logging.getLogger(__name__)


def trigger_on_demand_llm(job_id: str, from_tier: ReportTier, to_tier: ReportTier) -> None:
    """Generate premium sections unlocked by a tier upgrade.

    Generation is synchronous but failures are logged without blocking upgrades.
    """
    section_keys = sections_to_generate(from_tier, to_tier)
    if not section_keys:
        logger.info(
            "No premium sections to generate on upgrade: job_id=%s from_tier=%s to_tier=%s",
            job_id,
            from_tier,
            to_tier,
        )
        return

    logger.info(
        "On-demand LLM requested: job_id=%s from_tier=%s to_tier=%s sections=%s",
        job_id,
        from_tier,
        to_tier,
        section_keys,
    )

    try:
        generate_premium_sections_for_job(job_id, section_keys)
    except Exception:
        logger.exception(
            "On-demand LLM generation failed: job_id=%s from_tier=%s to_tier=%s",
            job_id,
            from_tier,
            to_tier,
        )


def trigger_premium_sections_after_pipeline(job_id: str) -> None:
    """Generate premium sections when a report completes at mid/premium tier."""
    from api.services.premium_sections import load_report_generation_context

    context = load_report_generation_context(job_id)
    if context is None:
        logger.warning("Skipping post-pipeline premium generation; report missing: job_id=%s", job_id)
        return

    report_tier = normalize_report_tier(str(context.get("report_tier") or "trial"))
    if tier_rank(report_tier) < tier_rank("mid"):
        return

    try:
        ensure_premium_sections_for_tier(job_id, report_tier)
    except Exception:
        logger.exception(
            "Post-pipeline premium generation failed: job_id=%s report_tier=%s",
            job_id,
            report_tier,
        )
