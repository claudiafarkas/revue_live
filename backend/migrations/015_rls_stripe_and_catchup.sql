BEGIN;

-- Defense-in-depth: block Supabase PostgREST roles (anon/authenticated) on all app tables.
-- Safe for Render direct Postgres: backend connects as table owner / service role and bypasses RLS.
-- Idempotent: re-applies RLS + deny policies even if 011 was skipped on a hosted Postgres instance.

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
        'admin_audit_log',
        'stripe_checkout_events',
        'schema_migrations'
    ]
    LOOP
        IF to_regclass(format('public.%I', table_name)) IS NULL THEN
            CONTINUE;
        END IF;

        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', table_name);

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
