BEGIN;

-- Per-user trial credits and paid credit balance (works for Supabase and local auth UIDs).
CREATE TABLE IF NOT EXISTS user_credits (
    user_uid TEXT PRIMARY KEY,
    free_reports_remaining INTEGER NOT NULL DEFAULT 3 CHECK (free_reports_remaining >= 0),
    credit_balance INTEGER NOT NULL DEFAULT 0 CHECK (credit_balance >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_credits_updated_at
    ON user_credits (updated_at DESC);

-- Workflow tier selected for a job batch (set at postings submission).
ALTER TABLE job_batches
    ADD COLUMN IF NOT EXISTS workflow_tier TEXT;

UPDATE job_batches
SET workflow_tier = COALESCE(workflow_tier, 'trial')
WHERE workflow_tier IS NULL;

ALTER TABLE job_batches
    ALTER COLUMN workflow_tier SET DEFAULT 'trial';

ALTER TABLE job_batches
    ALTER COLUMN workflow_tier SET NOT NULL;

ALTER TABLE job_batches
    ADD COLUMN IF NOT EXISTS credits_consumed BOOLEAN NOT NULL DEFAULT FALSE;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'job_batches_workflow_tier_check'
    ) THEN
        ALTER TABLE job_batches
            ADD CONSTRAINT job_batches_workflow_tier_check
            CHECK (workflow_tier IN ('trial', 'basic', 'mid', 'premium'));
    END IF;
END $$;

-- Report tier and sharing / expiry metadata.
ALTER TABLE reports
    ADD COLUMN IF NOT EXISTS report_tier TEXT;

UPDATE reports
SET report_tier = COALESCE(report_tier, 'trial')
WHERE report_tier IS NULL;

ALTER TABLE reports
    ALTER COLUMN report_tier SET DEFAULT 'trial';

ALTER TABLE reports
    ALTER COLUMN report_tier SET NOT NULL;

ALTER TABLE reports
    ADD COLUMN IF NOT EXISTS share_token UUID;

ALTER TABLE reports
    ADD COLUMN IF NOT EXISTS expires_at TIMESTAMPTZ;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'reports_report_tier_check'
    ) THEN
        ALTER TABLE reports
            ADD CONSTRAINT reports_report_tier_check
            CHECK (report_tier IN ('trial', 'basic', 'mid', 'premium'));
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS idx_reports_share_token
    ON reports (share_token)
    WHERE share_token IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_reports_expires_at
    ON reports (expires_at)
    WHERE expires_at IS NOT NULL;

-- Ledger for purchases, spends, bonuses, and trial grants.
CREATE TABLE IF NOT EXISTS credit_transactions (
    id BIGSERIAL PRIMARY KEY,
    user_uid TEXT NOT NULL,
    amount INTEGER NOT NULL,
    transaction_type TEXT NOT NULL,
    bundle_id TEXT,
    report_job_id TEXT REFERENCES job_batches(job_id) ON DELETE SET NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_credit_transactions_user_uid
    ON credit_transactions (user_uid, created_at DESC);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'credit_transactions_type_check'
    ) THEN
        ALTER TABLE credit_transactions
            ADD CONSTRAINT credit_transactions_type_check
            CHECK (transaction_type IN ('purchase', 'spend', 'bonus', 'trial_grant', 'upgrade', 'admin_grant'));
    END IF;
END $$;

COMMIT;
