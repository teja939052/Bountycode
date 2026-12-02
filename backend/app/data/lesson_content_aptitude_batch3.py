"""Hand-crafted lesson content for Aptitude batch 3 (lessons 11-20).

Lesson ID format: apt-l{level:02d}-{lesson:02d}
"""

from typing import Any


def _lesson(
    lesson_id: str,
    theory: str,
    analogy: str,
    sections: list[dict[str, Any]],
    code_example: dict[str, Any] | None = None,
    common_mistakes: list[dict[str, Any]] | None = None,
    exercise: dict[str, Any] | None = None,
    quiz: dict[str, Any] | None = None,
    key_takeaways: list[str] | None = None,
    next_steps: str = "",
) -> tuple[str, dict[str, Any]]:
    content: dict[str, Any] = {
        "theory": theory,
        "analogy": analogy,
        "sections": sections,
    }
    if code_example:
        content["code_example"] = code_example
    if common_mistakes:
        content["common_mistakes"] = common_mistakes
    if exercise:
        content["exercise"] = exercise
    if quiz:
        content["quiz"] = quiz
    if key_takeaways:
        content["key_takeaways"] = key_takeaways
    if next_steps:
        content["next_steps"] = next_steps
    return lesson_id, content


def _code(code: str, annotations: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"code": code}
    if annotations:
        result["annotations"] = annotations
    return result


HAND_CRAFTED_APTITUDE_BATCH3_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_APTITUDE_BATCH3_LESSONS.update(dict([

    # =========================================================================
    # APTITUDE BATCH 3 (lessons 11-20)
    # =========================================================================
    _lesson(
        lesson_id="apt-l02-11",
        theory=(
            "Mixtures: alligation rule finds ratio to mix two ingredients at given prices to get mean price."
        ),
        analogy=(
            "Mixing two liquids at different prices to get target price.",
        ),
        sections=[
            {
                "heading": "Alligation rule",
                "body": "Cheaper: c, Dearer: d, Mean: m; ratio = (d-m):(m-c).",
            },
        ],
        code_example=_code(
            "c = 10\nd = 20\nm = 15\nprint(d-m, m-c)"
        ),
        common_mistakes=[
            {"mistake": "Swapping ratio terms", "fix": "Ratio = (dearer price - mean price) : (mean price - cheaper price)."},
        ],
        exercise={
            "description": "c=10, d=20, m=15. Find ratio.",
            "starter_code": "c = 10\nd = 20\nm = 15\n# TODO print(d-m, m-c)",
            "hints": "d-m = 5, m-c = 5, ratio = 5:5 = 1:1",
            "expected_output": "(5, 5)",
        },
        quiz={
            "question": "Alligation ratio =?",
            "options": ["(d-m):(m-c)", "(m-c):(d-m)", "(c-m):(d-m)", "nothing"],
            "correct": 0,
            "explanation": "Ratio = (dearer price - mean price) : (mean price - cheaper price).",
        },
        key_takeaways=[
            "(d-m):(m-c)",
            "dearer price - mean price : mean price - cheaper price",
            "alligation rule",
        ],
        next_steps="Learn partnerships.",
    ),
    _lesson(
        lesson_id="apt-l02-12",
        theory=(
            "Partnership: profit share is proportional to (investment × time). "
            "If A invests I₁ for T₁ and B invests I₂ for T₂, profit ratio = (I₁×T₁) : (I₂×T₂)."
        ),
        analogy=(
            "Profit shared based on how much and how long each invested.",
        ),
        sections=[
            {
                "heading": "Partnership",
                "body": "A invests 1000 for 6 months, B invests 2000 for 3 months; ratio = (1000×6):(2000×3) = 1:1.",
            },
        ],
        code_example=_code(
            "a_inv = 1000\na_time = 6\nb_inv = 2000\nb_time = 3\nprint(a_inv * a_time, b_inv * b_time)"
        ),
        common_mistakes=[
            {"mistake": "Forgetting time factor", "fix": "Multiply investment by time period."},
        ],
        exercise={
            "description": "A: 1000×6, B: 2000×3. Find profit ratio.",
            "starter_code": "a_inv = 1000\na_time = 6\nb_inv = 2000\nb_time = 3\n# TODO print(a_inv * a_time, b_inv * b_time)",
            "hints": "a_inv*a_time = 6000\nb_inv*b_time = 6000\n6000:6000 = 1:1",
            "expected_output": "(6000, 6000)",
        },
        quiz={
            "question": "Profit share based on?",
            "options": ["investment × time", "investment only", "time only", "equal split"],
            "correct": 0,
            "explanation": "Profit share proportional to investment × duration.",
        },
        key_takeaways=[
            "investment × time",
            "ratio of products",
            "partnership rule",
        ],
        next_steps="Learn averages.",
    ),
    _lesson(
        lesson_id="apt-l02-13",
        theory=(
            "Average = sum of values / count of values. Weighted average = Σ(w×x) / Σw."
        ),
        analogy=(
            "Average is the balancing point of values.",
        ),
        sections=[
            {
                "heading": "Average",
                "body": "avg of {2, 4, 6} = 12/3 = 4.",
            },
        ],
        code_example=_code(
            "arr = [2, 4, 6]\navg = sum(arr) / len(arr)\nprint(avg)"
        ),
        common_mistakes=[
            {"mistake": "Integer division truncates", "fix": "Use float for precise average."},
        ],
        exercise={
            "description": "Find average of {3, 7, 5}.",
            "starter_code": "arr = [3, 7, 5]\n# TODO avg = sum(arr) / len(arr)\n# TODO print(avg)",
            "hints": "sum = 15, count = 3, avg = 5.0",
            "expected_output": "5.0",
        },
        quiz={
            "question": "Average =?",
            "options": ["sum / count", "sum × count", "sum + count", "sum - count"],
            "correct": 0,
            "explanation": "Average = total sum divided by count.",
        },
        key_takeaways=[
            "sum / count",
            "weighted average = Σ(w×x) / Σw",
            "average rule",
        ],
        next_steps="Learn percentages-advanced.",
    ),
    _lesson(
        lesson_id="apt-l02-14",
        theory=(
            "Percentage change = (new - old) / old × 100. Increase if positive, decrease if negative."
        ),
        analogy=(
            "Percentage change measures relative change from original.",
        ),
        sections=[
            {
                "heading": "Percentage change",
                "body": "old=100, new=120; change = (120-100)/100 × 100 = 20%.",
            },
        ],
        code_example=_code(
            "old = 100\nnew = 150\nprint((new-old)*100/old)"
        ),
        common_mistakes=[
            {"mistake": "Using new as base", "fix": "Always divide by old/original value."},
        ],
        exercise={
            "description": "old=100, new=150. Change = (150-100)/100 × 100 = 50%.",
            "starter_code": "old = 100\nnew = 150\n# TODO print((new-old)*100/old)",
            "hints": "(150-100)/100 × 100 = 50%",
            "expected_output": "50",
        },
        quiz={
            "question": "Percentage change base is?",
            "options": ["old/original value", "new value", "average", "difference"],
            "correct": 0,
            "explanation": "Percentage change always relative to original value.",
        },
        key_takeaways=[
            "(new-old)/old × 100",
            "increase if positive",
            "decrease if negative",
        ],
        next_steps="Learn discount.",
    ),
    _lesson(
        lesson_id="apt-l02-14",
        theory=(
            "Discount: selling price = marked price - discount. Discount% = (Discount / marked price) × 100."
        ),
        analogy=(
            "Discount reduces marked price to selling price — like a sale tag.",
        ),
        sections=[
            {
                "heading": "Discount",
                "body": "MP=100, discount=20; SP = 100-20 = 80; discount% = 20/100 × 100 = 20%.",
            },
        ],
        code_example=_code(
            "mp = 100\ndisc = 20\nprint(mp - disc)"
        ),
        common_mistakes=[
            {"mistake": "Forgetting discount%", "fix": "Discount% = discount/MP × 100."},
        ],
        exercise={
            "description": "MP = 200, discount = 50. Find SP.",
            "starter_code": "mp = 200\ndisc = 50\n# TODO print(mp - disc)",
            "hints": "sp = 200 - 50 = 150",
            "expected_output": "150",
        },
        quiz={
            "question": "Selling Price =?",
            "options": ["marked price - discount", "marked price + discount", "marked price × discount", "nothing"],
            "correct": 0,
            "explanation": "SP = MP - discount amount.",
        },
        key_takeaways=[
            "SP = MP - Discount",
            "Discount% = Discount/MP × 100",
            "discount rule",
        ],
        next_steps="Learn profit-loss-advanced.",
    ),
    _lesson(
        lesson_id="apt-l02-14",
        theory=(
            "Profit% on Selling Price: profit% = profit/SP × 100 (when profit given on SP). "
            "Some problems state profit as % of selling price, not cost."
        ),
        analogy=(
            "Some stores quote profit as % of selling price, not cost.",
        ),
        sections=[
            {
                "heading": "Profit% on SP",
                "body": "SP=120, profit=20. profit% on SP = 20/120 × 100 = 16.67%.",
            },
        ],
        code_example=_code(
            "sp = 120\nprofit = 20\nprint(profit / sp * 100)"
        ),
        common_mistakes=[
            {"mistake": "Using CP as base", "fix": "When profit% given on SP, divide by SP."},
        ],
        exercise={
            "description": "SP = 200, profit = 40. profit% on SP =?",
            "starter_code": "sp = 200\nprofit = 40\n# TODO print(profit / sp * 100)",
            "hints": "profit_pct = 40 / 200 × 100 = 20.0",
            "expected_output": "20.0",
        },
        quiz={
            "question": "Profit% on SP base is?",
            "options": ["selling price", "cost price", "marked price", "nothing"],
            "correct": 0,
            "explanation": "When stated on SP, divide profit by SP.",
        },
        key_takeaways=[
            "profit% on SP = profit/SP × 100",
            "different base than CP",
            "profit% on SP rule",
        ],
        next_steps="Learn loss%.",
    ),
    _lesson(
        lesson_id="apt-l02-14",
        theory=(
            "Loss% = loss / CP × 100. Loss occurs when SP < CP."
        ),
        analogy=(
            "Loss is selling below cost price — you sold for less than you paid."
        ),
        sections=[
            {
                "heading": "Loss%",
                "body": "CP=100, SP=80. Loss = 20. Loss% = 20/100 × 100 = 20%.",
            },
        ],
        code_example=_code(
            "cp = 100\nsp = 80\nloss = cp - sp\nprint(loss / cp * 100)"
        ),
        common_mistakes=[
            {"mistake": "Using SP as base", "fix": "Loss% always uses CP as base."},
        ],
        exercise={
            "description": "CP = 200, SP = 150. Loss% =?",
            "starter_code": "cp = 200\nsp = 150\n# TODO loss = cp - sp\n# TODO print(loss / cp * 100)",
            "hints": "loss = 50, loss% = 50 / 200 × 100 = 25.0",
            "expected_output": "25.0",
        },
        quiz={
            "question": "Loss% denominator is?",
            "options": ["CP (cost price)", "SP (selling price)", "MP (marked price)", "nothing"],
            "correct": 0,
            "explanation": "Loss% = loss/CP × 100.",
        },
        key_takeaways=[
            "loss = CP - SP",
            "loss% = loss/CP × 100",
            "loss rule",
        ],
        next_steps="Learn marked price.",
    ),
    _lesson(
        lesson_id="apt-l02-15",
        theory=(
            "Marked price = CP + markup. Markup% = markup/CP × 100. Discount given on MP."
        ),
        analogy=(
            "Marked price is the labeled price before discount.",
        ),
        sections=[
            {
                "heading": "Marked price",
                "body": "CP=100, markup=50%. MP = 100 + 50 = 150.",
            },
        ],
        code_example=_code(
            "cp = 100\nmarkup = 50\nprint(cp + cp*markup/100)"
        ),
        common_mistakes=[
            {"mistake": "Confusing markup with discount", "fix": "Markup added to CP; discount subtracted from MP."},
        ],
        exercise={
            "description": "CP = 200, markup = 25%. MP =?",
            "starter_code": "cp = 200\nmarkup = 25\n# TODO print(cp + cp*markup/100)",
            "hints": "cp + cp*markup/100 = 200 + 50 = 250",
            "expected_output": "250",
        },
        quiz={
            "question": "Marked Price =?",
            "options": ["CP + markup", "CP - markup", "SP + Discount", "nothing"],
            "correct": 0,
            "explanation": "MP = CP + markup amount.",
        },
        key_takeaways=[
            "MP = CP + Markup",
            "markup% = markup/CP × 100",
            "markup rule",
        ],
        next_steps="Learn CI half-yearly.",
    ),
    _lesson(
        lesson_id="apt-l02-15",
        theory=(
            "Compound Interest compounded half-yearly: rate/2, time×2. A = P(1+R/200)^(2T). "
            "Compounding more frequently increases effective rate."
        ),
        analogy=(
            "Compounding more frequently is like a snowball that rolls faster — interest earns interest sooner."
        ),
        sections=[
            {
                "heading": "CI half-yearly",
                "body": "P=1000, R=10%, T=1 year half-yearly: A = 1000(1+5/100)^2 = 1102.5.",
            },
        ],
        code_example=_code(
            "P = 1000\nR = 10\nT = 1\nA = P * (1 + R/200) ** 2\nprint(A)"
        ),
        common_mistakes=[
            {"mistake": "Using annual rate for half-yearly", "fix": "Divide rate by 2, multiply time by 2."},
        ],
        exercise={
            "description": "P = 1000, R = 10%, T = 1 half-yearly. A =?",
            "starter_code": "P = 1000\nR = 10\nT = 1\n# TODO A = P * (1 + R/200) ** 2\n# TODO print(A)",
            "hints": "A = 1000 * (1.05) ** 2 = 1102.5",
            "expected_output": "1102.5",
        },
        quiz={
            "question": "Half-yearly CI rate =?",
            "options": ["R/2", "R", "2R", "R/4"],
            "correct": 0,
            "explanation": "Rate divided by 2, time multiplied by 2.",
        },
        key_takeaways=[
            "R/2",
            "T×2",
            "A = P(1 + R/200)^(2T)",
        ],
        next_steps="Learn CI quarterly.",
    ),
    _lesson(
        lesson_id="apt-l02-16",
        theory=(
            "Compound Interest compounded quarterly: rate/4, time×4. A = P(1+R/400)^(4T). "
            "Quarterly compounding grows faster than half-yearly."
        ),
        analogy=(
            "Quarterly compounding is like a snowball that rolls faster — interest earns interest sooner."
        ),
        sections=[
            {
                "heading": "CI quarterly",
                "body": "P=1000, R=10%, T=1: A = 1000(1+2.5/100)^4 ≈ 1103.8.",
            },
        ],
        code_example=_code(
            "P = 1000\nR = 10\nT = 1\nA = P * (1 + R/400) ** 4\nprint(A)"
        ),
        common_mistakes=[
            {"mistake": "Using annual rate for quarterly", "fix": "Divide rate by 4, multiply time by 4."},
        ],
        exercise={
            "description": "P = 1000, R = 10%, T = 1 quarterly. A =?",
            "starter_code": "P = 1000\nR = 10\nT = 1\n# TODO A = P * (1 + R/400) ** 4\n# TODO print(A)",
            "hints": "A = 1000 * (1.025) ** 4 ≈ 1103.81",
            "expected_output": "1103.81",
        },
        quiz={
            "question": "Quarterly CI rate =?",
            "options": ["R/4", "R", "4R", "R/4"],
            "correct": 0,
            "explanation": "Rate divided by 4, time multiplied by 4.",
        },
        key_takeaways=[
            "R/4",
            "T×4",
            "A = P(1 + R/400)^(4T)",
        ],
        next_steps="Learn population growth.",
    ),
    _lesson(
        lesson_id="apt-l02-16",
        theory=(
            "Population growth: P_after = P_before(1 + R/100)^T where R = growth rate, T = years. "
            "Population grows like compound interest."
        ),
        analogy=(
            "Population grows like compound interest — each year's growth builds on the previous total."
        ),
        sections=[
            {
                "heading": "Population growth",
                "body": "P=10000, R=5%, T=2: P = 10000(1.05)^2 = 11025.",
            },
        ],
        code_example=_code(
            "P = 10000\nR = 5\nT = 2\nA = P * (1 + R/100) ** 2\nprint(A)"
        ),
        common_mistakes=[
            {"mistake": "Using simple interest for population", "fix": "Population compounds like CI."},
        ],
        exercise={
            "description": "P = 10000, R = 5%, T = 2. P =?",
            "starter_code": "P = 10000\nR = 5\nT = 2\n# TODO A = P * (1 + R/100) ** 2\n# TODO print(A)",
            "hints": "A = 10000 * (1.05) ** 2 = 11025",
            "expected_output": "11025",
        },
        quiz={
            "question": "Population growth formula?",
            "options": ["P(1+R/100)^T", "P(1+R/100)", "P×R×T", "nothing"],
            "correct": 0,
            "explanation": "Population compounds like compound interest.",
        },
        key_takeaways=[
            "P(1+R/100)^T",
            "compounds like CI",
            "population rule",
        ],
        next_steps="Learn depreciation.",
    ),
    _lesson(
        lesson_id="apt-l02-16",
        theory=(
            "Depreciation: value after T years = P(1 - R/100)^T where R = depreciation rate. "
            "Asset value decreases like negative compound interest."
        ),
        analogy=(
            "Depreciation is like compound interest in reverse — value shrinks over time."
        ),
        sections=[
            {
                "heading": "Depreciation",
                "body": "P=10000, R=10%, T=2: V = 10000(0.9)^2 = 8100.",
            },
        ],
        code_example=_code(
            "P = 10000\nR = 10\nT = 2\nV = P * (1 - R/100) ** 2\nprint(V)"
        ),
        common_mistakes=[
            {"mistake": "Using CI formula for depreciation", "fix": "Depreciation uses (1 - R/100), not (1 + R/100)."},
        ],
        exercise={
            "description": "P = 10000, R = 10%, T = 2. V =?",
            "starter_code": "P = 10000\nR = 10\nT = 2\n# TODO V = P * (1 - R/100) ** 2\n# TODO print(V)",
            "hints": "V = 10000 * (0.9) ** 2 = 8100",
            "expected_output": "8100",
        },
        quiz={
            "question": "Depreciation factor =?",
            "options": ["(1 - R/100)", "(1 + R/100)", "R/100", "nothing"],
            "correct": 0,
            "explanation": "Depreciation uses (1 - R/100).",
        },
        key_takeaways=[
            "(1 - R/100)",
            "decreases like negative CI",
            "depreciation rule",
        ],
        next_steps="Learn True Discount.",
    ),
    _lesson(
        lesson_id="apt-l02-17",
        theory=(
            "True Discount: TD = Amount - Present Worth. PW = Amount / (1 + R×T/100). "
            "TD is interest on present worth."
        ),
        analogy=(
            "TD is interest on present worth.",
        ),
        sections=[
            {
                "heading": "True Discount",
                "body": "Amount=110, R=10%, T=1: PW = 110/1.1 = 100; TD = 110-100 = 10.",
            },
        ],
        code_example=_code(
            "A = 110\nR = 10\nT = 1\nPW = A / (1 + R*T/100)\nTD = A - PW\nprint(TD)"
        ),
        common_mistakes=[
            {"mistake": "Confusing TD with Banker's Discount", "fix": "TD = interest on PW; BD = interest on Amount."},
        ],
        exercise={
            "description": "A=110, R=10%, T=1. Find TD.",
            "starter_code": "A = 110\nR = 10\nT = 1\n# TODO PW = A / (1 + R*T/100)\n# TODO TD = A - PW\n# TODO print(TD)",
            "hints": "PW = 110 / 1.1 = 100\nTD = 110 - 100 = 10",
            "expected_output": "10",
        },
        quiz={
            "question": "TD =?",
            "options": ["Amount - PW", "PW - Amount", "Amount × PW", "nothing"],
            "correct": 0,
            "explanation": "TD = Amount - Present Worth.",
        },
        key_takeaways=[
            "TD = A - PW",
            "PW = A/(1+RT/100)",
            "TD rule",
        ],
        next_steps="Learn Banker's Discount.",
    ),
    _lesson(
        lesson_id="apt-l02-18",
        theory=(
            "Banker's Discount: BD = Interest on Amount = A×R×T/100. BD > TD always."
        ),
        analogy=(
            "BD is interest on face value (Amount)."
        ),
        sections=[
            {
                "heading": "Banker's Discount",
                "body": "A=110, R=10%, T=1: BD = 110×10×1/100 = 11.",
            },
        ],
        code_example=_code(
            "A = 110\nR = 10\nT = 1\nBD = A * R * T / 100\nprint(BD)"
        ),
        common_mistakes=[
            {"mistake": "Confusing BD with TD", "fix": "BD = interest on Amount; TD = interest on PW."},
        ],
        exercise={
            "description": "A=110, R=10%, T=1. BD =?",
            "starter_code": "A = 110\nR = 10\nT = 1\n# TODO BD = A * R * T / 100\n# TODO print(BD)",
            "hints": "BD = 110 * 10 * 1 / 100 = 11",
            "expected_output": "11",
        },
        quiz={
            "question": "BD =?",
            "options": ["interest on Amount", "interest on PW", "Amount - PW", "nothing"],
            "correct": 0,
            "explanation": "BD = interest on Amount (face value).",
        },
        key_takeaways=[
            "BD = A×R×T/100",
            "BD > TD always",
            "BD rule",
        ],
        next_steps="Aptitude batch complete.",
    ),
]))