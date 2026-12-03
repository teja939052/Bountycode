"""Logical Reasoning question bank.

Verified assessment questions following the canonical question schema.
Never written to MongoDB. Trust status: draft.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

REASONING_QUESTIONS: List[Dict[str, Any]] = [
    # ═══════════════════════════════════════════════════════════════════════════
    # LOGICAL REASONING: NUMBER SERIES
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.obj.number_series.01",
        "domain": "reasoning",
        "skill_id": "reasoning.number_series",
        "objective_id": "reasoning.number_series.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What comes next: 2, 4, 8, 16, ?",
        "options": ["24", "32", "48", "64"],
        "correct_index": 1,
        "answer": "32",
        "explanation": "Each term is multiplied by 2: 2×2=4, 4×2=8, 8×2=16, 16×2=32.",
        "hints": [
            "Look at the ratio between consecutive terms: 4/2 = 2, 8/4 = 2, 16/8 = 2.",
            "Multiply the last term by 2: 16 × 2 = 32.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "reasoning.obj.number_series.02",
        "domain": "reasoning",
        "skill_id": "reasoning.number_series",
        "objective_id": "reasoning.number_series.obj.evaluate",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What comes next: 5, 10, 20, 40, 80, ?",
        "answer": "160",
        "explanation": "Each term is multiplied by 2: 80 × 2 = 160.",
        "hints": [
            "Check the ratio between consecutive terms.",
            "80 × 2 = 160.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # LOGICAL REASONING: ANALOGIES
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.obj.analogies.01",
        "domain": "reasoning",
        "skill_id": "reasoning.analogies",
        "objective_id": "reasoning.analogies.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Hand is to Glove as Foot is to ______.",
        "options": ["Shoe", "Sock", "Leg", "Toe"],
        "correct_index": 0,
        "answer": "Shoe",
        "explanation": "A hand is covered by a glove; similarly, a foot is covered by a shoe.",
        "hints": [
            "Identify the relationship: hand → glove (covering).",
            "Find the item that covers a foot.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "reasoning.obj.analogies.02",
        "domain": "reasoning",
        "skill_id": "reasoning.analogies",
        "objective_id": "reasoning.analogies.obj.apply",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Book is to Author as Song is to ______.",
        "options": ["Singer", "Composer", "Listener", "Music"],
        "correct_index": 1,
        "answer": "Composer",
        "explanation": "An author writes a book; a composer writes/composes a song.",
        "hints": [
            "Identify the relationship: creator → creation.",
            "Who creates/composes a song?",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # LOGICAL REASONING: CODING AND DECODING
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.obj.coding_decoding.01",
        "domain": "reasoning",
        "skill_id": "reasoning.coding_decoding",
        "objective_id": "reasoning.coding_decoding.obj.decode",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "If CAT is coded as DDW, what is DOG coded as?",
        "options": ["ERJ", "ERI", "FQJ", "FQI"],
        "correct_index": 0,
        "answer": "ERJ",
        "explanation": "C→D (+1), A→D (+3), T→W (+3). Applying same pattern: D→E (+1), O→R (+3), G→J (+3) = ERJ.",
        "hints": [
            "C→D (+1), A→D (+3), T→W (+3).",
            "Apply same shifts: D→E, O→R, G→J.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # LOGICAL REASONING: BLOOD RELATIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.obj.blood_relations.01",
        "domain": "reasoning",
        "skill_id": "reasoning.blood_relations",
        "objective_id": "reasoning.blood_relations.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Pointing to a photograph, Ravi says, 'She is the daughter of my father's only son.' How is Ravi related to the girl?",
        "options": ["Father", "Uncle", "Brother", "Cousin"],
        "correct_index": 0,
        "answer": "Father",
        "explanation": "My father's only son = Ravi himself. She is Ravi's daughter. So Ravi is the father.",
        "hints": [
            "'My father's only son' = Ravi himself.",
            "She is Ravi's daughter → Ravi is her father.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # LOGICAL REASONING: DIRECTION SENSE
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.obj.direction_sense.01",
        "domain": "reasoning",
        "skill_id": "reasoning.direction_sense",
        "objective_id": "reasoning.direction_sense.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "A man walks 5 km North, then turns right and walks 3 km, then turns right again and walks 5 km. How far is he from the starting point?",
        "options": ["3 km", "5 km", "8 km", "10 km"],
        "correct_index": 0,
        "answer": "3 km",
        "explanation": "North 5km, then right (East) 3km, then right (South) 5km. Net displacement: 3 km East from start.",
        "hints": [
            "Draw the path: North 5km, East 3km, South 5km.",
            "North and South cancel out. Net: 3 km East.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # LOGICAL REASONING: SYLLOGISMS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.obj.syllogisms.01",
        "domain": "reasoning",
        "skill_id": "reasoning.syllogisms",
        "objective_id": "reasoning.syllogisms.obj.evaluate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "All men are mortal. Socrates is a man. Therefore:",
        "options": ["Socrates is mortal", "Socrates is immortal", "All mortals are men", "Cannot determine"],
        "correct_index": 0,
        "answer": "Socrates is mortal",
        "explanation": "If all men are mortal and Socrates is a man, then Socrates is mortal (valid syllogism).",
        "hints": [
            "All men are mortal. Socrates is a man. Therefore Socrates is mortal.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # RETEST QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.retest.number_series.01",
        "domain": "reasoning",
        "skill_id": "reasoning.number_series",
        "objective_id": "reasoning.number_series.obj.evaluate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What comes next: 1, 4, 9, 16, 25, ?",
        "options": ["36", "49", "64", "81"],
        "correct_index": 0,
        "answer": "36",
        "explanation": "Square numbers: 1²=1, 2²=4, 3²=9, 4²=16, 5²=25, 6²=36.",
        "hints": [
            "These are perfect squares: 1², 2², 3², 4², 5².",
            "Next is 6² = 36.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "retest",
    },
    {
        "id": "reasoning.retest.analogies.01",
        "domain": "reasoning",
        "skill_id": "reasoning.analogies",
        "objective_id": "reasoning.analogies.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Doctor is to Hospital as Teacher is to ______.",
        "options": ["School", "Class", "Student", "Book"],
        "correct_index": 0,
        "answer": "School",
        "explanation": "A doctor works in a hospital; a teacher works in a school.",
        "hints": [
            "Doctor works in hospital. Teacher works in school.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "retest",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # TRANSFER QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.transfer.logical_deductions.01",
        "domain": "reasoning",
        "skill_id": "reasoning.logical_deductions",
        "objective_id": "reasoning.logical_deductions.obj.evaluate",
        "type": "short_answer",
        "format": "short_answer",
        "difficulty": "hard",
        "question": "All A are B. Some B are C. Can we conclude 'Some A are C'? Explain.",
        "answer": "No. All A are B means A is entirely within B. Some B are C means there is an overlap between B and C, but that overlap might not include any A. So we cannot conclude 'Some A are C'.",
        "explanation": "The overlap between B and C might not include any elements of A.",
        "hints": [
            "Draw Venn diagrams: A inside B, C overlapping B.",
            "The C overlap might not touch A.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "transfer",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # RETENTION QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "reasoning.retest.analogies.01",
        "domain": "reasoning",
        "skill_id": "reasoning.analogies",
        "objective_id": "reasoning.analogies.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Eye is to Eye as Ear is to ______.",
        "options": ["Ear", "Head", "Face", "Hearing"],
        "correct_index": 0,
        "answer": "Eye",
        "explanation": "Eye:Eye is identity (same word repeated). Ear:Ear is identity.",
        "hints": [
            "Eye:Eye means the same word repeated.",
            "Ear:Ear is the same pattern.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "reasoning_questions",
        "purpose": "retention",
    },
]

REASONING_QUESTION_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in REASONING_QUESTIONS}


def get_reasoning_questions(skill_id: Optional[str] = None, limit: Optional[int] = None, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = REASONING_QUESTIONS
    if skill_id:
        result = [q for q in result if q.get("skill_id") == skill_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    if limit:
        result = result[:limit]
    return result


def get_reasoning_question(question_id: str) -> Optional[Dict[str, Any]]:
    return REASONING_QUESTION_BY_ID.get(question_id)


def get_reasoning_questions_by_objective(objective_id: str, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = [q for q in REASONING_QUESTIONS if q.get("objective_id") == objective_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    return result


__all__ = [
    "REASONING_QUESTIONS",
    "REASONING_QUESTION_BY_ID",
    "get_reasoning_questions",
    "get_reasoning_question",
    "get_reasoning_questions_by_objective",
]
