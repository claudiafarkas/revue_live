"""Stripe Checkout session creation and webhook handling."""

from __future__ import annotations

import logging
from typing import Any

import stripe

from api.services.credits import grant_purchased_credits
from api.services.stripe_settings import (
    StripeSettings,
    get_stripe_settings,
    validate_stripe_key_mode_for_app_env,
    validate_stripe_price_id,
)
from api.services.settings import get_settings
from api.services.tiers import PurchasableProduct, get_purchasable_product

logger = logging.getLogger(__name__)


class StripeConfigurationError(Exception):
    """Raised when Stripe is not configured for checkout."""


class StripeCheckoutError(Exception):
    """Raised when Stripe checkout session creation fails."""

    def __init__(self, message: str, *, stripe_code: str | None = None) -> None:
        super().__init__(message)
        self.stripe_code = stripe_code


def _format_stripe_error(exc: stripe.StripeError) -> tuple[str, str | None]:
    """Return a safe user-facing message and optional Stripe error code."""
    error_obj = getattr(exc, "error", None)
    stripe_code = getattr(error_obj, "code", None) if error_obj is not None else None
    stripe_message = getattr(error_obj, "message", None) if error_obj is not None else None
    user_message = getattr(exc, "user_message", None)

    if isinstance(stripe_message, str) and stripe_message.strip():
        return stripe_message.strip(), stripe_code if isinstance(stripe_code, str) else None
    if isinstance(user_message, str) and user_message.strip():
        return user_message.strip(), stripe_code if isinstance(stripe_code, str) else None
    return str(exc).strip(), stripe_code if isinstance(stripe_code, str) else None


class StripeWebhookError(Exception):
    """Raised when a Stripe webhook payload cannot be processed."""


def _configure_stripe(settings: StripeSettings) -> None:
    stripe.api_key = settings.secret_key
    stripe.api_version = settings.api_version


def _checkout_session_params(settings: StripeSettings, *, user_uid: str, product: PurchasableProduct, price_id: str) -> dict[str, Any]:
    """Build Stripe Checkout Session params for one-time credit purchase."""
    params: dict[str, Any] = {
        "mode": "payment",
        "line_items": [{"price": price_id, "quantity": 1}],
        "success_url": settings.success_url,
        "cancel_url": settings.cancel_url,
        "client_reference_id": user_uid,
        "metadata": {
            "user_uid": user_uid,
            "product_id": product.product_id,
            "credits_to_grant": str(product.credits),
        },
    }
    if settings.managed_payments:
        params["managed_payments"] = {"enabled": True}
    return params


def create_checkout_session(*, user_uid: str, product_id: str) -> str:
    """Create a Stripe Checkout session and return the hosted payment URL."""
    settings = get_stripe_settings()
    if not settings.secret_key:
        raise StripeConfigurationError("Stripe secret key is not configured.")

    key_mode_error = validate_stripe_key_mode_for_app_env(
        settings.secret_key,
        app_env=get_settings().app_env,
    )
    if key_mode_error:
        raise StripeConfigurationError(key_mode_error)

    product = get_purchasable_product(product_id)
    if product is None:
        raise ValueError(f"Unknown product_id '{product_id}'.")

    price_id = settings.price_ids_by_product.get(product_id)
    if not price_id:
        raise StripeConfigurationError(f"Stripe price is not configured for product '{product_id}'.")

    price_config_error = validate_stripe_price_id(product_id, price_id)
    if price_config_error:
        raise StripeConfigurationError(price_config_error)

    secret_key = settings.secret_key
    if not (secret_key.startswith("sk_test_") or secret_key.startswith("sk_live_")):
        raise StripeConfigurationError(
            "STRIPE_SECRET_KEY must start with sk_test_ or sk_live_. Check for extra quotes or spaces in .env."
        )

    if not settings.success_url or not settings.cancel_url:
        raise StripeConfigurationError("Stripe success and cancel URLs must be configured.")

    _configure_stripe(settings)

    try:
        session = stripe.checkout.Session.create(
            **_checkout_session_params(
                settings,
                user_uid=user_uid,
                product=product,
                price_id=price_id,
            )
        )
    except stripe.StripeError as exc:
        stripe_message, stripe_code = _format_stripe_error(exc)
        logger.exception(
            "Stripe checkout session creation failed: uid=%s product_id=%s stripe_code=%s stripe_message=%s",
            user_uid,
            product_id,
            stripe_code,
            stripe_message,
        )
        detail = stripe_message or "Unable to create Stripe checkout session."
        if stripe_code:
            detail = f"{detail} ({stripe_code})"
        raise StripeCheckoutError(detail, stripe_code=stripe_code) from exc
    except Exception as exc:
        logger.exception(
            "Unexpected checkout session failure: uid=%s product_id=%s",
            user_uid,
            product_id,
        )
        raise StripeCheckoutError(f"Checkout setup failed: {exc}") from exc

    checkout_url = session.url
    if not isinstance(checkout_url, str) or not checkout_url:
        raise StripeCheckoutError("Stripe checkout session did not return a redirect URL.")

    logger.info(
        "Created Stripe checkout session: uid=%s product_id=%s session_id=%s",
        user_uid,
        product_id,
        session.id,
    )
    return checkout_url


def diagnose_stripe_products() -> list[dict[str, str | bool | None]]:
    """Validate configured Stripe price IDs against the Stripe API."""
    settings = get_stripe_settings()
    results: list[dict[str, str | bool | None]] = []

    if not settings.secret_key:
        return results

    _configure_stripe(settings)

    for product_id, price_id in sorted(settings.price_ids_by_product.items()):
        suffix = price_id[-8:] if len(price_id) >= 8 else price_id
        config_error = validate_stripe_price_id(product_id, price_id)
        if config_error:
            results.append(
                {
                    "product_id": product_id,
                    "price_id_suffix": suffix,
                    "ok": False,
                    "error": config_error,
                }
            )
            continue

        try:
            stripe.Price.retrieve(price_id)
            results.append(
                {
                    "product_id": product_id,
                    "price_id_suffix": suffix,
                    "ok": True,
                    "error": None,
                }
            )
        except stripe.StripeError as exc:
            message, _code = _format_stripe_error(exc)
            results.append(
                {
                    "product_id": product_id,
                    "price_id_suffix": suffix,
                    "ok": False,
                    "error": message,
                }
            )

    return results


def _product_description(product: PurchasableProduct) -> str:
    if product.kind == "bundle":
        return f"{product.name} ({product.credits} credits) via Stripe"
    return f"{product.name} ({product.credits} credit{'s' if product.credits != 1 else ''}) via Stripe"


def process_checkout_session_completed(event: dict[str, Any]) -> dict[str, Any]:
    """Grant credits for a checkout.session.completed Stripe event."""
    event_id = event.get("id")
    if not isinstance(event_id, str) or not event_id:
        raise StripeWebhookError("Stripe event is missing an id.")

    data_object = event.get("data", {}).get("object", {})
    if not isinstance(data_object, dict):
        raise StripeWebhookError("Stripe event payload is malformed.")

    session_id = data_object.get("id")
    metadata = data_object.get("metadata", {})
    payment_status = data_object.get("payment_status")

    if not isinstance(session_id, str) or not session_id:
        raise StripeWebhookError("Checkout session is missing an id.")

    if payment_status != "paid":
        logger.info(
            "Ignoring unpaid checkout session: session_id=%s payment_status=%s",
            session_id,
            payment_status,
        )
        return {"status": "ignored", "reason": "payment_not_completed"}

    if not isinstance(metadata, dict):
        raise StripeWebhookError("Checkout session metadata is missing.")

    user_uid = metadata.get("user_uid")
    product_id = metadata.get("product_id")
    credits_raw = metadata.get("credits_to_grant")

    if not isinstance(user_uid, str) or not user_uid:
        client_reference_id = data_object.get("client_reference_id")
        if isinstance(client_reference_id, str) and client_reference_id:
            user_uid = client_reference_id
        else:
            raise StripeWebhookError("Checkout session is missing user_uid metadata.")

    if not isinstance(product_id, str) or not product_id:
        raise StripeWebhookError("Checkout session is missing product_id metadata.")

    product = get_purchasable_product(product_id)
    if product is None:
        raise StripeWebhookError(f"Unknown product_id '{product_id}' in checkout metadata.")

    if not isinstance(credits_raw, str) or not credits_raw.isdigit():
        credits_to_grant = product.credits
    else:
        credits_to_grant = int(credits_raw)
        if credits_to_grant != product.credits:
            logger.warning(
                "Checkout metadata credits mismatch: product_id=%s metadata=%s catalog=%s",
                product_id,
                credits_to_grant,
                product.credits,
            )
            credits_to_grant = product.credits

    result = grant_purchased_credits(
        user_uid,
        credits=credits_to_grant,
        product_id=product_id,
        description=_product_description(product),
        stripe_session_id=session_id,
        stripe_event_id=event_id,
    )

    return {
        "status": "processed" if not result.already_processed else "duplicate",
        "user_uid": result.user_uid,
        "credits_granted": result.credits_granted,
        "credit_balance": result.credit_balance,
    }


def construct_stripe_event(payload: bytes, signature: str | None) -> dict[str, Any]:
    """Verify webhook signature and return the Stripe event payload."""
    settings = get_stripe_settings()
    if not settings.webhook_secret:
        raise StripeConfigurationError("Stripe webhook secret is not configured.")

    if not signature:
        raise StripeWebhookError("Missing Stripe-Signature header.")

    try:
        event = stripe.Webhook.construct_event(payload, signature, settings.webhook_secret)
    except ValueError as exc:
        raise StripeWebhookError("Invalid Stripe webhook payload.") from exc
    except stripe.SignatureVerificationError as exc:
        raise StripeWebhookError("Invalid Stripe webhook signature.") from exc

    if not isinstance(event, dict):
        raise StripeWebhookError("Unexpected Stripe event payload.")

    return event
