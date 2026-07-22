-- Optional least-privilege app role for Render/Supabase direct Postgres connections.
-- Run manually after creating the login role in your provider dashboard:
--   CREATE ROLE revue_app LOGIN PASSWORD '...';
-- Then apply this migration; GRANTs run only when revue_app exists.

DO $$
DECLARE
    db_name TEXT := current_database();
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'revue_app') THEN
        EXECUTE format('GRANT CONNECT ON DATABASE %I TO revue_app', db_name);
        GRANT USAGE ON SCHEMA public TO revue_app;
        GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO revue_app;
        GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO revue_app;
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
            GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO revue_app;
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
            GRANT USAGE, SELECT ON SEQUENCES TO revue_app;
    END IF;
END $$;
