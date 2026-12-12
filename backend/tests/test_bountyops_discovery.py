"""Seeded model-based checks of the actual independent-evidence projection."""
import os
import random
from types import SimpleNamespace

import pytest

from app.services.evidence_aggregate import independent_summary

SEED = int(os.environ.get('BOUNTYOPS_SEED', '20261211'))
CASES = int(os.environ.get('BOUNTYOPS_CASES', '64'))
if not 0 <= SEED <= 0xffffffff or not 8 <= CASES <= 256:
    raise ValueError('Invalid discovery seed or case count')


def make_row(rng, index):
    # Model validity independently from the application projection. Each row
    # is either eligible or violates exactly one evidence requirement.
    qid = f'q{rng.randrange(12)}'
    passed = bool(rng.randrange(2))
    difficulty = rng.choice(('easy', 'medium', 'hard'))
    transfer, delayed = bool(rng.randrange(2)), bool(rng.randrange(2))
    kind = rng.choice(('valid', 'valid', 'valid', 'assisted', 'ungraded',
                       'untrusted', 'no_encounter', 'no_session', 'retry',
                       'no_question', 'non_boolean'))
    row = SimpleNamespace(question_id=qid, passed=passed, evidence_type='independent',
                          encounter_id=f'enc-{index}', assessment_session_id='synthetic-session',
                          attempt_number=1, attempt_metadata={
                              'server_graded': True, 'trust_status': 'TRUSTED',
                              'difficulty': difficulty, 'transfer_verified': transfer,
                              'retention_verified': delayed})
    if kind == 'assisted': row.evidence_type = 'assisted'
    elif kind == 'ungraded': row.attempt_metadata['server_graded'] = False
    elif kind == 'untrusted': row.attempt_metadata['trust_status'] = 'UNVERIFIED'
    elif kind == 'no_encounter': row.encounter_id = None
    elif kind == 'no_session': row.assessment_session_id = None
    elif kind == 'retry': row.attempt_number = 2
    elif kind == 'no_question': row.question_id = ''
    elif kind == 'non_boolean': row.passed = 1
    return row, (qid, passed, difficulty, transfer, delayed, kind)




def verify_cognitive_projection(rng):
    rows = []
    prefix = f"synthetic-{rng.randrange(1000000)}"

    def add(kind, context, delay=None, passed=True,
            component="component-a", corrupt=None):

        index = len(rows)
        source = "source" if kind == "transfer" else context

        proof = {
            "version": "cognitive-check-v1",
            "kind": kind,
            "anchors": ["anchor-a", "anchor-b"],
            "component": component,
            "context": context,
            "source_context": source,
            "family": f"family-{index}",
            "anchor_at": "2026-01-01T00:00:00+00:00",
            "reserved_at": "2026-03-01T00:00:00+00:00",
            "delay_days": delay,
        }

        meta = {
            "server_graded": True,
            "trust_status": "TRUSTED",
            "source": "released_assessment",
            "difficulty": "medium",
            "transfer_verified": kind == "transfer",
            "retention_verified": kind == "retention",
            "cognitive_check": proof,
        }

        if corrupt == "source":
            meta["source"] = "practice"
        elif corrupt == "version":
            proof["version"] = "unknown"
        elif corrupt == "anchors":
            proof["anchors"] = ["same", "same"]
        elif corrupt == "missing":
            proof.pop("family")
        elif corrupt == "same_context":
            proof["source_context"] = context
        elif corrupt == "legacy":
            meta.pop("cognitive_check")
        elif corrupt == "flag":
            meta["transfer_verified"] = False

        rows.append(SimpleNamespace(
            question_id=f"{prefix}-{index}",
            passed=passed,
            evidence_type="independent",
            encounter_id=f"enc-{index}",
            assessment_session_id="synthetic-session",
            attempt_number=1,
            attempt_metadata=meta,
        ))

    # Multiple questions in one context count once.
    for _ in range(rng.randint(2, 6)):
        add("transfer", "context-a")

    add("transfer", "context-b")
    add("transfer", "context-a", component="component-b")

    # Three distinct retention milestones.
    for delay in (7, 21, 45):
        add("retention", "context-a", delay)
        add("retention", "context-a", delay)

    # Invalid evidence cannot increase cognitive credit.
    for defect in (
        "source", "version", "anchors", "missing",
        "same_context", "legacy", "flag"
    ):
        add("transfer", f"invalid-{defect}", corrupt=defect)

    add("transfer", "incorrect", passed=False)
    add("retention", "invalid-delay", 8)
    add("retention", "boolean-delay", True)

    rng.shuffle(rows)
    actual = independent_summary(rows)

    assert actual["transfer"] == 3
    assert actual["delayed"] == 3
    assert actual["distinct_questions"] == len(rows)
    assert actual["correct"] == len(rows) - 1
    assert independent_summary(rows + rows) == actual

@pytest.mark.parametrize('case', range(CASES))
def test_generated_evidence_sequence(case):
    rng = random.Random((SEED << 16) + case)
    rows, model = [], {}
    trace = []
    for i in range(rng.randrange(0, 65)):
        row, (qid, passed, difficulty, transfer, delayed, kind) = make_row(rng, i)
        rows.append(row)
        trace.append((qid, passed, difficulty, transfer, delayed, kind))
        if kind == 'valid' and qid not in model:
            model[qid] = (passed, difficulty, transfer, delayed)
    context = f'seed={SEED} case={case} synthetic_events={trace!r}'
    actual = independent_summary(rows)
    correct = sum(x[0] for x in model.values())
    expected = {
        'distinct_questions': len(model), 'correct': correct,
        'weighted': sum({'easy': .75, 'medium': 1., 'hard': 1.5}[x[1]] for x in model.values() if x[0]),
        # Legacy booleans alone cannot establish cognitive proof.
        'transfer': 0,
        'delayed': 0,
        'score': round(10 * correct / len(model)) if model else 0,
        'observations': [{'question_id': q, 'correct': x[0], 'server_graded': True} for q, x in model.items()],
    }
    assert {k: actual[k] for k in expected} == expected, context
    assert 0 <= actual['level'] <= 5, context
    # Replaying already observed events cannot manufacture additional evidence.
    assert independent_summary(rows + rows) == actual, context
    verify_cognitive_projection(rng)
