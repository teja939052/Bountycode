"""Unpublished variable-state teaching candidate for the existing LessonPlayer.

Preserves the registry slug and lesson identity of the legacy Memory Palace.
Python names bind to objects; rebinding is distinct from mutating an object.
The examples are public formative teaching material, never judge fixtures.
"""

VERTICAL_SLICE = {
    "id": "variables_state_memory_palace",
    "lesson_id": "variables_state_memory_palace",
    "module_id": "programming_fundamentals:variables",
    "title": "Variables and State",
    "description": "Trace assignment, rebinding and shared object state in Python.",
    "domain": "Programming Foundations",
    "difficulty": "beginner",
    "language": "python",
    "duration_min": 12,
    "est_minutes": 12,
    "version": "2.0.0",
    "skill_id": "coding.variables",
    "srs_concept_tag": "coding.variables",
    "skills_taught": ["variables", "assignment"],
    "learning_objectives": [
        "Trace the state of names after assignment and reassignment.",
        "Distinguish rebinding a name from mutating a shared list.",
    ],
    "prerequisites": [],
    "teaching_mode": "interactive_lab",
    "mode": "formative",
    "xp_reward": 0,
    "trust_status": "UNVERIFIED",
    "publication_status": "UNPUBLISHED",
    "review_state": "unreviewed",
    "source_provenance": {
        "source": "Existing variables_state lesson, corrected teaching candidate",
        "source_path": "backend/app/content/curriculum/vertical_slice_variables.py",
        "base_commit": "42949716036075058cdd0f8dd462b92b86c61ba2",
        "base_blob_sha1": "74b169ca8ae79ac02a0481fd1b2a27cff19f22a3",
        "objective_id": "coding.variables.obj.predict",
        "note": "Teaching examples only; not independent question-bank inventory.",
    },
    "steps": [
        {
            "step_id": "variables_state:feel",
            "step_number": 1,
            "step_type": "explain",
            "title": "Feel · A changing stock count",
            "content": (
                "Cresnel: An inventory starts with five items. You record the count, "
                "then receive ten more. Should the earlier recorded number change? "
                "Trace the names, rather than treating assignment as a permanent equation. "
                "Use the integer experiment below: change the initial value and delta, "
                "execute two lines, predict y, then reset and try a different delta. "
                "That widget is a language-neutral model of integer values; Python itself uses name bindings."
            ),
        },
        {
            "step_id": "variables_state:discover",
            "step_number": 2,
            "step_type": "explain",
            "title": "Discover · Names, objects and assignment",
            "content": (
                "Python assignment binds a name to an object. Evaluate the right side "
                "first, then bind the left name to the resulting object. Integer objects "
                "are immutable. In the authored state model below, x and y initially "
                "refer to the same integer. Rebinding x does not change the binding of y."
            ),
            "code": "x = 5\ny = x\nx = x + 10\nprint(x, y)",
            "example": (
                "Teaching state (not a live execution trace):\n"
                "After line 1: x → 5; y unbound.\n"
                "After line 2: x → 5; y → 5.\n"
                "After line 3: x → 15; y → 5.\n"
                "After line 4: stdout is 15 5."
            ),
        },
        {
            "step_id": "variables_state:predict",
            "step_number": 3,
            "step_type": "predict_output",
            "title": "Predict · Read state in execution order",
            "prompt": "Enter the final values as x,y,z (three integers separated by commas, no spaces).",
            "code": "x = 5\ny = x\nx = x + 10\nz = y * 2\nx = z - x",
            "answer_placeholder": "x,y,z",
            # Reuses the legacy Memory Palace final tracing example, not a bank item.
            "expected_output": "-5,5,10",
            "explanation": (
                "Trace each assignment in order: y stays 5 when x is rebound. "
                "z uses y, so z is 10. The last assignment evaluates 10 - 15, then "
                "binds x to -5."
            ),
            "hints": [
                "Write a row for each line and track only the names that change.",
                "The right-hand side uses bindings from before that assignment.",
            ],
        },
        {
            "step_id": "variables_state:build",
            "step_number": 4,
            "step_type": "explain",
            "title": "Build · Compare three ways to change state",
            "content": (
                "Choose each public teaching example and predict its visible output. "
                "Then run the exact snippet in BountyForge's Python compiler and compare. "
                "To experiment, change the assigned number or the appended item. "
                "This comparison widget shows authored results, not live compiler evidence."
            ),
            "teaching_cases": [
                {
                    "label": "Rebind a number",
                    "code": "stock = 5\nsaved = stock\nstock = stock + 2\nprint(stock, saved)",
                    "illustrative_output": "7 5",
                    "reasoning": "The integer is immutable. stock is rebound to 7; saved still refers to 5.",
                },
                {
                    "label": "Mutate a shared list",
                    "code": "stock = [5]\nsaved = stock\nstock.append(2)\nprint(stock, saved)",
                    "illustrative_output": "[5, 2] [5, 2]",
                    "reasoning": "Both names refer to the same list. append changes that object, not either binding.",
                },
                {
                    "label": "Copy a list",
                    "code": "stock = [5]\nsaved = stock.copy()\nstock.append(2)\nprint(stock, saved)",
                    "illustrative_output": "[5, 2] [5]",
                    "reasoning": "copy creates a separate outer list. Here the elements are immutable integers. Nested mutable elements would still be shared by a shallow copy.",
                },
            ],
        },
        {
            "step_id": "variables_state:break",
            "step_number": 5,
            "step_type": "explain",
            "title": "Break · Assignment is not cloning",
            "content": (
                "If you expected the saved list to remain unchanged, the mistake was "
                "assuming that assignment clones an object. It does not. Compare "
                "saved = stock with saved = stock.copy() for a flat list of integers. "
                "If your prediction was already correct, use this as a brief contrast, "
                "not a required diagnostic repair."
            ),
            "code": "items = [1]\nbackup = items\nitems = [9]\nprint(items, backup)",
            "example": (
                "Authored contrast: output is [9] [1]. Rebinding items to a new list "
                "is different from calling items.append(9) on the old shared list."
            ),
        },
        {
            "step_id": "variables_state:transfer",
            "step_number": 6,
            "step_type": "explain",
            "title": "Transfer · Preserve a shopping list",
            "content": (
                "In the existing Python compiler, create a list of two item counts. "
                "Keep a separate snapshot, append a third integer to the working list, "
                "and print both lists. Compare this with simply assigning the second "
                "name to the first. Explain the difference in terms of binding and "
                "object mutation. This is optional formative practice, not judged submission."
            ),
            "code": "counts = [3, 4]\n# Make a separate outer list before appending 2.\n# Print counts and the snapshot.",
        },
        {
            "step_id": "variables_state:return",
            "step_number": 7,
            "step_type": "explain",
            "title": "Return · The three rules",
            "content": (
                "1. Assignment evaluates the right side, then binds the left name.\n"
                "2. Rebinding one name does not rebind another.\n"
                "3. Mutation of a shared mutable object is observable through its aliases.\n\n"
                "Later, trace a different snippet without looking at these examples. "
                "The knowledge check is formative only. An official independent check "
                "requires a separately eligible family; this candidate does not establish mastery."
            ),
        },
    ],
    "assessment": {
        "mastery_threshold": 0.7,
        "duration_sec": 0,
        "questions": [
            {
                "step_id": "variables_state:legacy-prediction",
                "step_type": "practice",
                "title": "Recall the assignment rule",
                "prompt": "What does this Python code print? a = 10; b = a; a = 25; print(b)",
                "options": ["10", "25", "Error", "None"],
                "correct_index": 0,
                "explanation": (
                    "b remains bound to the integer 10. Assigning 25 to a changes "
                    "a's binding, not b's binding or the integer object."
                ),
            },
        ],
    },
}
