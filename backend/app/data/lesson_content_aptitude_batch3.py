"""Hand-crafted lesson content for Quantitative Aptitude batch 3.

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
    # APTITUDE BATCH 3 (lessons 12-20)
    # =========================================================================
    _lesson(
        lesson_id="apt-l02-11",
        theory=(
            "Time and Work: work = rate × time. If A does work in n days, rate = 1/n per day. "
            "Combined rate = sum of individual rates."
        ),
        analogy=(
            "Work rate is like speed — work per day.",
        ),
        sections=[
            {
                "heading": "Time and Work",
                "body": "rate = 1/n per day. Combined rate = sum of individual rates.",
            },
        ],
        code_example=_code(
            "nA = 4\nnB = 6\ncombined_rate = 1/nA + 1/nB\ntime = 1 / combined_rate\nprint(time)  # 2.4"
        ),
        common_mistakes=[
            {"mistake": "Adding days instead of rates", "fix": "Add rates, not days."},
        ],
        exercise={
            "description": "A in 4 days, B in 6 days. Combined time?",
            "starter_code": "nA = 4\nnB = 6\n# TODO combined_rate = 1/nA + 1/nB\n# TODO time = 1 / combined_rate\n# TODO print(time)",
            "hints": "combined_rate = 1/4 + 1/6 = 5/12. time = 1/(5/12) = 12/5 = 2.4",
            "expected_output": "2.4",
        },
        quiz={
            "question": "Combined rate =?",
            "options": ["sum of individual rates", "sum of days", "average", "nothing"],
            "correct": 0,
            "explanation": "Rates add, days don't.",
        },
        key_takeaways=[
            "rate = 1/n",
            "combined rate = sum",
            "time = 1/combined rate",
        ],
        next_steps="Learn speed-distance.",
    ),
    _lesson(
        lesson_id="apt-l02-12",
        theory=(
            "Speed = Distance/Time. Distance = Speed × Time. Time = Distance/Speed."
        ),
        analogy=(
            "Speed is distance covered per unit time.",
        ),
        sections=[
            {
                "heading": "Speed distance",
                "body": "speed = distance/time; distance = speed*time.",
            },
        ],
        code_example=_code(
            "d = 100\nt = 5\nprint(d / t)  # 20"
        ),
        common_mistakes=[
            {"mistake": "Confusing formula", "fix": "distance = speed × time is the core."},
        ],
        exercise={
            "description": "d = 100, t = 5. Speed?",
            "starter_code": "d = 100\nt = 5\n# TODO print(d / t)",
            "hints": "speed = 100/5 = 20",
            "expected_output": "20",
        },
        quiz={
            "question": "Speed formula?",
            "options": ["distance/time", "distance*time", "distance/time²", "nothing"],
            "correct": 0,
            "explanation": "speed = distance ÷ time.",
        },
        key_takeaways=[
            "speed = distance/time",
            "distance = speed*time",
            "time = distance/speed",
        ],
        next_steps="Learn trains.",
    ),
    _lesson(
        lesson_id="apt-l02-13",
        theory=(
            "Trains: relative speed = sum (opposite directions) or difference (same direction)."
        ),
        analogy=(
            "Two trains: same direction subtract speeds; opposite add.",
        ),
        sections=[
            {
                "heading": "Train relative speed",
                "body": "rel = v1 + v2 (opposite); rel = |v1-v2| (same).",
            },
        ],
        code_example=_code(
            "v1 = 60\nv2 = 40\nprint(v1 + v2)\nprint(v1 - v2)"
        ),
        common_mistakes=[
            {"mistake": "Using wrong direction rule", "fix": "Same direction: subtract; opposite: add."},
        ],
        exercise={
            "description": "v1 = 60, v2 = 40 opposite: 60+40=100; same: 60-40=20.",
            "starter_code": "v1 = 60\nv2 = 40\n# TODO print(v1 + v2)\n# TODO print(v1 - v2)",
            "hints": "opposite: v1+v2. same: v1-v2",
            "expected_output": "100\n20",
        },
        quiz={
            "question": "Opposite directions relative speed?",
            "options": ["v1 + v2", "|v1-v2|", "v1*v2", "nothing"],
            "correct": 0,
            "explanation": "Trains coming toward each other add speeds.",
        },
        key_takeaways=[
            "same dir: |v1-v2|",
            "opposite dir: v1+v2",
            "relative speed",
        ],
        next_steps="Learn boats-streams.",
    ),
    _lesson(
        lesson_id="apt-l02-13",
        theory=(
            "Boats: downstream = boat+stream; upstream = boat-stream. Speed in still water = (d+u)/2."
        ),
        analogy=(
            "Boat with current goes faster; against current slower.",
        ),
        sections=[
            {
                "heading": "Boats streams",
                "body": "down = b+s; up = b-s; still = (d+u)/2.",
            },
        ],
        code_example=_code(
            "b = 10\ns = 2\nprint(b + s)\nprint(b - s)"
        ),
        common_mistakes=[
            {"mistake": "Mixing downstream/upstream", "fix": "downstream = boat+stream (faster)."},
        ],
        exercise={
            "description": "b = 10, s = 2. down = b+s = 12, up = b-s = 8.",
            "starter_code": "b = 10\ns = 2\n# TODO print(b + s)\n# TODO print(b - s)",
            "hints": "b+s = 12, b-s = 8",
            "expected_output": "12\n8",
        },
        quiz={
            "question": "Downstream speed?",
            "options": ["boat + stream", "boat - stream", "boat", "stream"],
            "correct": 0,
            "explanation": "Current helps downstream.",
        },
        key_takeaways=[
            "down = b+s",
            "up = b-s",
            "still = (down+up)/2",
        ],
        next_steps="Learn clocks.",
    ),
    _lesson(
        lesson_id="apt-l02-14",
        theory=(
            "Clocks: minute hand gains 55 min over hour hand per hour; angle = |30H - 11M/2|."
        ),
        analogy=(
            "Minute hand moves 12× faster than hour hand.",
        ),
        sections=[
            {
                "heading": "Clock angle",
                "body": "angle = |30*H - 11*M/2|.",
            },
        ],
        code_example=_code(
            "H = 3\nM = 0\nprint(abs(30*H - 11*M/2))  # 90"
        ),
        common_mistakes=[
            {"mistake": "Forgetting minute hand movement", "fix": "Include M/2 in hour hand position."},
        ],
        exercise={
            "description": "H = 3, M = 0. angle = |30*3 - 11*0/2| = 90.",
            "starter_code": "H = 3\nM = 0\n# TODO print(abs(30*H - 11*M/2))",
            "hints": "30*3 - 11*0/2 = 90",
            "expected_output": "90",
        },
        quiz={
            "question": "Minute hand gain per hour?",
            "options": ["55 min", "60 min", "30 min", "12 min"],
            "correct": 0,
            "explanation": "Minute hand gains 55 minute-spaces per hour.",
        },
        key_takeaways=[
            "angle = |30H - 11M/2|",
            "minute hand faster",
            "55 min gain/hr",
        ],
        next_steps="Learn calendars.",
    ),
    _lesson(
        lesson_id="apt-l02-14",
        theory=(
            "Calendar: odd days = days beyond complete weeks; leap year = divisible by 4 "
            "(not 100 unless 400)."
        ),
        analogy=(
            "Odd days are remainder days mod 7.",
        ),
        sections=[
            {
                "heading": "Calendar odd days",
                "body": "leap = (y%4==0 && y%100!=0) || y%400==0.",
            },
        ],
        code_example=_code(
            "y = 2000\nprint((y%4==0 and y%100!=0) or y%400==0)  # True"
        ),
        common_mistakes=[
            {"mistake": "Assuming every 4 years is leap", "fix": "Century years need /400 rule."},
        ],
        exercise={
            "description": "y = 2000. Is leap year?",
            "starter_code": "y = 2000\n# TODO print((y%4==0 and y%100!=0) or y%400==0)",
            "hints": "y=2000. leap = (True and False) or True = True.",
            "expected_output": "True",
        },
        quiz={
            "question": "Leap year rule?",
            "options": ["div4 and (not div100 or div400)", "div4 only", "div100 only", "nothing"],
            "correct": 0,
            "explanation": "Century years need div400.",
        },
        key_takeaways=[
            "odd days = mod 7",
            "leap = div4 && (!div100 || div400)",
            "calendar math",
        ],
        next_steps="Learn calendar problems.",
    ),
    _lesson(
        lesson_id="apt-l02-14",
        theory=(
            "Clock problems: angle between hour and minute hands = |30H - 11M/2|."
        ),
        analogy=(
            "Clock angle is like angle between two hands on a clock face.",
        ),
        sections=[
            {
                "heading": "Clock angle",
                "body": "angle = |30H - 11M/2|.",
            },
        ],
        code_example=_code(
            "H = 3\nM = 0\nprint(abs(30*H - 11*M/2))  # 90"
        ),
        common_mistakes=[
            {"mistake": "Forgetting minute hand movement", "fix": "Include M/2 in hour hand position."},
        ],
        exercise={
            "description": "H = 3, M = 0. angle = |30*3 - 11*0/2| = 90.",
            "starter_code": "H = 3\nM = 0\n# TODO print(abs(30*H - 11*M/2))",
            "hints": "30*3 - 11*0/2 = 90",
            "expected_output": "90",
        },
        quiz={
            "question": "Clock angle formula?",
            "options": ["|30H - 11M/2|", "|30H + 11M/2|", "|H - M|", "nothing"],
            "correct": 0,
            "explanation": "angle = |30H - 11M/2|.",
        },
        key_takeaways=[
            "angle = |30H - 11M/2|",
            "minute hand faster",
            "55 min gain/hr",
        ],
        next_steps="Learn calendar problems.",
    ),
    _lesson(
        lesson_id="apt-l02-15",
        theory=(
            "Calendar problems: odd days = days beyond complete weeks; leap year = divisible by 4 "
            "(not 100 unless 400)."
        ),
        analogy=(
            "Odd days are remainder days mod 7.",
        ),
        sections=[
            {
                "heading": "Calendar odd days",
                "body": "leap = (y%4==0 && y%100!=0) || y%400==0.",
            },
        ],
        code_example=_code(
            "y = 2000\nprint((y%4==0 and y%100!=0) or y%400==0)  # True"
        ),
        common_mistakes=[
            {"mistake": "Assuming every 4 years is leap", "fix": "Century years need /400 rule."},
        ],
        exercise={
            "description": "y = 2000. Is leap year?",
            "starter_code": "y = 2000\n# TODO print((y%4==0 and y%100!=0) or y%400==0)",
            "hints": "y=2000. leap = (True and False) or True = True.",
            "expected_output": "True",
        },
        quiz={
            "question": "Leap year rule?",
            "options": ["div4 and (not div100 or div400)", "div4 only", "div100 only", "nothing"],
            "correct": 0,
            "explanation": "Century years need div400.",
        },
        key_takeaways=[
            "odd days = mod 7",
            "leap = div4 && (!div100 || div400)",
            "calendar math",
        ],
        next_steps="Learn calendar problems.",
    ),
    _lesson(
        lesson_id="apt-l02-16",
        theory=(
            "Calendar problems: count odd days between two dates to find day of week."
        ),
        analogy=(
            "Calendar problems are like counting days mod 7.",
        ),
        sections=[
            {
                "heading": "Calendar problems",
                "body": "Count odd days between two dates to find day of week.",
            },
        ],
        code_example=_code(
            "print(\"Count odd days between dates\")"
        ),
        common_mistakes=[
            {"mistake": "Forgetting leap years", "fix": "Count leap years in between."},
        ],
        exercise={
            "description": "Count odd days between two dates.",
            "starter_code": "# TODO count odd days between dates",
            "hints": "Count odd days between dates",
            "expected_output": "(odd days count)",
        },
        quiz={
            "question": "Calendar problems?",
            "options": ["count odd days between dates", "count days", "count months", "nothing"],
            "correct": 0,
            "explanation": "Calendar problems count odd days between dates.",
        },
        key_takeaways=[
            "Count odd days between dates",
            "mod 7",
            "calendar problems",
        ],
        next_steps="Aptitude batch 3 complete.",
    ),
]))