"""Monitoring bootstrap for optional Sentry integration."""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)


def setup_sentry(app_env: str) -> None:
    """Initialize Sentry if SENTRY_DSN is configured."""
    dsn = os.getenv("SENTRY_DSN", "").strip()
    if not dsn:
        logger.info("Sentry DSN not configured; skipping Sentry init")
        return

    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration

        traces_sample_rate = float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1"))
        profiles_sample_rate = float(os.getenv("SENTRY_PROFILES_SAMPLE_RATE", "0.0"))

        sentry_sdk.init(
            dsn=dsn,
            environment=app_env,
            release=os.getenv("SENTRY_RELEASE", "").strip() or None,
            traces_sample_rate=traces_sample_rate,
            profiles_sample_rate=profiles_sample_rate,
            send_default_pii=False,
            integrations=[FastApiIntegration()],
        )
        logger.info("Sentry initialized")
    except Exception:
        logger.exception("Failed to initialize Sentry")
