"""Stripe Checkout and webhook routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from api.schemas.payments import (
    CheckoutSessionRequest,
    CheckoutSessionResponse,
    PaymentProductDiagnostic,
    PaymentsDiagnosticsResponse,
    PaymentsStatusResponse,
)
from api.services.auth import AuthenticatedUser, get_current_user
from api.services.settings import get_settings
from api.services.stripe_payments import (
    StripeCheckoutError,
    StripeConfigurationError,
    StripeWebhookError,
    construct_stripe_event,
    create_checkout_session,
    diagnose_stripe_products,
    process_checkout_session_completed,
)
from api.services.stripe_settings import get_stripe_settings, stripe_checkout_enabled
from api.services.tiers import get_purchasable_product

router = APIRouter(prefix="/payments", tags=["payments"])
webhook_router = APIRouter(prefix="/webhooks", tags=["webhooks"])
logger = logging.getLogger(__name__)


@router.get("/status", response_model=PaymentsStatusResponse)
def payments_status_route() -> PaymentsStatusResponse:
    """Return whether Stripe checkout is configured."""
    settings = get_stripe_settings()
    return PaymentsStatusResponse(
        checkout_enabled=stripe_checkout_enabled(),
        configured_products=sorted(settings.price_ids_by_product.keys()),
    )


@router.get("/diagnostics", response_model=PaymentsDiagnosticsResponse)
def payments_diagnostics_route() -> PaymentsDiagnosticsResponse:
    """Validate Stripe price IDs (local/staging only)."""
    if get_settings().is_production:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found.",
        )

    settings = get_stripe_settings()
    secret_key = settings.secret_key
    secret_key_mode = None
    if secret_key.startswith("sk_test_"):
        secret_key_mode = "test"
    elif secret_key.startswith("sk_live_"):
        secret_key_mode = "live"

    diagnostics = diagnose_stripe_products()
    return PaymentsDiagnosticsResponse(
        checkout_enabled=stripe_checkout_enabled(),
        secret_key_mode=secret_key_mode,
        products=[PaymentProductDiagnostic(**item) for item in diagnostics],
    )


@router.post("/checkout-session", response_model=CheckoutSessionResponse)
def create_checkout_session_route(
    payload: CheckoutSessionRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CheckoutSessionResponse:
    """Create a Stripe Checkout session for a credit product."""
    if get_purchasable_product(payload.product_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown product_id '{payload.product_id}'.",
        )

    try:
        checkout_url = create_checkout_session(user_uid=current_user.uid, product_id=payload.product_id)
    except StripeConfigurationError as exc:
        logger.warning("Stripe checkout unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Stripe checkout is not configured yet.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except StripeCheckoutError as exc:
        logger.exception("Stripe checkout session failed: uid=%s product_id=%s", current_user.uid, payload.product_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return CheckoutSessionResponse(url=checkout_url)


@webhook_router.post("/stripe")
async def stripe_webhook_route(request: Request) -> dict[str, str | int]:
    """Handle Stripe webhook events (checkout.session.completed)."""
    payload = await request.body()
    signature = request.headers.get("Stripe-Signature")

    try:
        event = construct_stripe_event(payload, signature)
    except StripeConfigurationError as exc:
        logger.warning("Stripe webhook unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Stripe webhooks are not configured.",
        ) from exc
    except StripeWebhookError as exc:
        logger.warning("Stripe webhook rejected: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    event_type = event.get("type")
    if event_type != "checkout.session.completed":
        logger.info("Ignoring Stripe webhook event type=%s", event_type)
        return {"status": "ignored", "event_type": str(event_type)}

    try:
        result = process_checkout_session_completed(event)
    except StripeWebhookError as exc:
        logger.warning("Stripe checkout webhook processing failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception:
        logger.exception("Unexpected Stripe webhook processing failure")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process Stripe webhook.",
        ) from None

    logger.info(
        "Stripe webhook processed: event_id=%s status=%s uid=%s credits=%s",
        event.get("id"),
        result.get("status"),
        result.get("user_uid"),
        result.get("credits_granted"),
    )
    return {"status": "ok", **{key: value for key, value in result.items() if isinstance(value, (str, int))}}
