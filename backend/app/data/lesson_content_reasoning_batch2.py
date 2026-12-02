"""Hand-crafted lesson content for Reasoning & Pseudocode batch 2.

Lesson ID format: rea-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_REASONING_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_REASONING_LESSONS.update(dict([

    # =========================================================================
    # REASONING BATCH 2 (lessons 11-20)
    # =========================================================================
    _lesson(
        lesson_id="rea-l02-11",
        theory=(
            "Coding-decoding: transform word by rule (shift letters, reverse, substitute). "
            "Apply same rule consistently."
        ),
        analogy=(
            "Coding is like a secret code — apply rule consistently.",
        ),
        sections=[
            {
                "heading": "Coding-decoding",
                "body": "CAT → shift +1 → DBU.",
            },
        ],
        code_example=_code(
            "word = \"CAT\"\nresult = \"\"\nfor c in word:\n    result += chr(ord(c) + 1)\nprint(result)  # DBU"
        ),
        common_mistakes=[
            {"mistake": "Inconsistent shift", "fix": "Apply same rule to all letters."},
        ],
        exercise={
            "description": "CAT → shift +1 → ?",
            "starter_code": "word = \"CAT\"\nresult = \"\"\nfor c in word:\n    # TODO result += chr(ord(c) + 1)\n# TODO print(result)",
            "hints": "C→D, A→B, T→U → DBU",
            "expected_output": "DBU",
        },
        quiz={
            "question": "CAT shift +1 =?",
            "options": ["DBU", "CBU", "CAT", "nothing"],
            "correct": 0,
            "explanation": "C→D, A→B, T→U → DBU.",
        },
        key_takeaways=[
            "Idioms = figurative meaning",
            "Not literal",
            "Learn common idioms",
        ],
        next_steps="Learn reading comprehension.",
    ),
    _lesson(
        lesson_id="rea-l02-12",
        theory=(
            "Reading comprehension: read passage and answer questions based on it."
        ),
        analogy=(
            "Reading comprehension is like listening to a story and answering questions.",
        ),
        sections=[
            {
                "heading": "Reading comprehension",
                "body": "Read passage → answer questions based on it.",
            },
        ],
        code_example=_code(
            "passage = 'The cat sat on the mat.'\nquestion = 'Where did the cat sit?'\nanswer = 'on the mat'\nprint(answer)"
        ),
        common_mistakes=[
            {"mistake": "Answering without reading", "fix": "Read passage first, then answer."},
        ],
        exercise={
            "description": "Passage: 'The cat sat on the mat.' Question: Where did the cat sit?",
            "starter_code": "passage = 'The cat sat on the mat.'\nquestion = 'Where did the cat sit?'\n# TODO answer = 'on the mat'\n# TODO print(answer)",
            "hints": "Passage says 'on the mat'",
            "expected_output": "on the mat",
        },
        quiz={
            "question": "Reading comprehension =?",
            "options": ["read passage and answer questions", "only read", "only answer", "nothing"],
            "correct": 0,
            "explanation": "Reading comprehension = read passage and answer questions.",
        },
        key_takeaways=[
            "Read passage first",
            "Answer based on passage",
            "Don't assume outside knowledge",
        ],
        next_steps="Learn sentence completion.",
    ),
    _lesson(
        lesson_id="rea-l02-13",
        theory=(
            "Sentence completion: fill in blank with appropriate word.",
        ),
        analogy=(
            "Sentence completion is like filling in a blank — find the missing word.",
        ),
        sections=[
            {
                "heading": "Sentence completion",
                "body": "The _____ is blue.",
            },
        ],
        code_example=_code(
            "sentence = 'The sky is blue.'\nprint(sentence)"
        ),
        common_mistakes=[
            {"mistake": "Wrong word choice", "fix": "Choose word that fits context."},
        ],
        exercise={
            "description": "The _____ is blue.",
            "starter_code": "sentence = 'The _____ is blue.'\n# TODO sentence = 'The sky is blue.'\n# TODO print(sentence)",
            "hints": "sky is blue",
            "expected_output": "The sky is blue.",
        },
        quiz={
            "question": "The _____ is blue.",
            "options": ["sky", "grass", "grass", "fire"],
            "correct": 0,
            "explanation": "Sky is blue.",
        },
        key_takeaways=[
            "Fill in blank with appropriate word",
            "Context matters",
            "Word must fit grammatically",
        ],
        next_steps="Learn error spotting.",
    ),
    _lesson(
        lesson_id="rea-l02-14",
        theory=(
            "Error spotting: find error in sentence.",
        ),
        analogy=(
            "Error spotting is like proofreading — find the mistake.",
        ),
        sections=[
            {
                "heading": "Error spotting",
                "body": "He go to school → error: 'go' should be 'goes'.",
            },
        ],
        code_example=_code(
            "sentence = 'He go to school'\nerror = 'go should be goes'\nprint(error)"
        ),
        common_mistakes=[
            {"mistake": "Missing error", "fix": "Read carefully."},
        ],
        exercise={
            "description": "Find error in 'He go to school'.",
            "starter_code": "sentence = 'He go to school'\n# TODO error = 'go should be goes'\n# TODO print(error)",
            "hints": "go → goes (singular subject)",
            "expected_output": "go should be goes",
        },
        quiz={
            "question": "Error in 'He go to school'?",
            "options": ["go should be goes", "school", "He", "nothing"],
            "correct": 0,
            "explanation": "He → singular → goes.",
        },
        key_takeaways=[
            "Find error in sentence",
            "Subject-verb agreement",
            "Careful reading",
        ],
        next_steps="Learn idioms.",
    ),
    _lesson(
        lesson_id="rea-l02-15",
        theory=(
            "Idioms: phrase with figurative meaning different from literal meaning. "
            "Kick the bucket = die. Break the ice = start conversation."
        ),
        analogy=(
            "Idioms are like secret codes — meaning is not literal.",
        ),
        sections=[
            {
                "heading": "Idioms",
                "body": "Kick the bucket = die. Break the ice = start conversation.",
            },
        ],
        code_example=_code(
            "idioms = {'kick the bucket': 'die', 'break the ice': 'start conversation'}\nprint(idioms['kick the bucket'])"
        ),
        common_mistakes=[
            {"mistake": "Taking idioms literally", "fix": "Idioms are figurative, not literal."},
        ],
        exercise={
            "description": "'Kick the bucket' means?",
            "starter_code": "idioms = {'kick the bucket': 'die'}\n# TODO print(idioms['kick the bucket'])",
            "hints": "idioms['kick the bucket'] = 'die'",
            "expected_output": "die",
        },
        quiz={
            "question": "'Kick the bucket' means?",
            "options": ["die", "kick a bucket", "walk", "run"],
            "correct": 0,
            "explanation": "Idiom means die.",
        },
        key_takeaways=[
            "Idioms = figurative meaning",
            "Not literal",
            "Learn common idioms",
        ],
        next_steps="Learn spelling.",
    ),
    _lesson(
        lesson_id="rea-l02-19",
        theory=(
            "Spelling: correct spelling of words. i before e except after c."
        ),
        analogy=(
            "Spelling is like writing words correctly — each letter in right place.",
        ),
        sections=[
            {
                "heading": "Spelling",
                "body": "Receive, not recieve. Believe, not beleive.",
            },
        ],
        code_example=_code(
            "word = 'receive'\nprint(word)"
        ),
        common_mistakes=[
            {"mistake": "i before e except after c rule confusion", "fix": "Remember: i before e except after c."},
        ],
        exercise={
            "description": "Correct spelling of 'receive'.",
            "starter_code": "word = 'receive'\n# TODO print(word)",
            "hints": "receive = r-e-c-e-i-v-e",
            "expected_output": "receive",
        },
        quiz={
            "question": "Correct spelling?",
            "options": ["receive", "recieve", "reiceve", "receve"],
            "correct": 0,
            "explanation": "receive = r-e-c-e-i-v-e.",
        },
        key_takeaways=[
            "Correct spelling",
            "i before e except after c",
            "Practice spelling",
        ],
        next_steps="Learn idioms and phrases.",
    ),
    _lesson(
        lesson_id="rea-l02-19",
        theory=(
            "Idioms and phrases: common phrases with figurative meaning. "
            "Break the ice = start conversation. Barking up the wrong tree = wrong approach."
        ),
        analogy=(
            "Idioms and phrases are like fixed expressions.",
        ),
        sections=[
            {
                "heading": "Idioms and phrases",
                "body": "Break the ice = start conversation. Barking up the wrong tree = wrong approach.",
            },
        ],
        code_example=_code(
            "idioms = {'kick the bucket': 'die', 'break the ice': 'start conversation', 'barking up the wrong tree': 'wrong approach'}\nprint(idioms['break the ice'])"
        ),
        common_mistakes=[
            {"mistake": "Taking idioms literally", "fix": "Idioms are figurative, not literal."},
        ],
        exercise={
            "description": "'Break the ice' means?",
            "starter_code": "idioms = {'kick the bucket': 'die', 'break the ice': 'start conversation'}\n# TODO print(idioms['break the ice'])",
            "hints": "idioms['break the ice'] = 'start conversation'",
            "expected_output": "start conversation",
        },
        quiz={
            "question": "'Break the ice' means?",
            "options": ["start conversation", "break actual ice", "walk on ice", "nothing"],
            "correct": 0,
            "explanation": "Idiom means start conversation.",
        },
        key_takeaways=[
            "Idioms = figurative meaning",
            "Not literal",
            "Learn common idioms",
        ],
        next_steps="Learn reading comprehension.",
    ),
    _lesson(
        lesson_id="rea-l02-19",
        theory=(
            "Reading comprehension: read passage and answer questions based on it."
        ),
        analogy=(
            "Reading comprehension is like listening to a story and answering questions.",
        ),
        sections=[
            {
                "heading": "Reading comprehension",
                "body": "Read passage → answer questions based on it.",
            },
        ],
        code_example=_code(
            "passage = 'The cat sat on the mat.'\nquestion = 'Where did the cat sit?'\nanswer = 'on the mat'\nprint(answer)"
        ),
        common_mistakes=[
            {"mistake": "Answering without reading", "fix": "Read passage first, then answer."},
        ],
        exercise={
            "description": "Passage: 'The cat sat on the mat.' Question: Where did the cat sit?",
            "starter_code": "passage = 'The cat sat on the mat.'\nquestion = 'Where did the cat sit?'\n# TODO answer = 'on the mat'\n# TODO print(answer)",
            "hints": "Passage says 'on the mat'",
            "expected_output": "on the mat",
        },
        quiz={
            "question": "Reading comprehension =?",
            "options": ["read passage and answer questions", "only read", "only answer", "nothing"],
            "correct": 0,
            "explanation": "Reading comprehension = read passage and answer questions.",
        },
        key_takeaways=[
            "Read passage first",
            "Answer based on passage",
            "Don't assume outside knowledge",
        ],
        next_steps="Learn sentence completion.",
    ),
    _lesson(
        lesson_id="rea-l02-19",
        theory=(
            "Sentence completion: fill in blank with appropriate word.",
        ),
        analogy=(
            "Sentence completion is like filling in a blank — find the missing word.",
        ),
        sections=[
            {
                "heading": "Sentence completion",
                "body": "The _____ is blue.",
            },
        ],
        code_example=_code(
            "sentence = 'The sky is blue.'\nprint(sentence)"
        ),
        common_mistakes=[
            {"mistake": "Wrong word choice", "fix": "Choose word that fits context."},
        ],
        exercise={
            "description": "The _____ is blue.",
            "starter_code": "sentence = 'The _____ is blue.'\n# TODO sentence = 'The sky is blue.'\n# TODO print(sentence)",
            "hints": "sky is blue",
            "expected_output": "The sky is blue.",
        },
        quiz={
            "question": "The _____ is blue.",
            "options": ["sky", "grass", "grass", "fire"],
            "correct": 0,
            "explanation": "Sky is blue.",
        },
        key_takeaways=[
            "Fill in blank with appropriate word",
            "Context matters",
            "Word must fit grammatically",
        ],
        next_steps="Learn error spotting.",
    ),
    _lesson(
        lesson_id="rea-l02-19",
        theory=(
            "Error spotting: find error in sentence.",
        ),
        analogy=(
            "Error spotting is like proofreading — find the mistake.",
        ),
        sections=[
            {
                "heading": "Error spotting",
                "body": "He go to school → error: 'go' should be 'goes'.",
            },
        ],
        code_example=_code(
            "sentence = 'He go to school'\nerror = 'go should be goes'\nprint(error)"
        ),
        common_mistakes=[
            {"mistake": "Missing error", "fix": "Read carefully."},
        ],
        exercise={
            "description": "Find error in 'He go to school'.",
            "starter_code": "sentence = 'He go to school'\n# TODO error = 'go should be goes'\n# TODO print(error)",
            "hints": "go → goes (singular subject)",
            "expected_output": "go should be goes",
        },
        quiz={
            "question": "Error in 'He go to school'?",
            "options": ["go should be goes", "school", "He", "nothing"],
            "correct": 0,
            "explanation": "He → singular → goes.",
        },
        key_takeaways=[
            "Find error in sentence",
            "Subject-verb agreement",
            "Careful reading",
        ],
        next_steps="Learn idioms.",
    ),
]))