"""Hand-crafted lesson content for Verbal & Communication.

Lesson ID format: verbal-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_VERBAL_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_VERBAL_LESSONS.update(dict([

    # =========================================================================
    # VOCABULARY - SYNONYMS (lessons 1-10)
    # =========================================================================
    _lesson(
        lesson_id="verbal-l01-01",
        theory=(
            "Synonyms: words with same or similar meaning. Happy = joyful, glad, cheerful."
        ),
        analogy=(
            "Synonyms are like different paint colors for the same wall — different names, same meaning.",
        ),
        sections=[
            {
                "heading": "Synonyms",
                "body": "Happy = joyful, glad, cheerful, delighted.",
            },
        ],
        code_example=_code(
            "synonyms = {'happy': ['joyful', 'glad', 'cheerful']}\nprint(synonyms['happy'])"
        ),
        common_mistakes=[
            {"mistake": "Thinking all synonyms are identical", "fix": "Synonyms may have different connotations."},
        ],
        exercise={
            "description": "Find synonym of 'happy'.",
            "starter_code": "synonyms = {'happy': ['joyful', 'glad', 'cheerful']}\n# TODO print(synonyms['happy'][0])",
            "hints": "synonyms['happy'][0] = 'joyful'",
            "expected_output": "joyful",
        },
        quiz={
            "question": "Synonym of 'happy'?",
            "options": ["joyful", "sad", "angry", "tired"],
            "correct": 0,
            "explanation": "Joyful means happy.",
        },
        key_takeaways=[
            "Synonyms = same meaning",
            "Different words, same meaning",
            "May have different connotations",
        ],
        next_steps="Learn antonyms.",
    ),
    _lesson(
        lesson_id="verbal-l01-02",
        theory=(
            "Antonyms: words with opposite meaning. Hot = cold, big = small, happy = sad."
        ),
        analogy=(
            "Antonyms are like opposite ends of a seesaw — opposite meanings.",
        ),
        sections=[
            {
                "heading": "Antonyms",
                "body": "Hot = cold, big = small, happy = sad.",
            },
        ],
        code_example=_code(
            "antonyms = {'hot': 'cold', 'big': 'small', 'happy': 'sad'}\nprint(antonyms['hot'])"
        ),
        common_mistakes=[
            {"mistake": "Thinking all words have antonyms", "fix": "Not all words have clear opposites."},
        ],
        exercise={
            "description": "Antonym of 'hot'.",
            "starter_code": "antonyms = {'hot': 'cold', 'big': 'small', 'happy': 'sad'}\n# TODO print(antonyms['hot'])",
            "hints": "antonyms['hot'] = 'cold'",
            "expected_output": "cold",
        },
        quiz={
            "question": "Antonym of 'big'?",
            "options": ["small", "large", "huge", "giant"],
            "correct": 0,
            "explanation": "Small is opposite of big.",
        },
        key_takeaways=[
            "Antonyms = opposite meaning",
            "Not all words have antonyms",
            "Clear opposites",
        ],
        next_steps="Learn analogies.",
    ),
    _lesson(
        lesson_id="verbal-l01-03",
        theory=(
            "Analogy: relationship between two words. Apply same relationship to third word. "
            "Dog : Puppy :: Cat : Kitten."
        ),
        analogy=(
            "Analogy is like a proportion — relationship between two things applied to another pair.",
        ),
        sections=[
            {
                "heading": "Analogy",
                "body": "Dog : Puppy :: Cat : Kitten (adult : young).",
            },
        ],
        code_example=_code(
            "analogy = ('dog', 'puppy', 'cat', 'kitten')\nprint(analogy)"
        ),
        common_mistakes=[
            {"mistake": "Wrong relationship", "fix": "Identify relationship first, then apply."},
        ],
        exercise={
            "description": "Dog : Puppy :: Cat : ?",
            "starter_code": "analogy = ('dog', 'puppy', 'cat', 'kitten')\n# TODO print(analogy[3])",
            "hints": "adult : young → cat → kitten",
            "expected_output": "kitten",
        },
        quiz={
            "question": "Dog : Puppy :: Cat : ?",
            "options": ["kitten", "cat", "dog", "puppy"],
            "correct": 0,
            "explanation": "Adult : Young → Cat : Kitten.",
        },
        key_takeaways=[
            "Analogy = relationship between two words",
            "Identify relationship first",
            "Apply same relationship",
        ],
        next_steps="Learn sentence correction.",
    ),
    _lesson(
        lesson_id="verbal-l01-04",
        theory=(
            "Sentence Correction: identify and correct grammatical errors in sentences.",
        ),
        analogy=(
            "Sentence correction is like proofreading — find and fix mistakes.",
        ),
        sections=[
            {
                "heading": "Sentence correction",
                "body": "He go to school → He goes to school.",
            },
        ],
        code_example=_code(
            "sentence = 'He go to school'\ncorrected = 'He goes to school'\nprint(corrected)"
        ),
        common_mistakes=[
            {"mistake": "Subject-verb agreement", "fix": "Singular subject takes singular verb."},
        ],
        exercise={
            "description": "Correct: 'She go to school'.",
            "starter_code": "sentence = 'She go to school'\n# TODO corrected = 'She goes to school'\n# TODO print(corrected)",
            "hints": "She → singular → goes",
            "expected_output": "She goes to school",
        },
        quiz={
            "question": "Correct: 'She go to school'?",
            "options": ["She goes to school", "She go to schools", "She going to school", "none"],
            "correct": 0,
            "explanation": "She → singular → goes.",
        },
        key_takeaways=[
            "Identify grammar error",
            "Correct grammar",
            "Subject-verb agreement",
        ],
        next_steps="Learn reading comprehension.",
    ),
    _lesson(
        lesson_id="verbal-l01-05",
        theory=(
            "Reading Comprehension: read passage and answer questions based on it.",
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
        lesson_id="verbal-l01-06",
        theory=(
            "Sentence Completion: fill in blank with appropriate word.",
        ),
        analogy=(
            "Sentence completion is like filling in a blank — find the missing word.",
        ),
        sections=[
            {
                "heading": "Sentence completion",
                "body": "The _____ is blue. → sky.",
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
        lesson_id="verbal-l01-07",
        theory=(
            "Error Spotting: find error in sentence.",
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
            "explanation": "She/He → singular → goes.",
        },
        key_takeaways=[
            "Find error in sentence",
            "Subject-verb agreement",
            "Careful reading",
        ],
        next_steps="Learn idioms.",
    ),
    _lesson(
        lesson_id="verbal-l01-08",
        theory=(
            "Idioms: phrase with figurative meaning. 'Kick the bucket' = die.",
        ),
        analogy=(
            "Idioms are like secret codes — meaning is not literal.",
        ),
        sections=[
            {
                "heading": "Idioms",
                "body": "'Kick the bucket' = die.",
            },
        ],
        code_example=_code(
            "idioms = {'kick the bucket': 'die'}\nprint(idioms['kick the bucket'])"
        ),
        common_mistakes=[
            {"mistake": "Taking literally", "fix": "Idioms are figurative, not literal."},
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
        lesson_id="verbal-l01-09",
        theory=(
            "Spelling: correct spelling of words.",
        ),
        analogy=(
            "Spelling is like writing words correctly — each letter in right place.",
        ),
        sections=[
            {
                "heading": "Spelling",
                "body": "Receive, not recieve.",
            },
        ],
        code_example=_code(
            "word = 'receive'\nprint(word)"
        ),
        common_mistakes=[
            {"mistake": "i before e except after c", "fix": "Remember spelling rules."},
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
        lesson_id="verbal-l01-10",
        theory=(
            "Idioms and Phrases: common phrases with figurative meaning.",
        ),
        analogy=(
            "Idioms and phrases are like fixed expressions.",
        ),
        sections=[
            {
                "heading": "Idioms and phrases",
                "body": "Break the ice = start conversation.",
            },
        ],
        code_example=_code(
            "idioms = {'break the ice': 'start conversation'}\nprint(idioms['break the ice'])"
        ),
        common_mistakes=[
            {"mistake": "Taking literally", "fix": "Idioms are figurative."},
        ],
        exercise={
            "description": "'Break the ice' means?",
            "starter_code": "idioms = {'break the ice': 'start conversation'}\n# TODO print(idioms['break the ice'])",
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
            "Learn common idioms",
            "Use in context",
        ],
        next_steps="Verbal fundamentals complete.",
    ),
]))