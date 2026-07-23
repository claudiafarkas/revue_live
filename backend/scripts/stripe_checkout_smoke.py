#!/usr/bin/env python3
"""Smoke-test Stripe checkout configuration from the project root .env."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from api.services.stripe_payments import create_checkout_session, diagnose_stripe_products
from api.services.stripe_settings import get_stripe_settings, stripe_checkout_enabled


def main() -> int:
    settings = get_stripe_settings()
    print(f"checkout_enabled={stripe_checkout_enabled()}")
    print(f"configured_products={sorted(settings.price_ids_by_product.keys())}")

    secret = settings.secret_key
    if secret.startswith("sk_test_"):
        print("secret_key_mode=test")
    elif secret.startswith("sk_live_"):
        print("secret_key_mode=live")
    else:
        print("secret_key_mode=invalid")

    print("\nPrice validation:")
    for item in diagnose_stripe_products():
        status = "OK" if item["ok"] else "FAIL"
        error = f" — {item['error']}" if item.get("error") else ""
        print(f"  [{status}] {item['product_id']} (...{item['price_id_suffix']}){error}")

    first_product = next(iter(sorted(settings.price_ids_by_product.keys())), None)
    if not first_product:
        print("\nNo products configured.")
        return 1

    print(f"\nCreating test checkout session for product_id={first_product!r} ...")
    try:
        url = create_checkout_session(user_uid="stripe-smoke-test-user", product_id=first_product)
    except Exception as exc:
        print(f"Checkout session FAILED: {exc}")
        return 1

    print("Checkout session OK")
    print(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
