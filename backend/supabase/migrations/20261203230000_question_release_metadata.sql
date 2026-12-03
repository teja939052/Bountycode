-- No existing row is promoted by this migration.
BEGIN;
ALTER TABLE question_metadata
    ADD COLUMN IF NOT EXISTS serving_status varchar(32) NOT NULL DEFAULT 'UNPUBLISHED',
    ADD COLUMN IF NOT EXISTS content_bank varchar(255),
    ADD COLUMN IF NOT EXISTS content_version varchar(100),
    ADD COLUMN IF NOT EXISTS content_hash varchar(64),
    ADD COLUMN IF NOT EXISTS canonical_skill_id varchar(255),
    ADD COLUMN IF NOT EXISTS estimated_minutes integer;
ALTER TABLE question_metadata
    ADD CONSTRAINT ck_question_release_status_v1 CHECK (
        serving_status IN ('UNPUBLISHED','PUBLISHED','QUARANTINED','REVOKED','DEPRECATED')
    ),
    ADD CONSTRAINT ck_question_release_binding_v1 CHECK (
        serving_status <> 'PUBLISHED' OR (
            trust_status = 'TRUSTED' AND is_active IS TRUE
            AND content_bank IS NOT NULL AND content_version IS NOT NULL
            AND content_hash IS NOT NULL AND content_hash ~ '^[0-9a-f]{64}$'
            AND canonical_skill_id IS NOT NULL
            AND estimated_minutes IS NOT NULL AND estimated_minutes BETWEEN 1 AND 120
        )
    );
CREATE INDEX IF NOT EXISTS ix_question_metadata_serving_status
    ON question_metadata (serving_status);
COMMIT;
