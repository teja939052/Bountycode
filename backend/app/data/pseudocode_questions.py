"""Pseudocode question bank.

Verified assessment questions following the canonical question schema.
Never written to MongoDB. Trust status: draft until promoted through trust
pipeline.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

PSEUDOCODE_QUESTIONS: List[Dict[str, Any]] = [
    # ═══════════════════════════════════════════════════════════════════════════
    # PSEUDOCODE: VARIABLES AND STATE
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "pseudocode.obj.variables_state.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.variables_state",
        "objective_id": "pseudocode.variables_state.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "easy",
        "question": "Trace: SET x = 5; SET y = 10; SET x = x + y; PRINT x",
        "answer": "15",
        "explanation": "x = 5, y = 10, x = x + y = 5 + 10 = 15, PRINT x outputs 15.",
        "hints": [
            "Track x and y after each line.",
            "x = 5, y = 10, x = 5 + 10 = 15.",
        ],
        "misconception_signals": ["ct.variable_permanent_first_value"],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "pseudocode.obj.variables_state.02",
        "domain": "pseudocode",
        "skill_id": "pseudocode.variables_state",
        "objective_id": "pseudocode.variables_state.obj.trace",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "Trace:\nSET a = 3\nSET b = 7\nSET temp = a\nSET a = b\nSET b = temp\nPRINT a, b",
        "answer": "7 3",
        "explanation": "a = 3, b = 7, temp = a (3), a = b (7), b = temp (3). Output: 7 3.",
        "hints": [
            "Trace each variable after each line.",
            "temp = 3, a = 7, b = 3.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # PSEUDOCODE: COMPARISONS AND CONDITIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "pseudocode.obj.comparisons_conditions.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.comparisons_conditions",
        "objective_id": "pseudocode.comparisons_conditions.obj.evaluate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "IF x > 10 THEN PRINT 'Large' ELSE PRINT 'Small'. If x = 7, what prints?",
        "options": ["Large", "Small", "Both", "Error"],
        "correct_index": 1,
        "answer": "Small",
        "explanation": "x = 7, x > 10 is False, so ELSE branch runs: PRINT 'Small'.",
        "hints": [
            "Is 7 > 10? No.",
            "ELSE branch runs.",
        ],
        "misconception_signals": ["ct.both_branches_executed"],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # PSEUDOCODE: LOOPS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "pseudocode.obj.iteration.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.iteration",
        "objective_id": "pseudocode.iteration.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace:\nSET total = 0\nFOR i = 1 TO 3\n  total = total + i\nEND FOR\nPRINT total",
        "answer": "6",
        "explanation": "total = 0 + 1 = 1, then 1 + 2 = 3, then 3 + 3 = 6. Print 6.",
        "hints": [
            "Track total after each iteration: 1, 3, 6.",
            "Total = 1 + 2 + 3 = 6.",
        ],
        "misconception_signals": ["ct.reset_accumulator_inside_loop"],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # PSEUDOCODE: FUNCTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "pseudocode.obj.functions.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.functions",
        "objective_id": "pseudocode.functions.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace:\nFUNCTION double(n):\n  RETURN n * 2\nEND FUNCTION\nSET result = double(4)\nPRINT result",
        "answer": "8",
        "explanation": "double(4) returns 4 * 2 = 8. result = 8. PRINT result outputs 8.",
        "hints": [
            "double(4) = 4 * 2 = 8.",
            "result = 8.",
        ],
        "misconception_signals": ["ct.ignore_returned_value"],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # PSEUDOCODE: SCOPE
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "pseudocode.obj.scope.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.scope",
        "objective_id": "pseudocode.scope.obj.trace",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "FUNCTION outer():\n  x = 5\n  FUNCTION inner():\n    x = 10\n  INNER()\n  PRINT x\nEND FUNCTION\nOUTER()\nWhat prints?",
        "options": ["5", "10", "Error", "Depends on language"],
        "correct_index": 0,
        "answer": "5",
        "explanation": "x = 5 in outer. inner defines its own local x = 10. outer's x remains 5.",
        "hints": [
            "inner() has its own local x = 10.",
            "outer's x is unchanged at 5.",
        ],
        "misconception_signals": ["ct.functions_share_locals"],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # RETEST QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "pseudocode.retest.variables_state.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.variables_state",
        "objective_id": "pseudocode.variables_state.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace:\nSET a = 7\nSET b = a\nSET a = 3\nSET b = 9\nPRINT a, b",
        "answer": "3 9",
        "explanation": "a = 7, b = a (copy 7 into b), a = 3, b = 9. Final: a = 3, b = 9.",
        "hints": [
            "b = a copies 7 into b; they are independent after that.",
            "a = 3, b = 9.",
        ],
        "misconception_signals": ["ct.assignment_equality", "ct.variable_permanent_first_value"],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "retest",
    },
    {
        "id": "pseudocode.retest.comparisons_conditions.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.comparisons_conditions",
        "objective_id": "pseudocode.comparisons_conditions.obj.evaluate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "IF score >= 60 THEN PRINT 'Pass' ELSE PRINT 'Fail'. If score = 45, what prints?",
        "options": ["Pass", "Fail", "Both", "Error"],
        "correct_index": 1,
        "answer": "Fail",
        "explanation": "score = 45, 45 >= 60 is False, ELSE branch runs: PRINT 'Fail'.",
        "hints": [
            "Is 45 >= 60? No.",
            "ELSE branch executes.",
        ],
        "misconception_signals": ["ct.both_branches_executed"],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "retest",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # TRANSFER QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "pseudocode.transfer.iteration.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.iteration",
        "objective_id": "pseudocode.iteration.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "hard",
        "question": "Trace:\nSET sum = 0\nFOR i = 1 TO 5\n  IF i % 2 = 0 THEN\n    sum = sum + i\n  END IF\nEND FOR\nPRINT sum",
        "answer": "6",
        "explanation": "Even numbers in 1..5 are 2 and 4. sum = 0 + 2 + 4 = 6.",
        "hints": [
            "Even numbers between 1 and 5: 2 and 4.",
            "sum = 0 + 2 + 4 = 6.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "transfer",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # RETENTION QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "pseudocode.retest.variables_state.01",
        "domain": "pseudocode",
        "skill_id": "pseudocode.variables_state",
        "objective_id": "pseudocode.variables_state.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "easy",
        "question": "Trace:\nSET x = 100\nSET x = 50\nPRINT x",
        "answer": "50",
        "explanation": "x = 100, then x = 50 (reassignment overwrites). PRINT x outputs 50.",
        "hints": [
            "Reassignment replaces the previous value.",
        ],
        "misconception_signals": ["ct.variable_permanent_first_value"],
        "trust_status": "draft",
        "source_bank": "pseudocode_questions",
        "purpose": "retention",
    },
]

PSEUDOCODE_QUESTION_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in PSEUDOCODE_QUESTIONS}


def get_pseudocode_questions(skill_id: Optional[str] = None, limit: Optional[int] = None, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = PSEUDOCODE_QUESTIONS
    if skill_id:
        result = [q for q in result if q.get("skill_id") == skill_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    if limit:
        result = result[:limit]
    return result


def get_pseudocode_question(question_id: str) -> Optional[Dict[str, Any]]:
    return PSEUDOCODE_QUESTION_BY_ID.get(question_id)


def get_pseudocode_questions_by_objective(objective_id: str, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = [q for q in PSEUDOCODE_QUESTIONS if q.get("objective_id") == objective_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    return result


__all__ = [
    "PSEUDOCODE_QUESTIONS",
    "PSEUDOCODE_QUESTION_BY_ID",
    "get_pseudocode_questions",
    "get_pseudocode_question",
    "get_pseudocode_questions_by_objective",
]
