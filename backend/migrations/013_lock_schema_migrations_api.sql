BEGIN;

-- Internal migration tracking table: block Supabase Data API roles (defense-in-depth).
ALTER TABLE schema_migrations ENABLE ROW LEVEL SECURITY;

DO $$
DECLARE
    role_name TEXT;
BEGIN
    FOREACH role_name IN ARRAY ARRAY['anon', 'authenticated']
    LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = role_name) THEN
            EXECUTE format('DROP POLICY IF EXISTS deny_supabase_%I ON schema_migrations', role_name);
            EXECUTE format(
                'CREATE POLICY deny_supabase_%I ON schema_migrations FOR ALL TO %I USING (false)',
                role_name,
                role_name
            );
            EXECUTE format('REVOKE ALL ON TABLE schema_migrations FROM %I', role_name);
        END IF;
    END LOOP;
END $$;

COMMIT;
