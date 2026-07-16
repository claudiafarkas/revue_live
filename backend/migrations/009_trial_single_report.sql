BEGIN;

ALTER TABLE user_credits
    ALTER COLUMN free_reports_remaining SET DEFAULT 1;

COMMIT;
