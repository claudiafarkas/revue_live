BEGIN;

-- Lightweight profile cache for admin user search (email from JWT on authenticated requests).
CREATE TABLE IF NOT EXISTS user_profiles (
    user_uid TEXT PRIMARY KEY,
    email TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_profiles_email_lower
    ON user_profiles (LOWER(email))
    WHERE email IS NOT NULL;

-- Immutable audit trail for admin actions.
CREATE TABLE IF NOT EXISTS admin_audit_log (
    id BIGSERIAL PRIMARY KEY,
    admin_uid TEXT NOT NULL,
    admin_email TEXT,
    action TEXT NOT NULL,
    target_user_uid TEXT,
    details JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_admin_audit_log_created_at
    ON admin_audit_log (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_admin_audit_log_target_user
    ON admin_audit_log (target_user_uid, created_at DESC)
    WHERE target_user_uid IS NOT NULL;

COMMIT;
