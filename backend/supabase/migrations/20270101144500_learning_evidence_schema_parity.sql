-- Additive parity for existing canonical ORM/Alembic evidence and identity.
-- No migration of historical attempts into independent evidence, no source
-- approval, no new graph prerequisites, no reward or student-state writes.
-- Reuses existing table names and unique constraints. The old Alembic
-- 002_add_encounter_bkt_tables definitions are the schema source.
-- Apply inside the migration runner's transaction.

ALTER TABLE public.users ADD COLUMN IF NOT EXISTS supabase_auth_user_id uuid;
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_supabase_auth_user_id
    ON public.users(supabase_auth_user_id);

ALTER TABLE public.learning_attempts
    ADD COLUMN IF NOT EXISTS assessment_session_id uuid,
    ADD COLUMN IF NOT EXISTS encounter_id uuid;
CREATE INDEX IF NOT EXISTS ix_learning_attempts_assessment_session_id
    ON public.learning_attempts(assessment_session_id);
CREATE INDEX IF NOT EXISTS ix_learning_attempts_encounter_id
    ON public.learning_attempts(encounter_id);

CREATE TABLE IF NOT EXISTS public.question_encounters (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    assessment_session_id uuid NOT NULL,
    question_id varchar(255) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_question_encounter UNIQUE(user_id, assessment_session_id, question_id)
);
CREATE INDEX IF NOT EXISTS ix_question_encounters_user_id ON public.question_encounters(user_id);
CREATE INDEX IF NOT EXISTS ix_question_encounters_assessment_session_id ON public.question_encounters(assessment_session_id);
CREATE INDEX IF NOT EXISTS ix_question_encounters_question_id ON public.question_encounters(question_id);

CREATE TABLE IF NOT EXISTS public.bkt_observations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    encounter_id uuid NOT NULL REFERENCES public.question_encounters(id) ON DELETE CASCADE,
    skill_id uuid NOT NULL REFERENCES public.skills(id) ON DELETE CASCADE,
    score integer NOT NULL,
    mastery_level varchar(50) NOT NULL,
    evidence_count integer NOT NULL DEFAULT 0,
    score_at_snapshot integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_bkt_observation UNIQUE(user_id, encounter_id)
);
CREATE INDEX IF NOT EXISTS ix_bkt_observations_user_id ON public.bkt_observations(user_id);
CREATE INDEX IF NOT EXISTS ix_bkt_observations_encounter_id ON public.bkt_observations(encounter_id);
CREATE INDEX IF NOT EXISTS ix_bkt_observations_skill_id ON public.bkt_observations(skill_id);

-- Handle installations already containing the tables via the historical
-- Alembic path: assert uniqueness without deleting or merging any conflicting
-- historical data. If a constraint name exists with another definition, stop.
DO $$
DECLARE
    encounter_key smallint[];
    observation_key smallint[];
BEGIN
    SELECT array_agg(attnum ORDER BY array_position(ARRAY['user_id','assessment_session_id','question_id']::text[],attname::text))
      INTO encounter_key FROM pg_attribute
      WHERE attrelid = 'public.question_encounters'::regclass
        AND attname IN ('user_id','assessment_session_id','question_id');
    SELECT array_agg(attnum ORDER BY array_position(ARRAY['user_id','encounter_id']::text[],attname::text))
      INTO observation_key FROM pg_attribute
      WHERE attrelid = 'public.bkt_observations'::regclass
        AND attname IN ('user_id','encounter_id');
    IF NOT EXISTS (
        SELECT 1 FROM pg_index i
        JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attname = 'supabase_auth_user_id'
        WHERE i.indrelid = 'public.users'::regclass AND i.indisunique AND i.indisvalid
          AND i.indpred IS NULL AND i.indexprs IS NULL AND i.indnkeyatts = 1
          AND i.indkey[0] = a.attnum
    ) THEN
        RAISE EXCEPTION 'Supabase identity requires a valid unique index';
    END IF;
    IF cardinality(encounter_key) IS DISTINCT FROM 3 OR cardinality(observation_key) IS DISTINCT FROM 2 THEN
        RAISE EXCEPTION 'Existing learning evidence schema has incompatible identity columns';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='public.question_encounters'::regclass AND contype='u' AND conkey=encounter_key) THEN
        ALTER TABLE public.question_encounters ADD CONSTRAINT uq_question_encounter UNIQUE(user_id,assessment_session_id,question_id);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='public.bkt_observations'::regclass AND contype='u' AND conkey=observation_key) THEN
        ALTER TABLE public.bkt_observations ADD CONSTRAINT uq_bkt_observation UNIQUE(user_id,encounter_id);
    END IF;
END $$;

-- Private server-owned tables; match the existing durable learning policy.
ALTER TABLE public.question_encounters ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.bkt_observations ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.question_encounters, public.bkt_observations FROM PUBLIC, anon, authenticated;

-- Identity-only complement of the existing 392-row seed, mechanically
-- selected from app.services.skill_taxonomy.all_canonical_ids(). Existing
-- names/UUIDs and metadata remain unchanged. Empty prerequisite defaults do
-- NOT establish graph roots; canonical graph eligibility remains in code.
INSERT INTO public.skills(name,topic,sub_topic,difficulty,is_active)
VALUES
('aptitude.ages','aptitude','ages','medium',true),
('aptitude.averages','aptitude','averages','medium',true),
('aptitude.geometry','aptitude','geometry','medium',true),
('aptitude.mensuration','aptitude','mensuration','medium',true),
('aptitude.ratio_proportion','aptitude','ratio_proportion','medium',true),
('aptitude.simplification','aptitude','simplification','medium',true),
('aptitude.speed_time_distance','aptitude','speed_time_distance','medium',true),
('aptitude.time_work','aptitude','time_work','medium',true),
('c.conditionals','c','conditionals','medium',true),
('c.functions','c','functions','medium',true),
('c.loops','c','loops','medium',true),
('c.operators','c','operators','medium',true),
('c.undefined_behavior','c','undefined_behavior','medium',true),
('c.variables','c','variables','medium',true),
('computational_thinking.algorithm_correctness','computational_thinking','algorithm_correctness','medium',true),
('computational_thinking.applying_to_unfamiliar','computational_thinking','applying_to_unfamiliar','medium',true),
('computational_thinking.arithmetic_expressions','computational_thinking','arithmetic_expressions','medium',true),
('computational_thinking.boolean_logic','computational_thinking','boolean_logic','medium',true),
('computational_thinking.boundary_conditions','computational_thinking','boundary_conditions','medium',true),
('computational_thinking.comparing_alternatives','computational_thinking','comparing_alternatives','medium',true),
('computational_thinking.comparisons_conditions','computational_thinking','comparisons_conditions','medium',true),
('computational_thinking.counters_accumulators','computational_thinking','counters_accumulators','medium',true),
('computational_thinking.debugging','computational_thinking','debugging','medium',true),
('computational_thinking.decision_making','computational_thinking','decision_making','medium',true),
('computational_thinking.dry_running','computational_thinking','dry_running','medium',true),
('computational_thinking.functions_decomposition','computational_thinking','functions_decomposition','medium',true),
('computational_thinking.inputs_outputs','computational_thinking','inputs_outputs','medium',true),
('computational_thinking.invariants','computational_thinking','invariants','medium',true),
('computational_thinking.iteration','computational_thinking','iteration','medium',true),
('computational_thinking.logical_operators','computational_thinking','logical_operators','medium',true),
('computational_thinking.loop_boundaries','computational_thinking','loop_boundaries','medium',true),
('computational_thinking.nested_iteration','computational_thinking','nested_iteration','medium',true),
('computational_thinking.parameters_return','computational_thinking','parameters_return','medium',true),
('computational_thinking.pseudocode','computational_thinking','pseudocode','medium',true),
('computational_thinking.scope_state','computational_thinking','scope_state','medium',true),
('computational_thinking.sequential_execution','computational_thinking','sequential_execution','medium',true),
('computational_thinking.short_circuit','computational_thinking','short_circuit','medium',true),
('computational_thinking.test_case_construction','computational_thinking','test_case_construction','medium',true),
('computational_thinking.time_space_complexity','computational_thinking','time_space_complexity','medium',true),
('computational_thinking.understanding_problems','computational_thinking','understanding_problems','medium',true),
('computational_thinking.variables_state','computational_thinking','variables_state','medium',true),
('dsa.big_o','dsa','big_o','medium',true),
('dsa.binary_heap','dsa','binary_heap','medium',true),
('dsa.binary_tree','dsa','binary_tree','medium',true),
('dsa.complexity','dsa','complexity','medium',true),
('dsa.deque','dsa','deque','medium',true),
('dsa.graph_traversal','dsa','graph_traversal','medium',true),
('dsa.invariants','dsa','invariants','medium',true),
('dsa.linear_search','dsa','linear_search','medium',true),
('dsa.linked_list_circular','dsa','linked_list_circular','medium',true),
('dsa.linked_list_doubly','dsa','linked_list_doubly','medium',true),
('dsa.linked_list_singly','dsa','linked_list_singly','medium',true),
('dsa.mathematical','dsa','mathematical','medium',true),
('dsa.mixed_problems','dsa','mixed_problems','medium',true),
('dsa.queue','dsa','queue','medium',true),
('dsa.shortest_path','dsa','shortest_path','medium',true),
('dsa.sorting_basic','dsa','sorting_basic','medium',true),
('dsa.sorting_efficient','dsa','sorting_efficient','medium',true),
('java.arrays','java','arrays','medium',true),
('java.packages','java','packages','medium',true),
('java.strings','java','strings','medium',true),
('pseudocode.algorithm_correctness','pseudocode','algorithm_correctness','medium',true),
('pseudocode.arithmetic_expressions','pseudocode','arithmetic_expressions','medium',true),
('pseudocode.arrays','pseudocode','arrays','medium',true),
('pseudocode.bitwise','pseudocode','bitwise','medium',true),
('pseudocode.boolean_logic','pseudocode','boolean_logic','medium',true),
('pseudocode.bug_identification','pseudocode','bug_identification','medium',true),
('pseudocode.comparisons_conditions','pseudocode','comparisons_conditions','medium',true),
('pseudocode.complexity','pseudocode','complexity','medium',true),
('pseudocode.dry_running','pseudocode','dry_running','medium',true),
('pseudocode.functions','pseudocode','functions','medium',true),
('pseudocode.iteration','pseudocode','iteration','medium',true),
('pseudocode.nested_conditions','pseudocode','nested_conditions','medium',true),
('pseudocode.nested_loops','pseudocode','nested_loops','medium',true),
('pseudocode.output_prediction','pseudocode','output_prediction','medium',true),
('pseudocode.recursion','pseudocode','recursion','medium',true),
('pseudocode.strings','pseudocode','strings','medium',true),
('pseudocode.variables_state','pseudocode','variables_state','medium',true),
('python.arrays','python','arrays','medium',true),
('python.boolean','python','boolean','medium',true),
('python.branching','python','branching','medium',true),
('python.collections','python','collections','medium',true),
('python.comparisons','python','comparisons','medium',true),
('python.composition','python','composition','medium',true),
('python.conditionals','python','conditionals','medium',true),
('python.data_organization','python','data_organization','medium',true),
('python.debugging','python','debugging','medium',true),
('python.dictionaries','python','dictionaries','medium',true),
('python.expressions','python','expressions','medium',true),
('python.for_loops','python','for_loops','medium',true),
('python.functions','python','functions','medium',true),
('python.inheritance','python','inheritance','medium',true),
('python.iterators','python','iterators','medium',true),
('python.lists','python','lists','medium',true),
('python.loop_control','python','loop_control','medium',true),
('python.loops','python','loops','medium',true),
('python.nested_loops','python','nested_loops','medium',true),
('python.oop','python','oop','medium',true),
('python.oop_classes','python','oop_classes','medium',true),
('python.recursion','python','recursion','medium',true),
('python.return_values','python','return_values','medium',true),
('python.scope','python','scope','medium',true),
('python.sets','python','sets','medium',true),
('python.strings','python','strings','medium',true),
('python.variables','python','variables','medium',true),
('python.while','python','while','medium',true),
('reasoning.classification','reasoning','classification','medium',true),
('reasoning.input_output','reasoning','input_output','medium',true),
('reasoning.logical_deductions','reasoning','logical_deductions','medium',true),
('reasoning.logical_puzzles','reasoning','logical_puzzles','medium',true),
('reasoning.nonverbal_reasoning','reasoning','nonverbal_reasoning','medium',true),
('reasoning.number_series','reasoning','number_series','medium',true)
ON CONFLICT (name) DO NOTHING;
