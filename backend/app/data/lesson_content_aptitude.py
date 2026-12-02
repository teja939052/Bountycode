"""Hand-crafted lesson content for Quantitative Aptitude.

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


HAND_CRAFTED_APTITUDE_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_APTITUDE_LESSONS.update(dict([

    # =========================================================================
    # PERCENTAGES (lessons 1-10)
    # =========================================================================
    _lesson(
        lesson_id="apt-l01-01",
        theory=(
            "Percent means per hundred. x% of y = (x/100) × y. To convert a fraction to percent, "
            "multiply by 100."
        ),
        analogy=(
            "Percent is like slicing a pizza into 100 equal pieces — x% means x of those pieces."
        ),
        sections=[
            {
                "heading": "Basic percentage",
                "body": "x% of y = (x/100) × y\nExample: 20% of 50 = (20/100) × 50 = 10",
            },
        ],
        code_example=_code(
            'x = 20\ny = 50\nresult = (x / 100) * y\nprint(result)  # 10.0'
        ),
        common_mistakes=[
            {"mistake": "Forgetting to divide by 100", "fix": "Always divide by 100 when computing x% of y."},
        ],
        exercise={
            "description": "Compute 15% of 200.",
            "starter_code": 'x = 15\ny = 200\n# TODO result = (x / 100) * y\n# TODO print(result)',
            "hints": "result = (15 / 100) * 200\nprint(result)",
            "expected_output": "30.0",
        },
        quiz={
            "question": "25% of 80 =?",
            "options": ["20", "25", "30", "40"],
            "correct": 0,
            "explanation": "(25/100) × 80 = 20.",
        },
        key_takeaways=[
            "Percent means per hundred",
            "x% of y = (x/100) × y",
            "Convert fraction to percent by multiplying by 100",
        ],
        next_steps="Learn percentage increase/decrease.",
    ),
    _lesson(
        lesson_id="apt-l01-02",
        theory=(
            "Percentage increase = (new value - original value) / original value × 100. "
            "Percentage decrease = (original value - new value) / original value × 100."
        ),
        analogy=(
            "Percentage change measures how much something grew or shrank relative to where it started.",
        ),
        sections=[
            {
                "heading": "Percentage change",
                "body": "% change = (new - original) / original × 100\nExample: 100 → 120: (120-100)/100 × 100 = 20% increase",
            },
        ],
        code_example=_code(
            'original = 100\nnew = 120\npct_change = (new - original) / original * 100\nprint(pct_change)  # 20.0'
        ),
        common_mistakes=[
            {"mistake": "Using new value as denominator", "fix": "Always divide by original value."},
        ],
        exercise={
            "description": "Price went from 200 to 250. Find percentage increase.",
            "starter_code": 'original = 200\nnew = 250\n# TODO pct_change = (new - original) / original * 100\n# TODO print(pct_change)',
            "hints": "pct_change = (250 - 200) / 200 * 100\nprint(pct_change)",
            "expected_output": "25.0",
        },
        quiz={
            "question": "Item cost 80, now costs 100. % increase?",
            "options": ["20%", "25%", "30%", "40%"],
            "correct": 1,
            "explanation": "(100-80)/80 × 100 = 25%."},
        key_takeaways=[
            "Change = new - original",
            "Divide by original (not new)",
            "Multiply by 100 for percent",
        ],
        next_steps="Learn profit and loss.",
    ),
    _lesson(
        lesson_id="apt-l01-03",
        theory=(
            "Profit = Selling Price - Cost Price. Loss = Cost Price - Selling Price. "
            "Profit% = (Profit / Cost Price) × 100. Loss% = (Loss / Cost Price) × 100."
        ),
        analogy=(
            "Profit is what you earn above what you paid. Loss is what you lose below what you paid.",
        ),
        sections=[
            {
                "heading": "Profit and loss",
                "body": "Profit = SP - CP\nLoss = CP - SP\nProfit% = (Profit / CP) × 100\nLoss% = (Loss / CP) × 100",
            },
        ],
        code_example=_code(
            'cp = 100\nsp = 120\nprofit = sp - cp\nprofit_pct = profit / cp * 100\nprint(profit_pct)  # 20.0'
        ),
        common_mistakes=[
            {"mistake": "Using SP as denominator", "fix": "Profit% and Loss% always use CP as base."},
        ],
        exercise={
            "description": "CP = 200, SP = 250. Find profit%.",
            "starter_code": 'cp = 200\nsp = 250\n# TODO profit = sp - cp\n# TODO profit_pct = profit / cp * 100\n# TODO print(profit_pct)',
            "hints": "profit = 250 - 200 = 50\nprofit_pct = 50 / 200 * 100\nprint(profit_pct)",
            "expected_output": "25.0",
        },
        quiz={
            "question": "Profit% denominator is?",
            "options": ["CP (cost price)", "SP (selling price)", "MP (marked price)", "none"],
            "correct": 0,
            "explanation": "Profit% = profit / CP × 100.",
        },
        key_takeaways=[
            "Profit = SP - CP",
            "Loss = CP - SP",
            "Profit% and Loss% use CP as denominator",
        ],
        next_steps="Learn simple interest.",
    ),
    _lesson(
        lesson_id="apt-l01-04",
        theory=(
            "Simple Interest SI = (P × R × T) / 100 where P = principal, R = rate, T = time. "
            "Amount = P + SI."
        ),
        analogy=(
            "Simple interest is like rent on money — you pay a fixed percentage of the principal "
            "for each time period.",
        ),
        sections=[
            {
                "heading": "Simple interest",
                "body": "SI = (P × R × T) / 100\nAmount = P + SI\nExample: P=1000, R=10%, T=2 → SI = 200, Amount = 1200",
            },
        ],
        code_example=_code(
            'P = 1000\nR = 10\nT = 2\nsi = (P * R * T) / 100\nprint(si)  # 200.0'
        ),
        common_mistakes=[
            {"mistake": "Forgetting to divide by 100", "fix": "Always divide by 100 in SI formula."},
        ],
        exercise={
            "description": "P = 5000, R = 8%, T = 3. Find SI.",
            "starter_code": 'P = 5000\nR = 8\nT = 3\n# TODO si = (P * R * T) / 100\n# TODO print(si)',
            "hints": "si = (5000 * 8 * 3) / 100\nprint(si)",
            "expected_output": "1200.0",
        },
        quiz={
            "question": "SI formula denominator is?",
            "options": ["100", "1000", "R", "P"],
            "correct": 0,
            "explanation": "SI = (P × R × T) / 100.",
        },
        key_takeaways=[
            "SI = (P × R × T) / 100",
            "Amount = P + SI",
            "Simple interest doesn't compound",
        ],
        next_steps="Learn compound interest.",
    ),
    _lesson(
        lesson_id="apt-l01-05",
        theory=(
            "Compound Interest CI = P(1 + R/100)^T - P. Amount = P(1 + R/100)^T. "
            "CI earns interest on interest, so it grows faster than SI."
        ),
        analogy=(
            "Compound interest is like a snowball — interest earns interest, growing faster over time.",
        ),
        sections=[
            {
                "heading": "Compound interest",
                "body": "A = P(1 + R/100)^T\nCI = A - P\nExample: P=1000, R=10%, T=2 → A = 1210, CI = 210",
            },
        ],
        code_example=_code(
            'P = 1000\nR = 10\nT = 2\nA = P * (1 + R/100) ** T\nci = A - P\nprint(A)   # 1210.0\nprint(ci)  # 210.0'
        ),
        common_mistakes=[
            {"mistake": "Using SI formula for CI", "fix": "CI compounds: (1 + R/100)^T, not (1 + R×T/100)."},
        ],
        exercise={
            "description": "P = 1000, R = 10%, T = 2. Find CI.",
            "starter_code": 'P = 1000\nR = 10\nT = 2\n# TODO A = P * (1 + R/100) ** T\n# TODO ci = A - P\n# TODO print(ci)',
            "hints": "A = 1000 * (1 + 10/100) ** 2 = 1210\nci = 1210 - 1000 = 210\nprint(ci)",
            "expected_output": "210.0",
        },
        quiz={
            "question": "CI formula is?",
            "options": ["P(1 + R/100)^T - P", "P × R × T / 100", "P + R + T", "none"],
            "correct": 0,
            "explanation": "CI = P(1 + R/100)^T - P.",
        },
        key_takeaways=[
            "CI = P(1 + R/100)^T - P",
            "Interest earns interest",
            "Grows faster than SI",
        ],
        next_steps="Learn ratios and proportions.",
    ),
    _lesson(
        lesson_id="apt-l01-06",
        theory=(
            "Ratio a:b = a/b. Two ratios are in proportion if a:b = c:d, which means a/b = c/d, "
            "or equivalently a×d = b×c (cross-product)."
        ),
        analogy=(
            "A ratio compares two quantities like a fraction. Proportion says two ratios are equal.",
        ),
        sections=[
            {
                "heading": "Ratio and proportion",
                "body": "a:b = a/b\na:b = c:d means a/b = c/d\nCross-product: a×d = b×c",
            },
        ],
        code_example=_code(
            'a = 2\nb = 3\nc = 4\nd = 6\nprint(a * d == b * c)  # True (2*6 = 3*4 = 12)'
        ),
        common_mistakes=[
            {"mistake": "Cross-multiplying wrong terms", "fix": "a×d = b×c (outer = inner)."},
        ],
        exercise={
            "description": "Check if 3:4 = 6:8 using cross-product.",
            "starter_code": 'a = 3\nb = 4\nc = 6\nd = 8\n# TODO result = (a * d == b * c)\n# TODO print(result)',
            "hints": "a*d = 3*8 = 24\nb*c = 4*6 = 24\n24 == 24 is True",
            "expected_output": "True",
        },
        quiz={
            "question": "a:b = c:d means?",
            "options": ["a/b = c/d", "a+b = c/d", "a×b = c×d", "none"],
            "correct": 0,
            "explanation": "a:b = c:d means a/b = c/d, equivalently a×d = b×c.",
        },
        key_takeaways=[
            "a:b = a/b",
            "a:b = c:d means a/b = c/d",
            "Cross-product: a×d = b×c",
        ],
        next_steps="Learn mixtures and alligation.",
    ),
    _lesson(
        lesson_id="apt-l01-07",
        theory=(
            "Alligation finds the ratio in which two ingredients at different prices must be mixed "
            "to get a mixture at a given mean price. Cheaper: c, Dearer: d, Mean: m. "
            "Ratio = (d - m) : (m - c)."
        ),
        analogy=(
            "Alligation is like mixing two grades of coffee to get a target price — "
            "the ratio depends on how far each price is from the mean.",
        ),
        sections=[
            {
                "heading": "Alligation rule",
                "body": "Cheaper: c, Dearer: d, Mean: m\nRatio = (d - m) : (m - c)",
            },
        ],
        code_example=_code(
            'c = 10\nd = 20\nm = 15\nratio = (d - m, m - c)\nprint(ratio)  # (5, 5) = 1:1'
        ),
        common_mistakes=[
            {"mistake": "Swapping ratio terms", "fix": "Ratio = (dearer - mean) : (mean - cheaper)."},
        ],
        exercise={
            "description": "c = 10, d = 20, m = 15. Find ratio.",
            "starter_code": 'c = 10\nd = 20\nm = 15\n# TODO ratio = (d - m, m - c)\n# TODO print(ratio)',
            "hints": "ratio = (20 - 15, 15 - 10) = (5, 5) = 1:1",
            "expected_output": "(5, 5)",
        },
        quiz={
            "question": "Alligation ratio =?",
            "options": ["(d-m):(m-c)", "(m-c):(d-m)", "(c-m):(d-m)", "none"],
            "correct": 0,
            "explanation": "Ratio = (dearer - mean) : (mean - cheaper).",
        },
        key_takeaways=[
            "Ratio = (d-m):(m-c)",
            "Dearer price minus mean, mean minus cheaper",
            "Alligation finds mixing ratio",
        ],
        next_steps="Learn partnerships.",
    ),
    _lesson(
        lesson_id="apt-l01-08",
        theory=(
            "Partnership: profit share is proportional to (investment × time). "
            "If A invests I₁ for T₁ and B invests I₂ for T₂, profit ratio = (I₁×T₁) : (I₂×T₂)."
        ),
        analogy=(
            "Partnership profit is like splitting a pizza based on how much and how long "
            "each person contributed.",
        ),
        sections=[
            {
                "heading": "Partnership",
                "body": "A invests I₁ for T₁, B invests I₂ for T₂\nProfit ratio = (I₁×T₁) : (I₂×T₂)",
            },
        ],
        code_example=_code(
            'a_inv = 1000\na_time = 6\nb_inv = 2000\nb_time = 3\nprint(a_inv * a_time, b_inv * b_time)  # 6000, 6000 = 1:1'
        ),
        common_mistakes=[
            {"mistake": "Forgetting time factor", "fix": "Multiply investment by time period."},
        ],
        exercise={
            "description": "A: 1000×6, B: 2000×3. Find profit ratio.",
            "starter_code": 'a_inv = 1000\na_time = 6\nb_inv = 2000\nb_time = 3\n# TODO ratio = (a_inv * a_time, b_inv * b_time)\n# TODO print(ratio)',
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
            "Profit ratio = (I₁×T₁) : (I₂×T₂)",
            "Both investment and time matter",
            "Partnership rule",
        ],
        next_steps="Learn averages.",
    ),
    _lesson(
        lesson_id="apt-l01-08b",
        theory=(
            "Average = sum of values / count of values. Weighted average = Σ(w×x) / Σw "
            "where w = weights and x = values."
        ),
        analogy=(
            "Average is the balancing point of values — like a see-saw at equilibrium.",
        ),
        sections=[
            {
                "heading": "Average",
                "body": "Average = sum / count\nExample: avg of {2, 4, 6} = 12/3 = 4",
            },
        ],
        code_example=_code(
            'arr = [2, 4, 6]\navg = sum(arr) / len(arr)\nprint(avg)  # 4.0'
        ),
        common_mistakes=[
            {"mistake": "Integer division truncates", "fix": "Use float for precise average."},
        ],
        exercise={
            "description": "Find average of {3, 7, 5}.",
            "starter_code": 'arr = [3, 7, 5]\n# TODO avg = sum(arr) / len(arr)\n# TODO print(avg)',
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
            "Average = sum / count",
            "Balancing point of values",
            "Use float for precision",
        ],
        next_steps="Learn percentage change.",
    ),
    _lesson(
        lesson_id="apt-l01-09",
        theory=(
            "Percentage change = (new - old) / old × 100. Positive = increase, negative = decrease.",
        ),
        analogy=(
            "Percentage change measures how much something changed relative to where it started.",
        ),
        sections=[
            {
                "heading": "Percentage change",
                "body": "pct_change = (new - old) / old × 100\nExample: 100 → 150: (150-100)/100 × 100 = 50% increase",
            },
        ],
        code_example=_code(
            'old = 100\nnew = 150\npct = (new - old) / old * 100\nprint(pct)  # 50.0'
        ),
        common_mistakes=[
            {"mistake": "Using new as base", "fix": "Always divide by old/original value."},
        ],
        exercise={
            "description": "Price went from 200 to 250. Find % increase.",
            "starter_code": 'old = 200\nnew = 250\n# TODO pct = (new - old) / old * 100\n# TODO print(pct)',
            "hints": "pct = (250 - 200) / 200 * 100 = 25.0\nprint(pct)",
            "expected_output": "25.0",
        },
        quiz={
            "question": "Percentage change base is?",
            "options": ["old/original value", "new value", "average", "difference"],
            "correct": 0,
            "explanation": "Percentage change always relative to original value.",
        },
        key_takeaways=[
            "(new-old)/old × 100",
            "Positive = increase",
            "Negative = decrease",
        ],
        next_steps="Learn discount.",
    ),
    _lesson(
        lesson_id="apt-l01-10",
        theory=(
            "Discount: Selling Price = Marked Price - Discount. "
            "Discount% = (Discount / Marked Price) × 100.",
        ),
        analogy=(
            "Discount reduces the marked price to the selling price — like a sale tag.",
        ),
        sections=[
            {
                "heading": "Discount",
                "body": "SP = MP - Discount\nDiscount% = (Discount / MP) × 100",
            },
        ],
        code_example=_code(
            'mp = 100\ndisc = 20\nsp = mp - disc\ndisc_pct = disc / mp * 100\nprint(sp)   # 80\nprint(disc_pct)  # 20.0'
        ),
        common_mistakes=[
            {"mistake": "Using SP as denominator", "fix": "Discount% uses MP as base."},
        ],
        exercise={
            "description": "MP = 200, discount = 50. Find SP and discount%.",
            "starter_code": 'mp = 200\ndisc = 50\n# TODO sp = mp - disc\n# TODO disc_pct = disc / mp * 100\n# TODO print(sp, disc_pct)',
            "hints": "sp = 200 - 50 = 150\ndisc_pct = 50 / 200 * 100 = 25.0",
            "expected_output": "150 25.0",
        },
        quiz={
            "question": "Selling Price =?",
            "options": ["MP - Discount", "MP + Discount", "MP × Discount", "none"],
            "correct": 0,
            "explanation": "SP = MP - discount amount.",
        },
        key_takeaways=[
            "SP = MP - Discount",
            "Discount% = Discount/MP × 100",
            "Discount rule",
        ],
        next_steps="Learn profit-loss-advanced.",
    ),
    _lesson(
        lesson_id="apt-l01-10",
        theory=(
            "Profit% on Selling Price: profit% = profit/SP × 100 (when profit given on SP). "
            "Some problems state profit as % of SP, not CP."
        ),
        analogy=(
            "Some stores quote profit as a percentage of the selling price, not cost.",
        ),
        sections=[
            {
                "heading": "Profit% on SP",
                "body": "SP = 120, profit = 20. Profit% on SP = 20/120 × 100 = 16.67%.",
            },
        ],
        code_example=_code(
            'sp = 120\nprofit = 20\nprofit_pct = profit / sp * 100\nprint(profit_pct)  # 16.666...'
        ),
        common_mistakes=[
            {"mistake": "Using CP as base", "fix": "When profit% given on SP, divide by SP."},
        ],
        exercise={
            "description": "SP = 200, profit = 40. Find profit% on SP.",
            "starter_code": 'sp = 200\nprofit = 40\n# TODO profit_pct = profit / sp * 100\n# TODO print(profit_pct)',
            "hints": "profit_pct = 40 / 200 * 100 = 20.0\nprint(profit_pct)",
            "expected_output": "20.0",
        },
        quiz={
            "question": "Profit% on SP base is?",
            "options": ["selling price", "cost price", "marked price", "none"],
            "correct": 0,
            "explanation": "When stated on SP, divide profit by SP.",
        },
        key_takeaways=[
            "profit% on SP = profit/SP × 100",
            "Different base than CP",
            "Profit% on SP rule",
        ],
        next_steps="Learn loss%.",
    ),
    _lesson(
        lesson_id="apt-l01-11",
        theory=(
            "Loss% = loss / CP × 100. Loss occurs when SP < CP.",
        ),
        analogy=(
            "Loss is selling below cost price — you sold for less than you paid.",
        ),
        sections=[
            {
                "heading": "Loss%",
                "body": "CP = 100, SP = 80. Loss = 20. Loss% = 20/100 × 100 = 20%.",
            },
        ],
        code_example=_code(
            'cp = 100\nsp = 80\nloss = cp - sp\nloss_pct = loss / cp * 100\nprint(loss_pct)  # 20.0'
        ),
        common_mistakes=[
            {"mistake": "Using SP as base", "fix": "Loss% always uses CP as base."},
        ],
        exercise={
            "description": "CP = 200, SP = 150. Find loss%.",
            "starter_code": 'cp = 200\nsp = 150\n# TODO loss = cp - sp\n# TODO loss_pct = loss / cp * 100\n# TODO print(loss_pct)',
            "hints": "loss = 200 - 150 = 50\nloss_pct = 50 / 200 * 100 = 25.0\nprint(loss_pct)",
            "expected_output": "25.0",
        },
        quiz={
            "question": "Loss% denominator is?",
            "options": ["CP (cost price)", "SP (selling price)", "MP (marked price)", "none"],
            "correct": 0,
            "explanation": "Loss% = loss/CP × 100.",
        },
        key_takeaways=[
            "loss = CP - SP",
            "loss% = loss/CP × 100",
            "Loss rule",
        ],
        next_steps="Learn marked price.",
    ),
    _lesson(
        lesson_id="apt-l01-12",
        theory=(
            "Marked Price = CP + Markup. Markup% = Markup/CP × 100. Discount given on MP.",
        ),
        analogy=(
            "Marked price is the labeled price before any discount — like a price tag.",
        ),
        sections=[
            {
                "heading": "Marked price",
                "body": "CP = 100, markup = 50%. MP = 100 + 50 = 150.",
            },
        ],
        code_example=_code(
            'cp = 100\nmarkup = 50\nmp = cp + cp * markup / 100\nprint(mp)  # 150'
        ),
        common_mistakes=[
            {"mistake": "Confusing markup with discount", "fix": "Markup added to CP; discount subtracted from MP."},
        ],
        exercise={
            "description": "CP = 200, markup = 25%. Find MP.",
            "starter_code": 'cp = 200\nmarkup = 25\n# TODO mp = cp + cp * markup / 100\n# TODO print(mp)',
            "hints": "mp = 200 + 200 * 25 / 100 = 250\nprint(mp)",
            "expected_output": "250",
        },
        quiz={
            "question": "Marked Price =?",
            "options": ["CP + markup", "CP - markup", "SP + Discount", "none"],
            "correct": 0,
            "explanation": "MP = CP + markup amount.",
        },
        key_takeaways=[
            "MP = CP + Markup",
            "Markup% = Markup/CP × 100",
            "Markup rule",
        ],
        next_steps="Learn CI quarterly.",
    ),
    _lesson(
        lesson_id="apt-l01-13",
        theory=(
            "Compound Interest compounded half-yearly: rate/2, time×2. A = P(1 + R/200)^(2T). "
            "Compounding more frequently increases effective rate."
        ),
        analogy=(
            "Compounding more often is like a snowball that rolls faster — interest earns interest sooner."
        ),
        sections=[
            {
                "heading": "CI half-yearly",
                "body": "P=1000, R=10%, T=1 year half-yearly: A = 1000(1+5/100)^2 = 1102.5.",
            },
        ],
        code_example=_code(
            'P = 1000\nR = 10\nT = 1\nA = P * (1 + R/200) ** (2 * T)\nprint(A)  # 1102.5'
        ),
        common_mistakes=[
            {"mistake": "Using annual rate for half-yearly", "fix": "Divide rate by 2, multiply time by 2."},
        ],
        exercise={
            "description": "P = 1000, R = 10%, T = 1 half-yearly. Find A.",
            "starter_code": 'P = 1000\nR = 10\nT = 1\n# TODO A = P * (1 + R/200) ** (2 * T)\n# TODO print(A)',
            "hints": "A = 1000 * (1 + 10/200) ** 2 = 1102.5\nprint(A)",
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
        lesson_id="apt-l01-14",
        theory=(
            "Compound Interest compounded quarterly: rate/4, time×4. A = P(1 + R/400)^(4T). "
            "Quarterly compounding grows faster than half-yearly."
        ),
        analogy=(
            "Quarterly compounding is like a snowball that rolls even faster — more frequent compounding.",
        ),
        sections=[
            {
                "heading": "CI quarterly",
                "body": "P=1000, R=10%, T=1: A = 1000(1+2.5/100)^4 ≈ 1103.8.",
            },
        ],
        code_example=_code(
            'P = 1000\nR = 10\nT = 1\nA = P * (1 + R/400) ** (4 * T)\nprint(A)  # 1103.81...'
        ),
        common_mistakes=[
            {"mistake": "Using annual rate for quarterly", "fix": "Divide rate by 4, multiply time by 4."},
        ],
        exercise={
            "description": "P = 1000, R = 10%, T = 1 quarterly. Find A.",
            "starter_code": 'P = 1000\nR = 10\nT = 1\n# TODO A = P * (1 + R/400) ** (4 * T)\n# TODO print(A)',
            "hints": "A = 1000 * (1 + 10/400) ** 4 ≈ 1103.81\nprint(A)",
            "expected_output": "1103.812455...",
        },
        quiz={
            "question": "Quarterly CI rate =?",
            "options": ["R/4", "R", "4R", "R/2"],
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
        lesson_id="apt-l01-15",
        theory=(
            "Population Growth: P_after = P_before(1 + R/100)^T where R = growth rate, T = years. "
            "Population grows like compound interest."
        ),
        analogy=(
            "Population grows like compound interest — each year's growth builds on the previous total.",
        ),
        sections=[
            {
                "heading": "Population growth",
                "body": "P=10000, R=5%, T=2: P = 10000(1.05)^2 = 11025.",
            },
        ],
        code_example=_code(
            'P = 10000\nR = 5\nT = 2\nA = P * (1 + R/100) ** T\nprint(A)  # 11025.0'
        ),
        common_mistakes=[
            {"mistake": "Using simple interest for population", "fix": "Population compounds like CI."},
        ],
        exercise={
            "description": "P = 10000, R = 5%, T = 2. Find P.",
            "starter_code": 'P = 10000\nR = 5\nT = 2\n# TODO A = P * (1 + R/100) ** T\n# TODO print(A)',
            "hints": "A = 10000 * (1.05) ** 2 = 11025\nprint(A)",
            "expected_output": "11025.0",
        },
        quiz={
            "question": "Population growth formula =?",
            "options": ["P(1+R/100)^T", "P(1+R/100)", "P×R×T", "none"],
            "correct": 0,
            "explanation": "Population compounds like compound interest.",
        },
        key_takeaways=[
            "P(1+R/100)^T",
            "Compounds like CI",
            "Population rule",
        ],
        next_steps="Learn depreciation.",
    ),
    _lesson(
        lesson_id="apt-l01-16",
        theory=(
            "Depreciation: Value after T years = P(1 - R/100)^T where R = depreciation rate. "
            "Asset value decreases like negative compound interest."
        ),
        analogy=(
            "Depreciation is like compound interest in reverse — value shrinks over time.",
        ),
        sections=[
            {
                "heading": "Depreciation",
                "body": "P=10000, R=10%, T=2: V = 10000(0.9)^2 = 8100.",
            },
        ],
        code_example=_code(
            'P = 10000\nR = 10\nT = 2\nV = P * (1 - R/100) ** T\nprint(V)  # 8100.0'
        ),
        common_mistakes=[
            {"mistake": "Using CI formula for depreciation", "fix": "Depreciation uses (1 - R/100), not (1 + R/100)."},
        ],
        exercise={
            "description": "P = 10000, R = 10%, T = 2. Find V.",
            "starter_code": 'P = 10000\nR = 10\nT = 2\n# TODO V = P * (1 - R/100) ** T\n# TODO print(V)',
            "hints": "V = 10000 * (0.9) ** 2 = 8100\nprint(V)",
            "expected_output": "8100.0",
        },
        quiz={
            "question": "Depreciation factor =?",
            "options": ["(1 - R/100)", "(1 + R/100)", "R/100", "none"],
            "correct": 0,
            "explanation": "Depreciation uses (1 - rate/100).",
        },
        key_takeaways=[
            "(1 - R/100)",
            "Decreases like negative CI",
            "Depreciation rule",
        ],
        next_steps="Learn True Discount.",
    ),
    _lesson(
        lesson_id="apt-l01-17",
        theory=(
            "True Discount: TD = Amount - Present Worth. PW = Amount / (1 + R×T/100). "
            "TD is interest on Present Worth."
        ),
        analogy=(
            "True Discount is like interest earned on the present worth — the difference "
            "between what you'd pay now vs later.",
        ),
        sections=[
            {
                "heading": "True Discount",
                "body": "Amount=110, R=10%, T=1: PW = 110/1.1 = 100, TD = 110-100 = 10.",
            },
        ],
        code_example=_code(
            'A = 110\nR = 10\nT = 1\nPW = A / (1 + R*T/100)\nTD = A - PW\nprint(TD)  # 10.0'
        ),
        common_mistakes=[
            {"mistake": "Confusing TD with Banker's Discount", "fix": "TD = interest on PW; BD = interest on Amount."},
        ],
        exercise={
            "description": "A=110, R=10%, T=1. Find TD.",
            "starter_code": 'A = 110\nR = 10\nT = 1\n# TODO PW = A / (1 + R*T/100)\n# TODO TD = A - PW\n# TODO print(TD)',
            "hints": "PW = 110 / 1.1 = 100\nTD = 110 - 100 = 10\nprint(TD)",
            "expected_output": "10.0",
        },
        quiz={
            "question": "TD =?",
            "options": ["Amount - PW", "PW - Amount", "Amount × PW", "none"],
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
        lesson_id="apt-l01-18",
        theory=(
            "Banker's Discount: BD = Interest on Amount = A×R×T/100. BD > TD always."
        ),
        analogy=(
            "Banker's Discount is like simple interest on the face value — always larger than TD."
        ),
        sections=[
            {
                "heading": "Banker's Discount",
                "body": "A=110, R=10%, T=1: BD = 110×10×1/100 = 11.",
            },
        ],
        code_example=_code(
            'A = 110\nR = 10\nT = 1\nBD = A * R * T / 100\nprint(BD)  # 11.0'
        ),
        common_mistakes=[
            {"mistake": "Confusing BD with TD", "fix": "BD = interest on Amount; TD = interest on PW."},
        ],
        exercise={
            "description": "A=110, R=10%, T=1. Find BD.",
            "starter_code": 'A = 110\nR = 10\nT = 1\n# TODO BD = A * R * T / 100\n# TODO print(BD)',
            "hints": "BD = 110 * 10 * 1 / 100 = 11\nprint(BD)",
            "expected_output": "11.0",
        },
        quiz={
            "question": "BD =?",
            "options": ["Interest on Amount", "Interest on PW", "Amount - PW", "none"],
            "correct": 0,
            "explanation": "BD = simple interest on Amount (face value).",
        },
        key_takeaways=[
            "BD = A×R×T/100",
            "BD > TD always",
            "BD rule",
        ],
        next_steps="Aptitude batch complete.",
    ),
]))