"""Aptitude question bank.

Verified assessment questions following the canonical question schema:
{id, domain, skill_id, objective_id, type, format, difficulty, question,
 options, correct_index, answer, explanation, hints, misconception_signals,
 trust_status, source_bank, purpose}

Never written to MongoDB. Trust status: draft until promoted through trust
pipeline.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

APTITUDE_QUESTIONS: List[Dict[str, Any]] = [
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: VARIABLES AND STATE (NUMBER SYSTEMS)
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.number_systems.01",
        "domain": "aptitude",
        "skill_id": "aptitude.number_systems",
        "objective_id": "aptitude.number_systems.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which of the following is a prime number?",
        "options": ["51", "57", "61", "63"],
        "correct_index": 2,
        "answer": "61",
        "explanation": "61 is prime (only divisible by 1 and itself). 51 = 3×17, 57 = 3×19, 63 = 7×9.",
        "hints": [
            "Test divisibility by small primes (2, 3, 5, 7).",
            "Sum of digits: 51 → 6 (divisible by 3), 57 → 12 (divisible by 3).",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "aptitude.obj.number_systems.02",
        "domain": "aptitude",
        "skill_id": "aptitude.number_systems",
        "objective_id": "aptitude.number_systems.obj.evaluate",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "easy",
        "question": "What is the sum of the first 10 natural numbers?",
        "answer": "55",
        "explanation": "Sum = n(n+1)/2 = 10(11)/2 = 55.",
        "hints": [
            "Formula: sum of first n natural numbers = n(n+1)/2.",
            "n = 10, so sum = 10×11/2 = 55.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: PERCENTAGES
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.percentages.01",
        "domain": "aptitude",
        "skill_id": "aptitude.percentages",
        "objective_id": "aptitude.percentages.obj.calculate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What is 20% of 150?",
        "options": ["20", "30", "40", "50"],
        "correct_index": 1,
        "answer": "30",
        "explanation": "20% of 150 = (20/100) × 150 = 0.2 × 150 = 30.",
        "hints": [
            "Convert percent to decimal: 20% = 0.20.",
            "Multiply: 0.20 × 150 = 30.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "aptitude.obj.percentages.02",
        "domain": "aptitude",
        "skill_id": "aptitude.percentages",
        "objective_id": "aptitude.percentages.obj.increase_decrease",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "A shirt costs ₹400. After a 25% discount, what is the selling price?",
        "answer": "300",
        "explanation": "Discount = 25% of 400 = ₹100. Selling price = 400 - 100 = ₹300.",
        "hints": [
            "Calculate discount: 25% of 400 = 0.25 × 400 = 100.",
            "Selling price = original price - discount = 400 - 100 = 300.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: PROFIT AND LOSS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.profit_loss.01",
        "domain": "aptitude",
        "skill_id": "aptitude.profit_loss",
        "objective_id": "aptitude.profit_loss.obj.calculate_profit",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "A shopkeeper buys an item for ₹200 and sells it for ₹250. What is the profit percentage?",
        "options": ["20%", "25%", "30%", "35%"],
        "correct_index": 1,
        "answer": "25%",
        "explanation": "Profit = 250 - 200 = ₹50. Profit % = (50/200) × 100 = 25%.",
        "hints": [
            "Profit = Selling Price - Cost Price = 250 - 200 = 50.",
            "Profit % = (Profit / Cost Price) × 100 = (50/200) × 100 = 25%.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: RATIO AND PROPORTION
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.ratio_proportion.01",
        "domain": "aptitude",
        "skill_id": "aptitude.ratio_proportion",
        "objective_id": "aptitude.ratio_proportion.obj.simplify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What is the ratio of 45 minutes to 2 hours in simplest form?",
        "options": ["45:2", "3:8", "9:4", "15:4"],
        "correct_index": 1,
        "answer": "3:8",
        "explanation": "2 hours = 120 minutes. Ratio = 45:120 = 3:8 (dividing both by 15).",
        "hints": [
            "Convert to same unit: 2 hours = 120 minutes.",
            "Ratio = 45:120. Divide both by GCD(45,120) = 15: 45/15 = 3, 120/15 = 8.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: AVERAGES
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.averages.01",
        "domain": "aptitude",
        "skill_id": "aptitude.averages",
        "objective_id": "aptitude.averages.obj.calculate",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "The average of 5 numbers is 18. If one number is excluded, the average becomes 16. What is the excluded number?",
        "answer": "26",
        "explanation": "Sum of 5 numbers = 5 × 18 = 90. Sum of 4 numbers = 4 × 16 = 64. Excluded number = 90 - 64 = 26.",
        "hints": [
            "Total sum = 5 × 18 = 90.",
            "Sum of remaining 4 = 4 × 16 = 64.",
            "Excluded number = 90 - 64 = 26.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: SIMPLE INTEREST
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.simple_interest.01",
        "domain": "aptitude",
        "skill_id": "aptitude.simple_interest",
        "objective_id": "aptitude.simple_interest.obj.calculate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What is the simple interest on ₹1000 at 5% per annum for 3 years?",
        "options": ["₹100", "₹150", "₹200", "₹250"],
        "correct_index": 1,
        "answer": "₹150",
        "explanation": "SI = (P × R × T) / 100 = (1000 × 5 × 3) / 100 = 150.",
        "hints": [
            "SI = (P × R × T) / 100.",
            "SI = (1000 × 5 × 3) / 100 = 15000 / 100 = 150.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: TIME AND WORK
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.time_work.01",
        "domain": "aptitude",
        "skill_id": "aptitude.time_work",
        "objective_id": "aptitude.time_work.obj.calculate",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "A can complete a work in 10 days and B can complete the same work in 15 days. Working together, how many days will they take?",
        "answer": "6 days",
        "explanation": "A's rate = 1/10 per day, B's rate = 1/15 per day. Combined = 1/10 + 1/15 = 3/30 + 2/30 = 5/30 = 1/6 per day. Time = 1/(1/6) = 6 days.",
        "hints": [
            "A's rate = 1/10, B's rate = 1/15 per day.",
            "Combined rate = 1/10 + 1/15 = 5/30 = 1/6 per day.",
            "Time = 1 / (1/6) = 6 days.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: SPEED TIME DISTANCE
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.speed_time_distance.01",
        "domain": "aptitude",
        "skill_id": "aptitude.speed_time_distance",
        "objective_id": "aptitude.speed_time_distance.obj.calculate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "A train travels at 60 km/h. How far does it travel in 3.5 hours?",
        "options": ["180 km", "210 km", "240 km", "270 km"],
        "correct_index": 1,
        "answer": "210 km",
        "explanation": "Distance = Speed × Time = 60 × 3.5 = 210 km.",
        "hints": [
            "Distance = Speed × Time.",
            "60 × 3.5 = 210 km.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: PERMUTATIONS AND COMBINATIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.permutations_combinations.01",
        "domain": "aptitude",
        "skill_id": "aptitude.permutations_combinations",
        "objective_id": "aptitude.permutations_combinations.obj.calculate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "In how many ways can 3 students be selected from a group of 5?",
        "options": ["10", "15", "20", "60"],
        "correct_index": 0,
        "answer": "10",
        "explanation": "Number of ways = C(5,3) = 5! / (3! × 2!) = (5 × 4 × 3) / (3 × 2 × 1) = 10.",
        "hints": [
            "Use combination formula: C(n,r) = n! / (r! × (n-r)!).",
            "C(5,3) = 5! / (3! × 2!) = 120 / (6 × 2) = 10.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # APTITUDE: PROBABILITY
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.obj.probability.01",
        "domain": "aptitude",
        "skill_id": "aptitude.probability",
        "objective_id": "aptitude.probability.obj.calculate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "A die is rolled once. What is the probability of getting an even number?",
        "options": ["1/6", "1/3", "1/2", "2/3"],
        "correct_index": 2,
        "answer": "1/2",
        "explanation": "Even numbers on a die: 2, 4, 6 (3 outcomes). Total outcomes: 6. Probability = 3/6 = 1/2.",
        "hints": [
            "Even numbers on a die: 2, 4, 6 (3 outcomes).",
            "Total outcomes: 6. Probability = 3/6 = 1/2.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "diagnostic",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # RETEST QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.retest.percentages.01",
        "domain": "aptitude",
        "skill_id": "aptitude.percentages",
        "objective_id": "aptitude.percentages.obj.calculate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "If 40% of a number is 120, what is the number?",
        "options": ["300", "400", "500", "600"],
        "correct_index": 0,
        "answer": "300",
        "explanation": "Let x be the number. 40% of x = 120 → 0.4x = 120 → x = 120/0.4 = 300.",
        "hints": [
            "0.4x = 120, so x = 120/0.4 = 1200/4 = 300.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "retest",
    },
    {
        "id": "aptitude.retest.profit_loss.01",
        "domain": "aptitude",
        "skill_id": "aptitude.profit_loss",
        "objective_id": "aptitude.profit_loss.obj.calculate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "An item is sold for ₹220 at a profit of 10%. What is the cost price?",
        "options": ["₹180", "₹200", "₹220", "₹240"],
        "correct_index": 1,
        "answer": "₹200",
        "explanation": "SP = CP + Profit% of CP = CP + 0.1 CP = 1.1 CP. So 220 = 1.1 CP, CP = 220/1.1 = 200.",
        "hints": [
            "SP = CP × 1.1 = 220.",
            "CP = 220/1.1 = 200.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "retest",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # TRANSFER QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.transfer.percentages.01",
        "domain": "aptitude",
        "skill_id": "aptitude.percentages",
        "objective_id": "aptitude.percentages.obj.calculate",
        "type": "short_answer",
        "format": "short_answer",
        "difficulty": "hard",
        "question": "A number is first increased by 20% and then decreased by 20%. What is the net percentage change?",
        "answer": "4% decrease",
        "explanation": "Let original = 100. After 20% increase: 120. After 20% decrease: 120 × 0.8 = 96. Net change = (100 - 96)/100 = 4% decrease.",
        "hints": [
            "Use 100 as the base value.",
            "After 20% increase: 100 × 1.2 = 120. After 20% decrease: 120 × 0.8 = 96.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "transfer",
    },
    # ═══════════════════════════════════════════════════════════════════════════
    # RETENTION QUESTIONS
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "aptitude.retest.percentages.02",
        "domain": "aptitude",
        "skill_id": "aptitude.percentages",
        "objective_id": "aptitude.percentages.obj.calculate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What is 15% of 200?",
        "options": ["20", "30", "40", "50"],
        "correct_index": 1,
        "answer": "30",
        "explanation": "15% of 200 = 0.15 × 200 = 30.",
        "hints": [
            "15% = 0.15. 0.15 × 200 = 30.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "aptitude_questions",
        "purpose": "retention",
    },
]

APTITUDE_QUESTION_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in APTITUDE_QUESTIONS}


def get_aptitude_questions(skill_id: Optional[str] = None, limit: Optional[int] = None, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = APTITUDE_QUESTIONS
    if skill_id:
        result = [q for q in result if q.get("skill_id") == skill_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    if limit:
        result = result[:limit]
    return result


def get_aptitude_question(question_id: str) -> Optional[Dict[str, Any]]:
    return APTITUDE_QUESTION_BY_ID.get(question_id)


def get_aptitude_questions_by_objective(objective_id: str, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = [q for q in APTITUDE_QUESTIONS if q.get("objective_id") == objective_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    return result


__all__ = [
    "APTITUDE_QUESTIONS",
    "APTITUDE_QUESTION_BY_ID",
    "get_aptitude_questions",
    "get_aptitude_question",
    "get_aptitude_questions_by_objective",
]
