"""Stripe configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Ensure project-root .env is loaded before reading Stripe vars (backend may start from backend/).
load_dotenv(Path(__file__).resolve().parents[3] / ".env")


PRODUCT_STRIPE_PRICE_ENV_KEYS: dict[str, str] = {
    "basic": "STRIPE_PRICE_BASIC",
    "mid": "STRIPE_PRICE_MID",
    "premium": "STRIPE_PRICE_PREMIUM",
    "job_search": "STRIPE_PRICE_BUNDLE_JOB_SEARCH",
    "full_search": "STRIPE_PRICE_BUNDLE_FULL_SEARCH",
}

# Managed Payments requires Stripe API 2025-03-31.basil or later.
DEFAULT_STRIPE_API_VERSION = "2025-03-31.basil"


@dataclass(frozen=True)
class StripeSettings:
    """Runtime Stripe settings for checkout and webhooks."""

    secret_key: str
    webhook_secret: str
    success_url: str
    cancel_url: str
    price_ids_by_product: dict[str, str]
    api_version: str
    managed_payments: bool

    @property
    def configured(self) -> bool:
        return bool(self.secret_key and self.price_ids_by_product)


def get_stripe_settings() -> StripeSettings:
    """Load Stripe settings from environment variables."""
    price_ids_by_product: dict[str, str] = {}
    for product_id, env_key in PRODUCT_STRIPE_PRICE_ENV_KEYS.items():
        value = os.getenv(env_key, "").strip()
        if value:
            price_ids_by_product[product_id] = value

    return StripeSettings(
        secret_key=os.getenv("STRIPE_SECRET_KEY", "").strip(),
        webhook_secret=os.getenv("STRIPE_WEBHOOK_SECRET", "").strip(),
        success_url=os.getenv(
            "STRIPE_SUCCESS_URL",
            "http://localhost:3101/account?tab=plans&purchase=success",
        ).strip(),
        cancel_url=os.getenv(
            "STRIPE_CANCEL_URL",
            "http://localhost:3101/account?tab=plans&purchase=cancelled",
        ).strip(),
        price_ids_by_product=price_ids_by_product,
        api_version=os.getenv("STRIPE_API_VERSION", DEFAULT_STRIPE_API_VERSION).strip()
        or DEFAULT_STRIPE_API_VERSION,
        managed_payments=os.getenv("STRIPE_MANAGED_PAYMENTS", "true").strip().lower()
        in {"1", "true", "yes"},
    )


def stripe_checkout_enabled() -> bool:
    """Return True when checkout can be created for at least one product."""
    settings = get_stripe_settings()
    return bool(settings.secret_key and settings.success_url and settings.cancel_url and settings.price_ids_by_product)


def validate_stripe_price_id(product_id: str, price_id: str) -> str | None:
    """Return a human-readable config error when a price id looks invalid."""
    if price_id.startswith("prod_"):
        env_key = PRODUCT_STRIPE_PRICE_ENV_KEYS.get(product_id, "STRIPE_PRICE_*")
        return (
            f"{env_key} looks like a Product ID (prod_...). "
            "Open the product in Stripe and copy the Price ID (price_...) instead."
        )
    if not price_id.startswith("price_"):
        env_key = PRODUCT_STRIPE_PRICE_ENV_KEYS.get(product_id, "STRIPE_PRICE_*")
        return f"{env_key} must start with price_. Check the value in your .env file."
    return None


def validate_stripe_key_mode_for_app_env(secret_key: str, *, app_env: str) -> str | None:
    """Return a config error when test/live Stripe keys do not match APP_ENV."""
    if app_env == "production" and secret_key.startswith("sk_test_"):
        return "APP_ENV=production cannot use Stripe test keys (sk_test_...). Switch Render to sk_live_... keys."
    if app_env == "local" and secret_key.startswith("sk_live_"):
        return "Local dev should use sk_test_... Stripe keys, not sk_live_... ."
    return None

