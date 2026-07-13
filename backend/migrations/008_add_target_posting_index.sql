BEGIN;

ALTER TABLE job_batches
    ADD COLUMN IF NOT EXISTS target_posting_index INTEGER;

COMMIT;
