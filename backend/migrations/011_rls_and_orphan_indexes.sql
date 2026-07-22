BEGIN;

-- Speed up orphan workflow cleanup by age.
CREATE INDEX IF NOT EXISTS idx_job_batches_created_at
    ON job_batches (created_at);

-- Defense-in-depth: block Supabase PostgREST roles if tables are ever exposed via anon/authenticated JWT.
ALTER TABLE job_batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_postings ENABLE ROW LEVEL SECURITY;
ALTER TABLE resumes ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_credits ENABLE ROW LEVEL SECURITY;
ALTER TABLE credit_transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE admin_audit_log ENABLE ROW LEVEL SECURITY;

DO $$
DECLARE
    table_name TEXT;
    role_name TEXT;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'job_batches',
        'job_postings',
        'resumes',
        'reports',
        'user_credits',
        'credit_transactions',
        'user_profiles',
        'admin_audit_log'
    ]
    LOOP
        FOREACH role_name IN ARRAY ARRAY['anon', 'authenticated']
        LOOP
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = role_name) THEN
                EXECUTE format('DROP POLICY IF EXISTS deny_supabase_%I ON %I', role_name, table_name);
                EXECUTE format(
                    'CREATE POLICY deny_supabase_%I ON %I FOR ALL TO %I USING (false)',
                    role_name,
                    table_name,
                    role_name
                );
            END IF;
        END LOOP;
    END LOOP;
END $$;

COMMIT;
