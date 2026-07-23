"""Schemas for Stripe checkout and payment status."""

from pydantic import BaseModel, Field


class CheckoutSessionRequest(BaseModel):
    """Request body for creating a Stripe Checkout session."""

    product_id: str = Field(..., min_length=1, max_length=64)


class CheckoutSessionResponse(BaseModel):
    """Hosted Stripe Checkout redirect URL."""

    url: str


class PaymentsStatusResponse(BaseModel):
    """Whether Stripe checkout is configured on the backend."""

    checkout_enabled: bool
    configured_products: list[str]


class PaymentProductDiagnostic(BaseModel):
    """Stripe validation result for one configured product."""

    product_id: str
    price_id_suffix: str
    ok: bool
    error: str | None = None


class PaymentsDiagnosticsResponse(BaseModel):
    """Stripe configuration diagnostics for local debugging."""

    checkout_enabled: bool
    secret_key_mode: str | None = None
    products: list[PaymentProductDiagnostic]
