-- Stable FK target for server-owned company OA assessment attempts.
-- Per-attempt blueprint and private question snapshots remain in attempt_metadata.
INSERT INTO assessment_definitions (
    id, name, assessment_type, company_tags, topic_tags, difficulty,
    time_limit_minutes, question_count, is_active
) VALUES (
    'c4b3e517-1e2c-4a0f-ae52-aaa000000005',
    'Online Assessment Session',
    'mock_oa',
    '[]'::jsonb,
    '[]'::jsonb,
    'mixed',
    90,
    20,
    TRUE
)
ON CONFLICT (id) DO NOTHING;
