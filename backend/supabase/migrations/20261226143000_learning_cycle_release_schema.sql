-- BountyCode — Learning-cycle release schema
--
-- The durable learning service writes encounter-linked attempts and BKT
-- observations.  These objects existed in the reconciled Supabase database,
-- but were not represented by a versioned migration, which made a clean
-- release database differ from the ORM-backed integration tests.

ALTER TABLE public.learning_attempts
    ADD COLUMN IF NOT EXISTS assessment_session_id UUID,
    ADD COLUMN IF NOT EXISTS encounter_id UUID;

CREATE INDEX IF NOT EXISTS ix_learning_attempts_assessment_session_id
    ON public.learning_attempts (assessment_session_id);
CREATE INDEX IF NOT EXISTS ix_learning_attempts_encounter_id
    ON public.learning_attempts (encounter_id);

CREATE TABLE IF NOT EXISTS public.question_encounters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    assessment_session_id UUID NOT NULL,
    question_id VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_question_encounter
        UNIQUE (user_id, assessment_session_id, question_id)
);

CREATE INDEX IF NOT EXISTS ix_question_encounters_user_id
    ON public.question_encounters (user_id);
CREATE INDEX IF NOT EXISTS ix_question_encounters_assessment_session_id
    ON public.question_encounters (assessment_session_id);
CREATE INDEX IF NOT EXISTS ix_question_encounters_question_id
    ON public.question_encounters (question_id);

CREATE TABLE IF NOT EXISTS public.bkt_observations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    encounter_id UUID NOT NULL REFERENCES public.question_encounters(id) ON DELETE CASCADE,
    skill_id UUID NOT NULL REFERENCES public.skills(id) ON DELETE CASCADE,
    score INTEGER NOT NULL,
    mastery_level VARCHAR(50) NOT NULL,
    evidence_count INTEGER NOT NULL DEFAULT 0,
    score_at_snapshot INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_bkt_observation UNIQUE (user_id, encounter_id)
);

CREATE INDEX IF NOT EXISTS ix_bkt_observations_user_id
    ON public.bkt_observations (user_id);
CREATE INDEX IF NOT EXISTS ix_bkt_observations_encounter_id
    ON public.bkt_observations (encounter_id);
CREATE INDEX IF NOT EXISTS ix_bkt_observations_skill_id
    ON public.bkt_observations (skill_id);
