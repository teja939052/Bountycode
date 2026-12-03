"""Computational Thinking question bank — verified assessment questions.

All questions are server-authored with verified answers, explanations,
progressive hints, and objective mappings. Content lives here (in memory
at startup) — never in MongoDB.

Trust status: UNVERIFIED until promoted through the content trust pipeline.
Do not serve to students until TRUSTED.
"""

from __future__ import annotations

from typing import Any, Dict, List

CT_QUESTIONS: List[Dict[str, Any]] = [
    # ════════════════════════════════════════════════════════════════════════════
    # 1. UNDERSTANDING PROBLEMS — Conceptual MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.understand_problems.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.understanding_problems",
        "objective_id": "computational_thinking.understanding_problems.obj.understand",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which of the following is the FIRST step when solving a new problem?",
        "options": [
            "Start writing code immediately",
            "Restate the problem in your own words and identify what is being asked",
            "Look up a similar solution online",
            "Ask someone else for the answer",
        ],
        "correct_index": 1,
        "answer": "Restate the problem in your own words and identify what is being asked",
        "explanation": "Before solving anything, you must understand what the problem is asking. Restating it in your own words confirms you grasp the goal, inputs, and expected output. Writing code without understanding leads to solving the wrong problem.",
        "hints": [
            "Think about what you need to know before you can start solving.",
            "Can you solve a problem if you don't know what it's asking?",
            "The first step is always to clarify the goal.",
        ],
        "misconception_signals": ["a big problem must be solved all at once"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },
    {
        "id": "ct.obj.understand_problems.02",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.understanding_problems",
        "objective_id": "computational_thinking.understanding_problems.obj.understand",
        "type": "text_answer",
        "format": "short_answer",
        "difficulty": "easy",
        "question": "A problem asks: 'Given a list of student scores, find the average score of students who passed (score >= 60).' What exactly must you compute?",
        "answer": "Filter scores to keep only those >= 60, sum them, divide by the count of passing scores.",
        "explanation": "You must (1) identify passing scores, (2) sum those scores, (3) count them, (4) divide sum by count. Missing any step gives the wrong answer.",
        "hints": [
            "Break the problem into steps: filter, sum, count, divide.",
            "What does 'passed' mean in this problem?",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ═════════════════════════════════════════════════════════════════════════════
    # 2. IDENTIFYING INPUTS AND OUTPUTS — MCQ + Variable trace
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.inputs_outputs.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.inputs_outputs",
        "objective_id": "computational_thinking.inputs_outputs.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "For a function that converts Celsius to Fahrenheit, what is the input and what is the output?",
        "options": [
            "Input: temperature in Celsius; Output: temperature in Fahrenheit",
            "Input: temperature in Fahrenheit; Output: temperature in Celsius",
            "Input: none; Output: a message",
            "Input: a number; Output: a string",
        ],
        "correct_index": 0,
        "answer": "Input: temperature in Celsius; Output: temperature in Fahrenheit",
        "explanation": "The input is what you give the function (Celsius). The output is what it produces (Fahrenheit).",
        "hints": [
            "What do you provide to the function?",
            "What does the function give back?",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },
    {
        "id": "ct.obj.inputs_outputs.02",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.inputs_outputs",
        "objective_id": "computational_thinking.inputs_outputs.obj.identify",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace: x = 10; y = 20; x = y; y = 5. What are the final values of x and y?",
        "answer": "x = 20, y = 5",
        "explanation": "After x = y, x becomes 20 (copy of y). Then y = 5 changes only y. x remains 20.",
        "hints": [
            "Track x and y after each assignment line.",
            "Does changing y after x = y affect x?",
        ],
        "misconception_signals": ["ct.assignment_equality", "ct.variable_permanent_first_value"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 3. PROBLEM DECOMPOSITION — MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.problem_decomposition.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.problem_decomposition",
        "objective_id": "computational_thinking.problem_decomposition.obj.split",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Problem decomposition means:",
        "options": [
            "Solving the whole problem at once",
            "Breaking a big problem into smaller, independent sub-problems",
            "Writing one long function",
            "Copying a solution from another problem",
        ],
        "correct_index": 1,
        "answer": "Breaking a big problem into smaller, independent sub-problems",
        "explanation": "Decomposition splits a complex problem into manageable pieces that can be solved individually and combined.",
        "hints": [
            "Think of a big task — what smaller steps make it up?",
            "Can each smaller step be solved independently?",
        ],
        "misconception_signals": ["a big problem must be solved all at once"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },
    {
        "id": "ct.obj.problem_decomposition.02",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.problem_decomposition",
        "objective_id": "computational_thinking.problem_decomposition.obj.apply",
        "type": "code_ordering",
        "format": "code_ordering",
        "difficulty": "medium",
        "question": "Order these steps to compute total cost with tax: (1) Add item prices (2) Multiply subtotal by tax rate (3) Add tax to subtotal (4) Read item prices",
        "answer": ["4", "1", "2", "3"],
        "explanation": "Read prices first, then sum them for subtotal, compute tax from subtotal, then add tax to get total.",
        "hints": [
            "You need prices before you can add them.",
            "Tax is computed from the subtotal, not individual items.",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 4. PATTERN RECOGNITION — MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.pattern_recognition.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.pattern_recognition",
        "objective_id": "computational_thinking.pattern_recognition.obj.recognize",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "You solved 'sum a list of numbers'. Now you need to 'sum a list of prices'. Which skill helps you reuse your solution?",
        "options": [
            "Pattern recognition",
            "Writing longer code",
            "Using more variables",
            "Ignoring the previous solution",
        ],
        "correct_index": 0,
        "answer": "Pattern recognition",
        "explanation": "Pattern recognition lets you see that summing prices is the same pattern as summing numbers, so you can reuse the approach.",
        "hints": [
            "What do the two problems have in common?",
            "Can the same solution structure work for both?",
        ],
        "misconception_signals": ["every problem is completely unique"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 5. ABSTRACTION — MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.abstraction.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.abstraction",
        "objective_id": "computational_thinking.abstraction.obj.abstract",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Abstraction in problem solving means:",
        "options": [
            "Including every detail",
            "Hiding unnecessary details and focusing on essentials",
            "Writing code without comments",
            "Using complex variable names",
        ],
        "correct_index": 1,
        "answer": "Hiding unnecessary details and focusing on essentials",
        "explanation": "Abstraction removes irrelevant detail so you can focus on the core structure of the problem.",
        "hints": [
            "What details can you ignore to see the core problem?",
            "What must you keep to solve it?",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 6. ALGORITHMIC THINKING — Output prediction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.algorithmic_thinking.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.algorithmic_thinking",
        "objective_id": "computational_thinking.algorithmic_thinking.obj.steps",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "easy",
        "question": "What is the output?\nstep1: set result = 0\nstep2: set result = result + 5\nstep3: set result = result + 3\nstep4: print result",
        "answer": "8",
        "explanation": "result starts at 0, then 0+5=5, then 5+3=8. Print outputs 8.",
        "hints": [
            "Follow the steps in order.",
            "Track the value of result after each step.",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },
    {
        "id": "ct.obj.algorithmic_thinking.02",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.algorithmic_thinking",
        "objective_id": "computational_thinking.algorithmic_thinking.obj.ipo",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "In IPO (Input-Process-Output), the Process step is:",
        "options": [
            "The data you provide",
            "The actions performed on the data",
            "The result shown to the user",
            "The computer hardware",
        ],
        "correct_index": 1,
        "answer": "The actions performed on the data",
        "explanation": "Input = data provided, Process = operations on that data, Output = result produced.",
        "hints": [
            "Input goes in, output comes out — what happens in between?",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 7. SEQUENTIAL EXECUTION — Output prediction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.sequential_execution.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.sequential_execution",
        "objective_id": "computational_thinking.sequential_execution.obj.trace",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "easy",
        "question": "What prints?\na = 2\nb = a + 3\na = 10\nprint(b)",
        "answer": "5",
        "explanation": "b is set to a+3 = 5 before a changes to 10. Changing a later does not affect b.",
        "hints": [
            "Execute line by line.",
            "Does changing a after b is set affect b?",
        ],
        "misconception_signals": ["ct.assignment_permanent_relationship", "ct.variable_permanent_first_value"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 8. VALUES, VARIABLES AND STATE — Variable-state tracing
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.variables_state.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.variables_state",
        "objective_id": "computational_thinking.variables_state.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace: score = 0; score = score + 10; score = score + 5. Final value of score?",
        "answer": "15",
        "explanation": "score = 0, then 0+10=10, then 10+5=15.",
        "hints": [
            "Track score after each line.",
            "score = score + 10 means add 10 to current score.",
        ],
        "misconception_signals": ["ct.variable_permanent_first_value"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 9. ARITHMETIC EXPRESSIONS — Output prediction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.arithmetic_expressions.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.arithmetic_expressions",
        "objective_id": "computational_thinking.arithmetic_expressions.obj.evaluate",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "easy",
        "question": "What is 3 + 4 * 2?",
        "answer": "11",
        "explanation": "Multiplication has higher precedence: 4*2=8, then 3+8=11.",
        "hints": [
            "Which operation happens first — + or *?",
            "Multiplication binds tighter than addition.",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 10. BOOLEAN LOGIC — Boolean evaluation
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.boolean_logic.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.boolean_logic",
        "objective_id": "computational_thinking.boolean_logic.obj.evaluate",
        "type": "mcq",
        "format": "boolean_evaluation",
        "difficulty": "easy",
        "question": "What is True AND False?",
        "options": ["True", "False", "None", "Error"],
        "correct_index": 1,
        "answer": "False",
        "explanation": "AND requires both operands to be True. True AND False = False.",
        "hints": [
            "AND means both must be true.",
            "Is False true? No — so the result is False.",
        ],
        "misconception_signals": ["ct.and_or_incorrect"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },
    {
        "id": "ct.obj.boolean_logic.02",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.boolean_logic",
        "objective_id": "computational_thinking.boolean_logic.obj.evaluate",
        "type": "mcq",
        "format": "boolean_evaluation",
        "difficulty": "medium",
        "question": "What is NOT (True OR False)?",
        "options": ["True", "False", "None", "Error"],
        "correct_index": 1,
        "answer": "False",
        "explanation": "True OR False = True. NOT True = False.",
        "hints": [
            "Evaluate inside parentheses first.",
            "Then apply NOT to the result.",
        ],
        "misconception_signals": ["ct.boolean_negation_incorrect"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 11. COMPARISONS AND CONDITIONS — Output prediction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.comparisons_conditions.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.comparisons_conditions",
        "objective_id": "computational_thinking.comparisons_conditions.obj.evaluate",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "easy",
        "question": "What prints?\nx = 7\nif x > 5: print('big')\nelse: print('small')",
        "answer": "big",
        "explanation": "7 > 5 is True, so the if branch runs and prints 'big'.",
        "hints": [
            "Is 7 greater than 5?",
            "Which branch runs when the condition is true?",
        ],
        "misconception_signals": ["ct.both_branches_executed"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 12. LOGICAL OPERATORS — Boolean evaluation
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.logical_operators.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.logical_operators",
        "objective_id": "computational_thinking.logical_operators.obj.evaluate",
        "type": "mcq",
        "format": "boolean_evaluation",
        "difficulty": "medium",
        "question": "What is (True AND False) OR True?",
        "options": ["True", "False", "None", "Error"],
        "correct_index": 0,
        "answer": "True",
        "explanation": "True AND False = False. False OR True = True.",
        "hints": [
            "Parentheses first: True AND False = False.",
            "Then: False OR True = ?",
        ],
        "misconception_signals": ["ct.and_or_incorrect"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 13. SHORT-CIRCUIT EVALUATION — Conceptual MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.short_circuit.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.short_circuit",
        "objective_id": "computational_thinking.short_circuit.obj.evaluate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "In False AND expensive_check(), does expensive_check() run?",
        "options": ["Yes, always", "No, it is short-circuited", "Only if False is true", "Randomly"],
        "correct_index": 1,
        "answer": "No, it is short-circuited",
        "explanation": "AND short-circuits: if the left side is False, the whole expression is False regardless of the right side. The right side is never evaluated.",
        "hints": [
            "AND stops at the first False.",
            "If the result is already determined, do we need the rest?",
        ],
        "misconception_signals": ["ct.short_circuit_misunderstood"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 14. DECISION-MAKING — MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.decision_making.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.decision_making",
        "objective_id": "computational_thinking.decision_making.obj.apply",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Decision-making in algorithms means:",
        "options": [
            "Always choosing the first option",
            "Choosing between different actions based on a condition",
            "Never changing your mind",
            "Letting the computer decide randomly",
        ],
        "correct_index": 1,
        "answer": "Choosing between different actions based on a condition",
        "explanation": "Conditional statements (if/else) choose actions based on whether a condition is true or false.",
        "hints": [
            "What keyword introduces a decision in code?",
            "What determines which path runs?",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 15. ITERATION AND REPETITION — Output prediction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.iteration.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.iteration",
        "objective_id": "computational_thinking.iteration.obj.trace",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "How many times does this loop run?\nfor i in range(3): print(i)",
        "answer": "3 times (prints 0, 1, 2)",
        "explanation": "range(3) produces 0, 1, 2 — three values, so the loop body runs 3 times.",
        "hints": [
            "range(3) starts at 0 and stops before 3.",
            "Count: 0, 1, 2 — how many values?",
        ],
        "misconception_signals": ["ct.off_by_one_loop"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 16. LOOP BOUNDARIES — Output prediction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.loop_boundaries.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.loop_boundaries",
        "objective_id": "computational_thinking.loop_boundaries.obj.trace",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "How many times does range(1, 5) iterate?",
        "answer": "4 times (values 1, 2, 3, 4)",
        "explanation": "range(1, 5) starts at 1 (inclusive) and stops before 5 (exclusive): 1, 2, 3, 4 — four values.",
        "hints": [
            "Start is inclusive, stop is exclusive.",
            "List them: 1, 2, 3, 4 — count them.",
        ],
        "misconception_signals": ["ct.off_by_one_loop"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 17. COUNTERS AND ACCUMULATORS — Variable-state tracing
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.counters_accumulators.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.counters_accumulators",
        "objective_id": "computational_thinking.counters_accumulators.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace: total = 0; for x in [2, 3, 4]: total = total + x. Final total?",
        "answer": "9",
        "explanation": "total = 0 + 2 = 2, then 2 + 3 = 5, then 5 + 4 = 9.",
        "hints": [
            "Track total after each addition.",
            "Each x value is added to the running total.",
        ],
        "misconception_signals": ["ct.reset_accumulator_inside_loop", "ct.counter_vs_accumulator"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },
    {
        "id": "ct.obj.counters_accumulators.02",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.counters_accumulators",
        "objective_id": "computational_thinking.counters_accumulators.obj.diagnose",
        "type": "bug_identification",
        "format": "bug_identification",
        "difficulty": "medium",
        "question": "Find the bug:\ntotal = 0\nfor x in [1, 2, 3]:\n    total = 0\n    total = total + x\nprint(total)\nWhat is wrong and what does it print?",
        "answer": "Bug: total = 0 is inside the loop, resetting it each iteration. Prints 3 (only the last value).",
        "explanation": "Resetting total = 0 inside the loop means each iteration starts fresh. After the loop, total holds only 0 + 3 = 3.",
        "hints": [
            "Where is total initialized?",
            "Does total keep its value between iterations?",
        ],
        "misconception_signals": ["ct.reset_accumulator_inside_loop"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 18. NESTED ITERATION — Output prediction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.nested_iteration.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.nested_iteration",
        "objective_id": "computational_thinking.nested_iteration.obj.trace",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "How many print statements execute?\nfor i in range(2):\n    for j in range(3):\n        print(i, j)",
        "answer": "6 prints",
        "explanation": "Outer runs 2 times. Inner runs 3 times for each outer iteration. 2 × 3 = 6 total prints.",
        "hints": [
            "Inner loop completes fully for each outer iteration.",
            "Multiply: 2 outer × 3 inner = ?",
        ],
        "misconception_signals": ["ct.nested_loop_iterations"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 19. FUNCTIONS AND DECOMPOSITION — Pseudocode construction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.functions_decomposition.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.functions_decomposition",
        "objective_id": "computational_thinking.functions_decomposition.obj.apply",
        "type": "pseudocode_construction",
        "format": "pseudocode_construction",
        "difficulty": "medium",
        "question": "Write pseudocode for a function that returns the larger of two numbers.",
        "answer": "FUNCTION max(a, b)\n    IF a > b THEN RETURN a\n    ELSE RETURN b\nEND FUNCTION",
        "explanation": "Compare a and b, return the larger one.",
        "hints": [
            "Use IF to compare the two inputs.",
            "Return the winner of the comparison.",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 20. PARAMETERS AND RETURN VALUES — MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.parameters_return.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.parameters_return",
        "objective_id": "computational_thinking.parameters_return.obj.trace",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "def double(x): return x * 2; result = double(5); what is result?",
        "options": ["5", "10", "None", "Error"],
        "correct_index": 1,
        "answer": "10",
        "explanation": "double(5) returns 5 * 2 = 10. result captures the return value.",
        "hints": [
            "What does the function return?",
            "Is the return value stored?",
        ],
        "misconception_signals": ["ct.ignore_returned_value", "ct.parameters_vs_arguments"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 21. SCOPE AND STATE CHANGES — MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.scope_state.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.scope_state",
        "objective_id": "computational_thinking.scope_state.obj.trace",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "def f(): x = 5; def g(): print(x); Can g access x?",
        "options": ["Yes, always", "No, x is local to f", "Only if g is inside f", "Sometimes"],
        "correct_index": 1,
        "answer": "No, x is local to f",
        "explanation": "x is defined inside f and is local to f. g cannot see f's local variables.",
        "hints": [
            "Where is x defined?",
            "Can code outside a function see its local variables?",
        ],
        "misconception_signals": ["ct.functions_share_locals"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 22. PSEUDOCODE — Pseudocode construction
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.pseudocode.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.pseudocode",
        "objective_id": "computational_thinking.pseudocode.obj.construct",
        "type": "pseudocode_construction",
        "format": "pseudocode_construction",
        "difficulty": "medium",
        "question": "Write pseudocode to check if a number is even or odd.",
        "answer": "FUNCTION is_even(n)\n    IF n % 2 == 0 THEN RETURN 'even'\n    ELSE RETURN 'odd'\nEND FUNCTION",
        "explanation": "Use modulo 2: remainder 0 means even, remainder 1 means odd.",
        "hints": [
            "What operation checks divisibility by 2?",
            "Use IF to branch on the result.",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 23. FLOWCHARTS — Flowchart interpretation
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.flowcharts.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.flowcharts",
        "objective_id": "computational_thinking.flowcharts.obj.order",
        "type": "code_ordering",
        "format": "flowchart_interpretation",
        "difficulty": "easy",
        "question": "Order these flowchart steps: (1) Print result (2) Start (3) Compute answer (4) Input data (5) End",
        "answer": ["2", "4", "3", "1", "5"],
        "explanation": "Flowcharts run Start → Input → Process/Compute → Output/Print → End.",
        "hints": [
            "What comes first in any process?",
            "You need data before you can compute.",
            "You print after computing, then end.",
        ],
        "misconception_signals": ["flowcharts and pseudocode are unrelated"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 24. DRY RUNNING AND TRACING — Variable-state tracing
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.dry_running.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.dry_running",
        "objective_id": "computational_thinking.dry_running.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace: n = 4; while n > 0: print(n); n = n - 1. What prints?",
        "answer": "4, 3, 2, 1",
        "explanation": "n=4 prints, n=3 prints, n=2 prints, n=1 prints, then n=0 stops loop.",
        "hints": [
            "Track n after each iteration.",
            "When does n > 0 become false?",
        ],
        "misconception_signals": ["ct.forget_loop_update", "ct.loop_termination_incorrect"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 25. DEBUGGING — Bug identification
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.debugging.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.debugging",
        "objective_id": "computational_thinking.debugging.obj.root_cause",
        "type": "bug_identification",
        "format": "bug_identification",
        "difficulty": "medium",
        "question": "Find the bug:\nx = 10\nif x == 10: print('yes')\nelse: print('no')\nIt prints 'no'. Why?",
        "answer": "Bug: x == 10 uses comparison (correct), but if the student wrote x = 10 (assignment), x would be reassigned. Actually x == 10 is True, so it should print 'yes'. If it prints 'no', the condition is likely x != 10 or x = 10 was intended as comparison but written as assignment.",
        "explanation": "The likely bug is using = (assignment) instead of == (comparison), or a wrong operator.",
        "hints": [
            "Check the comparison operator in the if condition.",
            "Is = being used where == is needed?",
        ],
        "misconception_signals": ["ct.assignment_equality"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 26. TEST-CASE CONSTRUCTION — Missing-condition / test design
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.test_case_construction.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.test_case_construction",
        "objective_id": "computational_thinking.test_case_construction.obj.design",
        "type": "short_answer",
        "format": "test_case_design",
        "difficulty": "medium",
        "question": "For a function that returns the maximum of a list, list 3 test cases including edge cases.",
        "answer": "[1, 2, 3] → 3 (typical), [5] → 5 (single element), [] → None/error (empty), [-5, -2, -10] → -2 (negatives)",
        "explanation": "Test typical, single-element, empty, and negative-number cases.",
        "hints": [
            "What is the simplest non-empty list?",
            "What happens with an empty list?",
            "What if all numbers are negative?",
        ],
        "misconception_signals": ["ct.ignore_empty_inputs", "ct.ignore_boundary_conditions"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 27. BOUNDARY CONDITIONS — Boundary-case analysis
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.boundary_conditions.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.boundary_conditions",
        "objective_id": "computational_thinking.boundary_conditions.obj.analyze",
        "type": "short_answer",
        "format": "boundary_case_analysis",
        "difficulty": "medium",
        "question": "For a loop processing list indices 0 to len-1, what are the boundary indices?",
        "answer": "First index = 0, last index = len-1. Also test empty list (len=0) and single element (len=1).",
        "explanation": "Boundary conditions are the first and last valid indices, plus empty and single-element edge cases.",
        "hints": [
            "What is the smallest valid index?",
            "What is the largest valid index?",
            "What if the list has no elements?",
        ],
        "misconception_signals": ["ct.ignore_boundary_conditions", "ct.off_by_one_loop"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 28. ALGORITHM CORRECTNESS — Conceptual MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.algorithm_correctness.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.algorithm_correctness",
        "objective_id": "computational_thinking.algorithm_correctness.obj.verify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Passing one test case proves an algorithm is correct:",
        "options": ["True", "False", "Only for easy problems", "Only with hard inputs"],
        "correct_index": 1,
        "answer": "False",
        "explanation": "One test covers one scenario. Correctness requires testing typical, edge, and boundary cases.",
        "hints": [
            "Can one input represent all possible inputs?",
            "What inputs might reveal different behavior?",
        ],
        "misconception_signals": ["ct.one_test_proves_correctness"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 29. INVARIANTS — Conceptual MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.invariants.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.invariants",
        "objective_id": "computational_thinking.invariants.obj.identify",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "An invariant in a loop is:",
        "options": [
            "A value that changes every iteration",
            "A condition that stays true before and after each iteration",
            "The loop counter",
            "The loop exit condition",
        ],
        "correct_index": 1,
        "answer": "A condition that stays true before and after each iteration",
        "explanation": "An invariant is a property that holds at the start of every iteration and after each iteration, helping prove correctness.",
        "hints": [
            "What stays the same throughout the loop?",
            "A property that is always true at the loop checkpoint.",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 30. INTRODUCTORY TIME AND SPACE COMPLEXITY — Conceptual MCQ
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.time_space_complexity.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.time_space_complexity",
        "objective_id": "computational_thinking.time_space_complexity.obj.estimate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "A loop that runs n times, doing constant work each time, has complexity:",
        "options": ["O(1)", "O(n)", "O(n²)", "O(log n)"],
        "correct_index": 1,
        "answer": "O(n)",
        "explanation": "n iterations × constant work = linear growth, O(n).",
        "hints": [
            "How many times does the body run as n grows?",
            "Each iteration does the same amount of work.",
        ],
        "misconception_signals": ["ct.nested_loops_always_quadratic"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },
    {
        "id": "ct.obj.time_space_complexity.02",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.time_space_complexity",
        "objective_id": "computational_thinking.time_space_complexity.obj.estimate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Nested loops where outer runs n times and inner runs n times have complexity:",
        "options": ["O(n)", "O(n²)", "O(log n)", "O(1)"],
        "correct_index": 1,
        "answer": "O(n²)",
        "explanation": "n outer × n inner = n² total iterations, quadratic growth.",
        "hints": [
            "Multiply outer count by inner count.",
            "n × n = ?",
        ],
        "misconception_signals": ["ct.nested_loops_always_quadratic"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 31. COMPARING ALTERNATIVE SOLUTIONS — Algorithm comparison
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.comparing_alternatives.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.comparing_alternatives",
        "objective_id": "computational_thinking.comparing_alternatives.obj.compare",
        "type": "short_answer",
        "format": "algorithm_comparison",
        "difficulty": "medium",
        "question": "Compare linear search vs binary search for a sorted list of 1000 items. Which is faster and why?",
        "answer": "Binary search is faster: O(log n) ≈ 10 steps vs linear O(n) = 1000 steps worst case. Binary search halves the search space each step.",
        "explanation": "Binary search eliminates half the remaining items per comparison. Linear search checks each item one by one.",
        "hints": [
            "How many items does linear search check in the worst case?",
            "How does binary search reduce the search space?",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # 32. APPLYING TO UNFAMILIAR PROBLEMS — Unfamiliar problem-solving
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "ct.obj.applying_to_unfamiliar.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.applying_to_unfamiliar",
        "objective_id": "computational_thinking.applying_to_unfamiliar.obj.solve",
        "type": "short_answer",
        "format": "unfamiliar_problem_solving",
        "difficulty": "hard",
        "question": "You have 8 identical-looking coins, one is counterfeit and weighs less. Using a balance scale, find the counterfeit in 2 weighings. Describe your approach.",
        "answer": "Divide into 3 groups (3, 3, 2). Weigh group A vs group B. If equal, counterfeit is in group C (weigh 2 coins). If A lighter, counterfeit in A (weigh 2 of 3). If B lighter, counterfeit in B (weigh 2 of 3). Second weighing identifies the light coin.",
        "explanation": "Divide-and-conquer / decision tree. Each weighing has 3 outcomes, so 2 weighings give 3^2 = 9 outcomes, enough for 8 coins.",
        "hints": [
            "Split coins into groups, not one-by-one.",
            "Each weighing has 3 possible results.",
            "How many coins can you distinguish with 2 weighings?",
        ],
        "misconception_signals": ["ct.input_size_vs_value"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETEST QUESTIONS — Different from diagnostic questions for misconception resolution
    # Never reuse the same question for diagnosis and independent retesting.
    # ════════════════════════════════════════════════════════════════════════════

    {
        "id": "ct.retest.variables_state.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.variables_state",
        "objective_id": "computational_thinking.variables_state.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace: a = 7; b = a; a = 3; b = 9. What are the final values of a and b?",
        "answer": "a = 3, b = 9",
        "explanation": "b = a copies 7 into b. a = 3 changes only a. b = 9 changes only b. Final: a = 3, b = 9.",
        "hints": [
            "Track a and b after each assignment.",
            "Does changing a after b = a affect b?",
        ],
        "misconception_signals": ["ct.assignment_equality", "ct.variable_permanent_first_value"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retest",
    },
    {
        "id": "ct.retest.loop_boundaries.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.loop_boundaries",
        "objective_id": "computational_thinking.loop_boundaries.obj.trace",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "How many times does range(2, 8) iterate? What values does it produce?",
        "answer": "6 times (values 2, 3, 4, 5, 6, 7)",
        "explanation": "range(2, 8) starts at 2 (inclusive) and stops before 8 (exclusive): 2, 3, 4, 5, 6, 7 — six values.",
        "hints": [
            "Start is inclusive, stop is exclusive.",
            "List them: 2, 3, 4, 5, 6, 7 — count them.",
        ],
        "misconception_signals": ["ct.off_by_one_loop"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retest",
    },
    {
        "id": "ct.retest.counters_accumulators.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.counters_accumulators",
        "objective_id": "computational_thinking.counters_accumulators.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace: total = 0; for x in [5, 10, 15]: total = total + x. Final total?",
        "answer": "30",
        "explanation": "total = 0 + 5 = 5, then 5 + 10 = 15, then 15 + 15 = 30.",
        "hints": [
            "Track total after each addition.",
            "Each x value is added to the running total.",
        ],
        "misconception_signals": ["ct.reset_accumulator_inside_loop", "ct.counter_vs_accumulator"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retest",
    },
    {
        "id": "ct.retest.boolean_logic.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.boolean_logic",
        "objective_id": "computational_thinking.boolean_logic.obj.evaluate",
        "type": "mcq",
        "format": "boolean_evaluation",
        "difficulty": "medium",
        "question": "What is NOT (False AND True)?",
        "options": ["True", "False", "None", "Error"],
        "correct_index": 0,
        "answer": "True",
        "explanation": "False AND True = False. NOT False = True.",
        "hints": [
            "Evaluate inside parentheses first.",
            "Then apply NOT to the result.",
        ],
        "misconception_signals": ["ct.boolean_negation_incorrect", "ct.and_or_incorrect"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retest",
    },
    {
        "id": "ct.retest.short_circuit.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.short_circuit",
        "objective_id": "computational_thinking.short_circuit.obj.evaluate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "In True OR expensive_check(), does expensive_check() run?",
        "options": ["Yes, always", "No, it is short-circuited", "Only if True is false", "Randomly"],
        "correct_index": 1,
        "answer": "No, it is short-circuited",
        "explanation": "OR short-circuits: if the left side is True, the whole expression is True regardless of the right side. The right side is never evaluated.",
        "hints": [
            "OR stops at the first True.",
            "If the result is already determined, do we need the rest?",
        ],
        "misconception_signals": ["ct.short_circuit_misunderstood"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retest",
    },
    {
        "id": "ct.retest.nested_iteration.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.nested_iteration",
        "objective_id": "computational_thinking.nested_iteration.obj.trace",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "How many print statements execute?\nfor i in range(3):\n    for j in range(4):\n        print(i, j)",
        "answer": "12 prints",
        "explanation": "Outer runs 3 times. Inner runs 4 times for each outer iteration. 3 × 4 = 12 total prints.",
        "hints": [
            "Inner loop completes fully for each outer iteration.",
            "Multiply: 3 outer × 4 inner = ?",
        ],
        "misconception_signals": ["ct.nested_loop_iterations"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retest",
    },
    {
        "id": "ct.retest.functions_decomposition.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.functions_decomposition",
        "objective_id": "computational_thinking.functions_decomposition.obj.apply",
        "type": "pseudocode_construction",
        "format": "pseudocode_construction",
        "difficulty": "medium",
        "question": "Write pseudocode for a function that returns true if a number is positive, false otherwise.",
        "answer": "FUNCTION is_positive(n)\n    IF n > 0 THEN RETURN true\n    ELSE RETURN false\nEND FUNCTION",
        "explanation": "Compare n to 0, return true if greater, false otherwise.",
        "hints": [
            "Use IF to compare the input to 0.",
            "Return true for positive, false for not positive.",
        ],
        "misconception_signals": [],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retest",
    },
    {
        "id": "ct.retest.scope_state.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.scope_state",
        "objective_id": "computational_thinking.scope_state.obj.trace",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "def outer(): x = 10; def inner(): print(x); Can inner access x?",
        "options": ["Yes, always", "No, x is local to outer", "Only if inner is called inside outer", "Sometimes"],
        "correct_index": 1,
        "answer": "No, x is local to outer",
        "explanation": "x is defined inside outer and is local to outer. inner cannot see outer's local variables.",
        "hints": [
            "Where is x defined?",
            "Can code outside a function see its local variables?",
        ],
        "misconception_signals": ["ct.functions_share_locals"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retest",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # TRANSFER QUESTIONS — Unfamiliar contexts requiring application of CT skills
    # ════════════════════════════════════════════════════════════════════════════

    {
        "id": "ct.transfer.variables_state.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.variables_state",
        "objective_id": "computational_thinking.variables_state.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "hard",
        "question": "A temperature converter: c = 25; f = c * 9 / 5 + 32; c = 30; f = c * 9 / 5 + 32. What are the two Fahrenheit values computed?",
        "answer": "First f = 77, second f = 86",
        "explanation": "First: f = 25 * 9 / 5 + 32 = 45 + 32 = 77. Then c = 30. Second: f = 30 * 9 / 5 + 32 = 54 + 32 = 86.",
        "hints": [
            "Compute the first f before c changes.",
            "Then recompute f with the new c value.",
        ],
        "misconception_signals": ["ct.assignment_permanent_relationship"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "transfer",
    },
    {
        "id": "ct.transfer.loop_boundaries.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.loop_boundaries",
        "objective_id": "computational_thinking.loop_boundaries.obj.trace",
        "type": "short_answer",
        "format": "boundary_case_analysis",
        "difficulty": "hard",
        "question": "A page has 50 items. You show 10 items per page. How many pages do you need? What is the last page's item count?",
        "answer": "5 pages needed (50 / 10 = 5). Last page has 10 items (items 41-50).",
        "explanation": "50 items ÷ 10 per page = 5 pages exactly. Boundary: last page starts at index 40 (0-based) and has 10 items.",
        "hints": [
            "Divide total items by items per page.",
            "Check if division is exact or if there's a remainder.",
        ],
        "misconception_signals": ["ct.off_by_one_loop", "ct.ignore_boundary_conditions"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "transfer",
    },
    {
        "id": "ct.transfer.counters_accumulators.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.counters_accumulators",
        "objective_id": "computational_thinking.counters_accumulators.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "hard",
        "question": "Track both count and total: count = 0; total = 0; for x in [3, 7, 2, 8]: count = count + 1; total = total + x. Final count and total?",
        "answer": "count = 4, total = 20",
        "explanation": "count increments by 1 four times = 4. total = 3 + 7 + 2 + 8 = 20.",
        "hints": [
            "Track both variables separately.",
            "count tracks how many items, total tracks the sum.",
        ],
        "misconception_signals": ["ct.counter_vs_accumulator"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "transfer",
    },
    {
        "id": "ct.transfer.boolean_logic.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.boolean_logic",
        "objective_id": "computational_thinking.boolean_logic.obj.evaluate",
        "type": "mcq",
        "format": "boolean_evaluation",
        "difficulty": "hard",
        "question": "A user gets a discount if (is_member AND purchase > 50) OR is_vip. is_member=True, purchase=30, is_vip=False. Discount?",
        "options": ["Yes", "No"],
        "correct_index": 1,
        "answer": "No",
        "explanation": "is_member AND purchase > 50 = True AND False = False. False OR is_vip (False) = False. No discount.",
        "hints": [
            "Evaluate purchase > 50 first: 30 > 50 is False.",
            "Then is_member AND False = False.",
            "Then False OR is_vip = False OR False = False.",
        ],
        "misconception_signals": ["ct.and_or_incorrect", "ct.short_circuit_misunderstood"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "transfer",
    },
    {
        "id": "ct.transfer.nested_iteration.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.nested_iteration",
        "objective_id": "computational_thinking.nested_iteration.obj.trace",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "hard",
        "question": "A seating chart has 6 rows with 4 seats each. How many seat assignments total?",
        "answer": "24 seat assignments",
        "explanation": "6 rows × 4 seats per row = 24 total seats. Outer loop (rows) runs 6 times, inner loop (seats) runs 4 times per row.",
        "hints": [
            "Multiply rows by seats per row.",
            "6 × 4 = ?",
        ],
        "misconception_signals": ["ct.nested_loop_iterations"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "transfer",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETENTION QUESTIONS — Delayed review for spaced repetition
    # ════════════════════════════════════════════════════════════════════════════

    {
        "id": "ct.retention.variables_state.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.variables_state",
        "objective_id": "computational_thinking.variables_state.obj.trace",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "easy",
        "question": "x = 100; x = 50. What is x?",
        "answer": "50",
        "explanation": "The last assignment wins. x is 50.",
        "hints": [
            "Reassignment replaces the previous value.",
        ],
        "misconception_signals": ["ct.variable_permanent_first_value"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retention",
    },
    {
        "id": "ct.retention.loop_boundaries.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.loop_boundaries",
        "objective_id": "computational_thinking.loop_boundaries.obj.trace",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "range(5) produces how many values?",
        "options": ["4", "5", "6", "0"],
        "correct_index": 1,
        "answer": "5",
        "explanation": "range(5) produces 0, 1, 2, 3, 4 — five values.",
        "hints": [
            "range(n) produces n values from 0 to n-1.",
        ],
        "misconception_signals": ["ct.off_by_one_loop"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retention",
    },
    {
        "id": "ct.retention.boolean_logic.01",
        "domain": "computational_thinking",
        "skill_id": "computational_thinking.boolean_logic",
        "objective_id": "computational_thinking.boolean_logic.obj.evaluate",
        "type": "mcq",
        "format": "boolean_evaluation",
        "difficulty": "easy",
        "question": "What is True OR False?",
        "options": ["True", "False"],
        "correct_index": 0,
        "answer": "True",
        "explanation": "OR requires at least one True. True OR False = True.",
        "hints": [
            "OR is true if either side is true.",
        ],
        "misconception_signals": ["ct.and_or_incorrect"],
        "trust_status": "unverified",
        "source_bank": "ct_questions",
        "purpose": "retention",
    },
]

CT_QUESTION_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in CT_QUESTIONS}


def get_ct_questions(skill_id: Optional[str] = None, limit: Optional[int] = None, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    """Get CT questions, optionally filtered by skill and/or purpose.

    Questions without a purpose field are treated as diagnostic.
    """
    result = CT_QUESTIONS
    if skill_id:
        result = [q for q in result if q.get("skill_id") == skill_id]
    if purpose:
        result = [
            q for q in result
            if q.get("purpose", "diagnostic") == purpose
        ]
    if limit:
        result = result[:limit]
    return result


def get_ct_question(question_id: str) -> Optional[Dict[str, Any]]:
    """Get a single CT question by ID."""
    return CT_QUESTION_BY_ID.get(question_id)


def get_ct_questions_by_objective(objective_id: str, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    """Get CT questions mapped to a learning objective."""
    result = [q for q in CT_QUESTIONS if q.get("objective_id") == objective_id]
    if purpose:
        result = [
            q for q in result
            if q.get("purpose", "diagnostic") == purpose
        ]
    return result


def get_ct_retest_questions(skill_id: str) -> List[Dict[str, Any]]:
    """Get retest questions for a skill (different from diagnostic questions)."""
    return get_ct_questions(skill_id=skill_id, purpose="retest")


def get_ct_transfer_questions(skill_id: str) -> List[Dict[str, Any]]:
    """Get transfer questions for a skill (unfamiliar contexts)."""
    return get_ct_questions(skill_id=skill_id, purpose="transfer")


def get_ct_retention_questions(skill_id: str) -> List[Dict[str, Any]]:
    """Get retention questions for a skill (delayed review)."""
    return get_ct_questions(skill_id=skill_id, purpose="retention")


__all__ = [
    "CT_QUESTIONS",
    "CT_QUESTION_BY_ID",
    "get_ct_questions",
    "get_ct_question",
    "get_ct_questions_by_objective",
    "get_ct_retest_questions",
    "get_ct_transfer_questions",
    "get_ct_retention_questions",
]
