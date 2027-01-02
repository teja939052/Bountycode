-- Persist OA blueprint, answers, and completed scorecard on the owned attempt.
ALTER TABLE assessment_attempts
    ADD COLUMN IF NOT EXISTS attempt_metadata JSONB NOT NULL DEFAULT '{}'::jsonb;
