BEGIN;

-- Idempotency ledger for Stripe checkout.session.completed webhook processing.
CREATE TABLE IF NOT EXISTS stripe_checkout_events (
    stripe_event_id TEXT PRIMARY KEY,
    stripe_session_id TEXT NOT NULL UNIQUE,
    user_uid TEXT NOT NULL,
    product_id TEXT NOT NULL,
    credits_granted INTEGER NOT NULL CHECK (credits_granted > 0),
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_stripe_checkout_events_user_uid
    ON stripe_checkout_events (user_uid, processed_at DESC);

COMMIT;
