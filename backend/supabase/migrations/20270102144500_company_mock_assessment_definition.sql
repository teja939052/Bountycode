-- Stable FK target for company mock assessment attempts.
INSERT INTO assessment_definitions (
    id, name, assessment_type, company_tags, topic_tags, difficulty,
    time_limit_minutes, question_count, is_active
) VALUES (
    'c4b3e517-1e2c-4a0f-ae52-aaa000000006',
    'Company Coding Mock Session',
    'company_mock',
    '[]'::jsonb,
    '[]'::jsonb,
    'mixed',
    180,
    3,
    TRUE
)
ON CONFLICT (id) DO NOTHING;
