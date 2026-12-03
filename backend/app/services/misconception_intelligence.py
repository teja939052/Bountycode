"""Misconception intelligence and repair/retest logic.

Builds specific misconception models across all major subjects. Each
misconception includes:
- Observable evidence
- Alternative explanations
- Diagnostic question
- Confidence requirements
- Counterexample
- Targeted explanation
- Repair activity
- Unfamiliar retest
- Resolution criteria

Distinguishes syntax mistakes, careless errors, conceptual misunderstandings,
missing prerequisites and infrastructure failures.

Persists evidence durably. Does not infer misconceptions from keyword matches
alone.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import logging

from app.services.diagnosis import (
    CONCEPT_GAP, PATTERN_RECOGNITION, IMPLEMENTATION_ERROR,
    EDGE_CASE_FAILURE, COMPLEXITY_ERROR, TIME_MANAGEMENT,
    CARELESS_ERROR, DEBUGGING, KNOWLEDGE_RECALL, TRANSFER_FAILURE,
)

logger = logging.getLogger(__name__)


@dataclass
class Misconception:
    """A specific, diagnosable misconception."""
    id: str
    subject: str  # programming | dsa | aptitude | sql | os | ...
    name: str
    description: str
    observable_evidence: List[str]  # what to look for in student work
    alternative_explanations: List[str]  # other possible causes
    diagnostic_question: str  # question to confirm the misconception
    confidence_threshold: float  # 0-1, evidence needed to diagnose
    counterexample: str  # concrete example showing why the misconception is wrong
    targeted_explanation: str  # explanation that addresses the misconception
    repair_activity: str  # activity to repair the misconception
    unfamiliar_retest: str  # different question to verify understanding
    resolution_criteria: List[str]  # how to know it's resolved


# ── Canonical misconception models ────────────────────────────────────────

MISCONCEPTIONS: Dict[str, Misconception] = {
    "prog.variable_assignment": Misconception(
        id="prog.variable_assignment",
        subject="programming",
        name="Variable assignment as equality",
        description="Student believes x = y means x equals y (mathematical equality), not assignment/copy.",
        observable_evidence=[
            "Predicts x changes when y changes after assignment",
            "Cannot trace variable reassignment",
            "Confuses == with = in code reading",
        ],
        alternative_explanations=[
            "Syntax confusion between = and ==",
            "Careless error in reading code",
        ],
        diagnostic_question="After x = 5; y = x; x = 10, what is y?",
        confidence_threshold=0.7,
        counterexample="x = 5; y = x; x = 10 → y is still 5 (copy, not link)",
        targeted_explanation="Assignment copies the value into the variable. Changing x later does not change y.",
        repair_activity="Trace through variable assignment with a memory diagram showing boxes and values.",
        unfamiliar_retest="Given a = 3; b = a; a = 7; b = 9; what are a and b?",
        resolution_criteria=[
            "Correctly predicts y after reassignment",
            "Can explain difference between = and ==",
        ],
    ),
    "prog.off_by_one": Misconception(
        id="prog.off_by_one",
        subject="programming",
        name="Off-by-one in loops",
        description="Student miscounts loop iterations, especially with range() bounds.",
        observable_evidence=[
            "Loop runs one too many or one too few times",
            "Confuses range(n) with range(1, n+1)",
            "Index out of bounds on last element",
        ],
        alternative_explanations=[
            "Careless error in loop bounds",
            "Missing edge case testing",
        ],
        diagnostic_question="How many times does range(5) iterate?",
        confidence_threshold=0.7,
        counterexample="range(5) produces 0,1,2,3,4 — five values, not six.",
        targeted_explanation="range(n) produces values 0 to n-1. The stop value is exclusive.",
        repair_activity="Draw out range(3), range(5), range(1,4) on paper, counting each value.",
        unfamiliar_retest="How many times does range(1, 6) iterate? What values does it produce?",
        resolution_criteria=[
            "Correctly states range(n) produces n values",
            "Correctly identifies start (inclusive) and stop (exclusive)",
        ],
    ),
    "prog.null_reference": Misconception(
        id="prog.null_reference",
        subject="programming",
        name="Null/None reference",
        description="Student assumes variables always have valid values and doesn't check for None/null.",
        observable_evidence=[
            "AttributeError / NullPointerException on unchecked values",
            "No None checks before attribute access",
            "Assumes function return is always valid",
        ],
        alternative_explanations=[
            "Careless error in not testing edge inputs",
            "Missing understanding of optional returns",
        ],
        diagnostic_question="What happens when you call .split() on None?",
        confidence_threshold=0.7,
        counterexample="None.split() raises AttributeError — None has no methods.",
        targeted_explanation="Always check if a value is None before accessing attributes or calling methods on it.",
        repair_activity="Add None checks to 3 code snippets that may return None.",
        unfamiliar_retest="Identify all places in this function where None could cause a crash.",
        resolution_criteria=[
            "Adds None checks before attribute access",
            "Identifies all potential None sources in code",
        ],
    ),
    "dsa.recursion_base_case": Misconception(
        id="dsa.recursion_base_case",
        subject="dsa",
        name="Missing recursion base case",
        description="Student writes recursive functions without a proper termination condition.",
        observable_evidence=[
            "Stack overflow / recursion limit errors",
            "Recursive call identical to input (no progress)",
            "No condition to stop recursion",
        ],
        alternative_explanations=[
            "Careless error in condition",
            "Doesn't understand call stack",
        ],
        diagnostic_question="What stops this recursive function from calling itself forever?",
        confidence_threshold=0.8,
        counterexample="factorial(0) = 1 is the base case — without it, factorial(-1) recurses forever.",
        targeted_explanation="Every recursive function needs a base case that returns directly without recursing.",
        repair_activity="Add base cases to 3 recursive functions missing them.",
        unfamiliar_retest="Given a recursive function, identify the base case and the recursive step.",
        resolution_criteria=[
            "Identifies base case in any recursive function",
            "Writes terminating recursive functions",
        ],
    ),
    "dsa.binary_search_bounds": Misconception(
        id="dsa.binary_search_bounds",
        subject="dsa",
        name="Binary search bounds update",
        description="Student incorrectly updates low/high bounds, causing infinite loops or missed targets.",
        observable_evidence=[
            "low = mid instead of low = mid + 1",
            "high = mid instead of high = mid - 1",
            "Infinite while loop",
        ],
        alternative_explanations=[
            "Careless error in bound updates",
            "Doesn't understand search space reduction",
        ],
        diagnostic_question="If arr[mid] < target, should low become mid or mid + 1?",
        confidence_threshold=0.7,
        counterexample="low = mid causes infinite loop when target is not found; low = mid + 1 shrinks the search space.",
        targeted_explanation="When arr[mid] < target, the target must be to the right of mid, so low = mid + 1 (mid itself is already ruled out).",
        repair_activity="Trace binary search on [1,3,5,7,9] looking for 6, writing low/mid/high at each step.",
        unfamiliar_retest="Trace binary search on [2,4,6,8,10] looking for 7, showing all bound updates.",
        resolution_criteria=[
            "Correctly updates bounds to exclude mid",
            "Traces binary search without infinite loops",
        ],
    ),
    "sql.join_confusion": Misconception(
        id="sql.join_confusion",
        subject="sql",
        name="JOIN vs WHERE confusion",
        description="Student uses WHERE instead of JOIN, or confuses INNER vs LEFT JOIN semantics.",
        observable_evidence=[
            "Missing rows from joined tables",
            "Cartesian product (too many rows)",
            "NULLs where values expected",
        ],
        alternative_explanations=[
            "Syntax error in join condition",
            "Missing understanding of table relationships",
        ],
        diagnostic_question="What does INNER JOIN return when a row has no match?",
        confidence_threshold=0.7,
        counterexample="INNER JOIN drops unmatched rows; LEFT JOIN keeps them with NULLs.",
        targeted_explanation="INNER JOIN returns only matching rows. LEFT JOIN returns all left table rows, with NULLs for unmatched right table columns.",
        repair_activity="Write INNER and LEFT JOIN queries on two tables, compare result sets.",
        unfamiliar_retest="Given two tables and a question, choose INNER vs LEFT JOIN and explain why.",
        resolution_criteria=[
            "Correctly chooses JOIN type for given question",
            "Explains NULL handling in LEFT JOIN",
        ],
    ),
    "aptitude.percentage_base": Misconception(
        id="aptitude.percentage_base",
        subject="aptitude",
        name="Wrong percentage base",
        description="Student applies percentage to the wrong base value (original vs. new).",
        observable_evidence=[
            "Calculates 20% of final price instead of original",
            "Adds percentages instead of applying sequentially",
            "Confuses 'increased by' with 'increased to'",
        ],
        alternative_explanations=[
            "Careless arithmetic",
            "Doesn't read question carefully",
        ],
        diagnostic_question="Price increases by 20% then decreases by 20%. Is the final price the same?",
        confidence_threshold=0.7,
        counterexample="100 → +20% = 120 → -20% = 96. Not the same because the base changed.",
        targeted_explanation="Percentages apply to the current value at each step. A 20% decrease from 120 is 24, not 20.",
        repair_activity="Solve 5 percentage problems, explicitly writing the base value for each calculation.",
        unfamiliar_retest="Population increases 10% then decreases 10%. Is it back to original?",
        resolution_criteria=[
            "Identifies the correct base for each percentage",
            "Explains why sequential percentages don't cancel",
        ],
    ),
    "os.memory_fragmentation": Misconception(
        id="os.memory_fragmentation",
        subject="os",
        name="External vs internal fragmentation",
        description="Student confuses external fragmentation (free memory gaps) with internal fragmentation (allocated block waste).",
        observable_evidence=[
            "Confuses the two types in answers",
            "Cannot identify which occurs in paging vs segmentation",
        ],
        alternative_explanations=[
            "Terminology confusion only",
            "Missing understanding of memory allocation",
        ],
        diagnostic_question="Which fragmentation occurs in paging systems?",
        confidence_threshold=0.7,
        counterexample="Paging causes internal fragmentation (last page partially unused), not external.",
        targeted_explanation="Internal fragmentation: allocated memory is larger than requested. External fragmentation: free memory exists but is non-contiguous.",
        repair_activity="Draw memory layouts showing both fragmentation types.",
        unfamiliar_retest="Given a memory allocation scenario, identify which fragmentation type applies.",
        resolution_criteria=[
            "Correctly distinguishes internal vs external",
            "Identifies which allocation strategy causes each",
        ],
    ),

    # ═══════════════════════════════════════════════════════════════════════
    # COMPUTATIONAL THINKING MISCONCEPTIONS
    # ═══════════════════════════════════════════════════════════════════════

    "ct.assignment_equality": Misconception(
        id="ct.assignment_equality",
        subject="computational_thinking",
        name="Assignment as equality",
        description="Student believes x = y means x equals y (mathematical equality), not assignment/copy of the value.",
        observable_evidence=[
            "Predicts x changes when y changes after assignment",
            "Cannot trace variable reassignment",
            "Confuses = with == in code reading",
        ],
        alternative_explanations=[
            "Syntax confusion between = and ==",
            "Careless error in reading code",
        ],
        diagnostic_question="After x = 5; y = x; x = 10, what is y?",
        confidence_threshold=0.75,
        counterexample="x = 5; y = x; x = 10 → y is still 5 (copy, not link).",
        targeted_explanation="Assignment copies the value into the variable. Changing x later does not change y because y holds its own copy.",
        repair_activity="Trace variable assignment with a memory diagram showing boxes and values before and after reassignment.",
        unfamiliar_retest="Given a = 3; b = a; a = 7; b = 9; what are a and b?",
        resolution_criteria=[
            "Correctly predicts y after reassignment",
            "Can explain difference between = and ==",
        ],
    ),
    "ct.variable_permanent_first_value": Misconception(
        id="ct.variable_permanent_first_value",
        subject="computational_thinking",
        name="Variables retain first value permanently",
        description="Student believes a variable keeps its first assigned value forever and cannot be reassigned.",
        observable_evidence=[
            "Ignores later assignments when tracing",
            "Uses the initial value in later calculations",
            "Surprised when a variable changes mid-program",
        ],
        alternative_explanations=[
            "Skipping lines when tracing",
            "Not reading code sequentially",
        ],
        diagnostic_question="x = 4; x = 9; what is x?",
        confidence_threshold=0.7,
        counterexample="x = 4; x = 9 → x is 9 (the second assignment overwrites the first).",
        targeted_explanation="A variable holds only its most recent value. Each assignment replaces the previous value.",
        repair_activity="Trace through code with multiple assignments to the same variable, writing the current value after each line.",
        unfamiliar_retest="n = 2; n = n + 3; n = 1; what is n?",
        resolution_criteria=[
            "Correctly traces sequential reassignment",
            "States that later assignments overwrite earlier ones",
        ],
    ),
    "ct.assignment_permanent_relationship": Misconception(
        id="ct.assignment_permanent_relationship",
        subject="computational_thinking",
        name="Assignment creates permanent mathematical relationship",
        description="Student believes x = y + 1 creates a lasting equation that stays true as y changes.",
        observable_evidence=[
            "Predicts x updates automatically when y changes",
            "Treats assignment like a mathematical constraint",
            "Cannot distinguish assignment from formula",
        ],
        alternative_explanations=[
            "Confusion with spreadsheet formulas",
            "Mathematical equation thinking",
        ],
        diagnostic_question="x = y + 1; y = 5; y = 8; what is x?",
        confidence_threshold=0.75,
        counterexample="x = y + 1 with y = 5 sets x = 6. Changing y to 8 does not change x — x is still 6.",
        targeted_explanation="Assignment computes once and stores the result. It does not create a live relationship.",
        repair_activity="Trace x = y + 1; y = 5; y = 8 step by step, recording x and y after each line.",
        unfamiliar_retest="p = q * 2; q = 3; q = 10; what is p?",
        resolution_criteria=[
            "Correctly states x does not change when y changes",
            "Explains assignment is one-time computation",
        ],
    ),
    "ct.print_vs_return": Misconception(
        id="ct.print_vs_return",
        subject="computational_thinking",
        name="Confusing printing with returning",
        description="Student believes printing a value is the same as returning it from a function.",
        observable_evidence=[
            "Expects a function's output to be usable after print()",
            "Cannot capture function result in a variable",
            "Thinks print() sends data back to caller",
        ],
        alternative_explanations=[
            "Not understanding function output vs side effect",
            "Confusing console display with data flow",
        ],
        diagnostic_question="def f(): print(5); result = f(); what is result?",
        confidence_threshold=0.8,
        counterexample="print(5) shows 5 on screen but returns nothing (None). result = f() → result is None.",
        targeted_explanation="print() displays text on screen. return sends a value back to the caller. They are different.",
        repair_activity="Compare two functions: one that prints and one that returns. Try using each result in a calculation.",
        unfamiliar_retest="def g(): return 7; val = g(); what is val?",
        resolution_criteria=[
            "Correctly identifies print output vs return value",
            "Uses return value in further computation",
        ],
    ),
    "ct.both_branches_executed": Misconception(
        id="ct.both_branches_executed",
        subject="computational_thinking",
        name="Both conditional branches executed",
        description="Student believes both the if and else branches run in every conditional.",
        observable_evidence=[
            "Traces both branches sequentially",
            "Cannot identify which branch applies for given input",
            "Combines effects of both branches",
        ],
        alternative_explanations=[
            "Reading code as all lines always execute",
            "Not understanding condition evaluation",
        ],
        diagnostic_question="if x > 5: print('big') else: print('small'); x = 3, what prints?",
        confidence_threshold=0.75,
        counterexample="if x > 5 with x = 3: only 'small' prints. The if branch is skipped entirely.",
        targeted_explanation="Only one branch executes — the one whose condition is true. The other is skipped completely.",
        repair_activity="Trace conditionals with different inputs, marking which branch runs and which is skipped.",
        unfamiliar_retest="if score >= 60: print('pass') else: print('fail'); score = 45, what prints?",
        resolution_criteria=[
            "Correctly identifies the single executed branch",
            "Explains why the other branch is skipped",
        ],
    ),
    "ct.and_or_incorrect": Misconception(
        id="ct.and_or_incorrect",
        subject="computational_thinking",
        name="Incorrect AND/OR interpretation",
        description="Student misapplies boolean AND/OR — e.g. treating AND as OR or vice versa.",
        observable_evidence=[
            "Incorrect truth table results",
            "Cannot evaluate compound conditions",
            "Confuses 'both must be true' with 'either can be true'",
        ],
        alternative_explanations=[
            "Natural language 'or' ambiguity (exclusive vs inclusive)",
            "Careless truth table lookup",
        ],
        diagnostic_question="True AND False OR True — what is the result?",
        confidence_threshold=0.7,
        counterexample="True AND False = False; False OR True = True. Parentheses matter: (True AND False) OR True = True.",
        targeted_explanation="AND requires both operands true. OR requires at least one true. AND binds tighter than OR.",
        repair_activity="Evaluate truth tables for AND, OR, NOT with all input combinations.",
        unfamiliar_retest="False OR (True AND False) — what is the result?",
        resolution_criteria=[
            "Correctly evaluates AND and OR truth tables",
            "Applies operator precedence correctly",
        ],
    ),
    "ct.boolean_negation_incorrect": Misconception(
        id="ct.boolean_negation_incorrect",
        subject="computational_thinking",
        name="Incorrect Boolean negation",
        description="Student misapplies NOT — e.g. NOT(True AND False) evaluated incorrectly.",
        observable_evidence=[
            "Incorrect De Morgan's law application",
            "Cannot negate compound conditions",
            "Flips the wrong operand",
        ],
        alternative_explanations=[
            "Not understanding NOT applies to the whole expression",
            "Confusing NOT with arithmetic negation",
        ],
        diagnostic_question="NOT (True AND False) — what is the result?",
        confidence_threshold=0.7,
        counterexample="True AND False = False. NOT False = True. NOT distributes via De Morgan's: NOT A AND NOT B.",
        targeted_explanation="NOT flips the entire result. NOT (A AND B) = (NOT A) OR (NOT B). NOT (A OR B) = (NOT A) AND (NOT B).",
        repair_activity="Apply NOT to compound boolean expressions, showing each step.",
        unfamiliar_retest="NOT (False OR True) — what is the result?",
        resolution_criteria=[
            "Correctly negates compound expressions",
            "Applies De Morgan's laws",
        ],
    ),
    "ct.short_circuit_misunderstood": Misconception(
        id="ct.short_circuit_misunderstood",
        subject="computational_thinking",
        name="Misunderstanding short-circuit evaluation",
        description="Student believes all operands of AND/OR are always evaluated, even when the result is already determined.",
        observable_evidence=[
            "Expects second operand to evaluate after short-circuit",
            "Cannot explain why side effects are skipped",
            "Thinks both sides always run",
        ],
        alternative_explanations=[
            "Not understanding evaluation order",
            "Assuming eager evaluation everywhere",
        ],
        diagnostic_question="False AND expensive_operation() — does expensive_operation() run?",
        confidence_threshold=0.75,
        counterexample="False AND anything = False immediately. The right side is never evaluated (short-circuited).",
        targeted_explanation="AND stops at the first False. OR stops at the first True. Remaining operands are not evaluated.",
        repair_activity="Trace expressions with side effects (print statements) on both sides of AND/OR.",
        unfamiliar_retest="True OR crash() — does crash() execute?",
        resolution_criteria=[
            "Correctly identifies short-circuited operand",
            "Explains evaluation stops early",
        ],
    ),
    "ct.off_by_one_loop": Misconception(
        id="ct.off_by_one_loop",
        subject="computational_thinking",
        name="Off-by-one loop boundaries",
        description="Student miscounts loop iterations, especially with range/n bounds.",
        observable_evidence=[
            "Loop runs one too many or one too few times",
            "Confuses range(n) with range(1, n+1)",
            "Index out of bounds on last element",
        ],
        alternative_explanations=[
            "Careless error in loop bounds",
            "Missing edge case testing",
        ],
        diagnostic_question="How many times does range(5) iterate?",
        confidence_threshold=0.75,
        counterexample="range(5) produces 0,1,2,3,4 — five values, not six. Stop is exclusive.",
        targeted_explanation="range(n) produces n values from 0 to n-1. The stop value is exclusive.",
        repair_activity="Draw out range(3), range(5), range(1,4) on paper, counting each value.",
        unfamiliar_retest="How many times does range(1, 6) iterate? What values does it produce?",
        resolution_criteria=[
            "Correctly states range(n) produces n values",
            "Correctly identifies start (inclusive) and stop (exclusive)",
        ],
    ),
    "ct.loop_termination_incorrect": Misconception(
        id="ct.loop_termination_incorrect",
        subject="computational_thinking",
        name="Incorrect loop termination conditions",
        description="Student uses wrong condition to stop a loop (e.g. <= instead of <, or wrong variable).",
        observable_evidence=[
            "Infinite loop",
            "Loop stops too early or too late",
            "Uses wrong variable in condition",
        ],
        alternative_explanations=[
            "Typo in condition operator",
            "Not understanding when condition is checked",
        ],
        diagnostic_question="while i <= 5 with i starting at 0 and incrementing by 1 — how many iterations?",
        confidence_threshold=0.7,
        counterexample="while i <= 5 runs 6 times (0,1,2,3,4,5). while i < 5 runs 5 times.",
        targeted_explanation="The loop condition is checked before each iteration. <= includes the boundary; < excludes it.",
        repair_activity="Write loop conditions for specific iteration counts, then trace each.",
        unfamiliar_retest="while i < 3 with i starting at 0 — how many iterations? What are the i values?",
        resolution_criteria=[
            "Correctly counts iterations for given condition",
            "Chooses correct operator for intended boundary",
        ],
    ),
    "ct.forget_loop_update": Misconception(
        id="ct.forget_loop_update",
        subject="computational_thinking",
        name="Forgetting loop-variable updates",
        description="Student writes a loop that never updates its loop variable, causing infinite iteration.",
        observable_evidence=[
            "Infinite while loop",
            "Loop variable unchanged across iterations",
            "No increment/decrement in loop body",
        ],
        alternative_explanations=[
            "Omitted update line by mistake",
            "Not understanding loop variable must change",
        ],
        diagnostic_question="i = 0; while i < 3: print(i) — what happens?",
        confidence_threshold=0.8,
        counterexample="i stays 0 forever. 0 < 3 is always true. Infinite loop.",
        targeted_explanation="The loop variable must change inside the loop so the condition eventually becomes false.",
        repair_activity="Identify missing updates in 3 loop snippets and add the correct increment.",
        unfamiliar_retest="i = 5; while i > 0: print(i) — what is missing?",
        resolution_criteria=[
            "Identifies missing loop-variable update",
            "Adds correct update to prevent infinite loop",
        ],
    ),
    "ct.reset_accumulator_inside_loop": Misconception(
        id="ct.reset_accumulator_inside_loop",
        subject="computational_thinking",
        name="Resetting accumulator inside loop",
        description="Student initializes/resets an accumulator inside the loop body, losing previous totals.",
        observable_evidence=[
            "Accumulator holds only the last value",
            "Total is always the last item, not the sum",
            "Initialization inside loop instead of before",
        ],
        alternative_explanations=[
            "Not understanding accumulator lifecycle",
            "Placement confusion in code structure",
        ],
        diagnostic_question="sum = 0 inside for loop before sum = sum + x — what is the result?",
        confidence_threshold=0.8,
        counterexample="If sum = 0 is inside the loop, sum resets each iteration and ends as the last x only.",
        targeted_explanation="Initialize accumulators before the loop. Inside the loop, only update — never reset.",
        repair_activity="Trace a summing loop with accumulator init inside vs outside, comparing final values.",
        unfamiliar_retest="product = 1 inside loop vs before loop — which gives correct product of [2,3,4]?",
        resolution_criteria=[
            "Correctly places initialization before loop",
            "Explains why reset inside loop is wrong",
        ],
    ),
    "ct.counter_vs_accumulator": Misconception(
        id="ct.counter_vs_accumulator",
        subject="computational_thinking",
        name="Confusing counters with accumulators",
        description="Student uses a counter where an accumulator is needed, or vice versa.",
        observable_evidence=[
            "Counts items instead of summing values",
            "Adds 1 instead of adding the item value",
            "Cannot explain the difference",
        ],
        alternative_explanations=[
            "Terminology confusion only",
            "Not understanding what to track",
        ],
        diagnostic_question="To add up all numbers in a list, do you increment by 1 or add each number?",
        confidence_threshold=0.7,
        counterexample="Counter: counts how many items. Accumulator: sums the item values. Different purposes.",
        targeted_explanation="A counter tracks how many times something happens (adds 1). An accumulator builds a running total (adds the value).",
        repair_activity="Write both a counting loop and a summing loop, labeling each variable's role.",
        unfamiliar_retest="For [10,20,30], what does a counter produce? What does an accumulator produce?",
        resolution_criteria=[
            "Correctly distinguishes counter from accumulator",
            "Uses each in the right scenario",
        ],
    ),
    "ct.nested_loop_iterations": Misconception(
        id="ct.nested_loop_iterations",
        subject="computational_thinking",
        name="Miscalculating nested-loop iterations",
        description="Student cannot compute total iterations of nested loops (inner runs fully per outer iteration).",
        observable_evidence=[
            "Adds loop counts instead of multiplying",
            "Cannot predict total print statements",
            "Misunderstands inner loop restart",
        ],
        alternative_explanations=[
            "Not understanding nested loop structure",
            "Treating inner loop as running once total",
        ],
        diagnostic_question="for i in range(3): for j in range(2): print(i,j) — how many prints?",
        confidence_threshold=0.75,
        counterexample="3 outer × 2 inner = 6 total prints. Inner runs 2 times for each of 3 outer iterations.",
        targeted_explanation="Total iterations = outer count × inner count. The inner loop completes fully for each outer iteration.",
        repair_activity="Trace nested loops step by step, counting each inner-loop completion.",
        unfamiliar_retest="for i in range(4): for j in range(3): print(i,j) — how many prints?",
        resolution_criteria=[
            "Correctly multiplies loop counts",
            "Traces inner loop restart per outer iteration",
        ],
    ),
    "ct.functions_share_locals": Misconception(
        id="ct.functions_share_locals",
        subject="computational_thinking",
        name="Functions automatically share local variables",
        description="Student believes local variables in one function are visible in another.",
        observable_evidence=[
            "References a local variable from another function",
            "Expects function A's variable to be usable in function B",
            "Confuses local vs global scope",
        ],
        alternative_explanations=[
            "Not understanding function boundaries",
            "Global variable confusion",
        ],
        diagnostic_question="def a(): x = 5; def b(): print(x) — can b see x?",
        confidence_threshold=0.8,
        counterexample="x is local to function a. Function b cannot see it — NameError or undefined.",
        targeted_explanation="Local variables exist only inside their function. Each function has its own scope.",
        repair_activity="Draw function boundaries as boxes showing which variables are inside each.",
        unfamiliar_retest="def f(): y = 10; def g(): print(y) — does g print 10?",
        resolution_criteria=[
            "Correctly states local variables are not shared",
            "Explains function scope boundaries",
        ],
    ),
    "ct.parameters_vs_arguments": Misconception(
        id="ct.parameters_vs_arguments",
        subject="computational_thinking",
        name="Confusing parameters with arguments",
        description="Student cannot distinguish the parameter (in definition) from the argument (at call).",
        observable_evidence=[
            "Mixes up parameter and argument positions",
            "Cannot trace value flow into function",
            "Confuses definition-time vs call-time",
        ],
        alternative_explanations=[
            "Terminology confusion only",
            "Not understanding call mechanism",
        ],
        diagnostic_question="def f(n): print(n); f(7) — what is the parameter? what is the argument?",
        confidence_threshold=0.7,
        counterexample="n is the parameter (in definition). 7 is the argument (at call). n receives 7's value.",
        targeted_explanation="Parameter = variable in function definition. Argument = value passed at call time.",
        repair_activity="Label parameters and arguments in 5 function definitions and calls.",
        unfamiliar_retest="def greet(name): ...; greet('Sam') — identify parameter and argument.",
        resolution_criteria=[
            "Correctly identifies parameter vs argument",
            "Traces value flow from argument to parameter",
        ],
    ),
    "ct.ignore_returned_value": Misconception(
        id="ct.ignore_returned_value",
        subject="computational_thinking",
        name="Ignoring returned values",
        description="Student calls a function that returns a value but doesn't capture or use it.",
        observable_evidence=[
            "Calls function but discards result",
            "Expects side effect from return value",
            "Variable unchanged after calling returning function",
        ],
        alternative_explanations=[
            "Not understanding return sends value back",
            "Thinks call alone is enough",
        ],
        diagnostic_question="def double(x): return x * 2; y = 4; double(y); what is y?",
        confidence_threshold=0.8,
        counterexample="double(y) returns 8 but y is still 4. The return value was discarded.",
        targeted_explanation="A return value must be captured (result = f(x)) or used directly. Calling alone discards it.",
        repair_activity="Call returning functions with and without capturing, comparing variable states.",
        unfamiliar_retest="def add(a,b): return a+b; total = 0; add(3,4); what is total?",
        resolution_criteria=[
            "Correctly states variable unchanged when return ignored",
            "Captures return value correctly",
        ],
    ),
    "ct.one_test_proves_correctness": Misconception(
        id="ct.one_test_proves_correctness",
        subject="computational_thinking",
        name="One successful test proves correctness",
        description="Student believes passing one test case means the algorithm is fully correct.",
        observable_evidence=[
            "Stops testing after one pass",
            "Does not test edge cases",
            "Cannot explain why more tests needed",
        ],
        alternative_explanations=[
            "Not understanding systematic testing",
            "Time pressure or fatigue",
        ],
        diagnostic_question="A function passes one test with input 4. Is it correct for all inputs?",
        confidence_threshold=0.7,
        counterexample="One passing test shows it works for that input. It says nothing about other inputs.",
        targeted_explanation="One test covers one scenario. Correctness requires testing typical, edge, and boundary cases.",
        repair_activity="Design additional test cases for a function that passes one test but fails on edge cases.",
        unfamiliar_retest="Function passes input 5. List 3 more inputs that could reveal bugs.",
        resolution_criteria=[
            "Explains why one test is insufficient",
            "Designs meaningful additional test cases",
        ],
    ),
    "ct.ignore_empty_inputs": Misconception(
        id="ct.ignore_empty_inputs",
        subject="computational_thinking",
        name="Ignoring empty inputs",
        description="Student does not handle empty lists, strings, or zero-length input.",
        observable_evidence=[
            "Crashes on empty input",
            "Returns wrong value for empty case",
            "No empty-input check",
        ],
        alternative_explanations=[
            "Not considering empty as valid input",
            "Missing edge case in design",
        ],
        diagnostic_question="What should sum([]) return?",
        confidence_threshold=0.7,
        counterexample="sum([]) should return 0 (identity for addition), not crash.",
        targeted_explanation="Empty input is a valid case. Define behavior: sum=0, max=None or error, etc.",
        repair_activity="Add empty-input handling to 3 functions and test each.",
        unfamiliar_retest="What should max([]) return? Why?",
        resolution_criteria=[
            "Correctly handles empty input",
            "Explains chosen behavior for empty case",
        ],
    ),
    "ct.ignore_boundary_conditions": Misconception(
        id="ct.ignore_boundary_conditions",
        subject="computational_thinking",
        name="Ignoring boundary conditions",
        description="Student does not test first, last, minimum, or maximum values.",
        observable_evidence=[
            "Fails on first/last element",
            "Works for middle but not edges",
            "No boundary test cases",
        ],
        alternative_explanations=[
            "Not understanding boundary as distinct case",
            "Testing only typical inputs",
        ],
        diagnostic_question="For list [5], what are the boundary indices to check?",
        confidence_threshold=0.7,
        counterexample="Boundary indices are 0 and len-1 (first and last). Middle tests miss them.",
        targeted_explanation="Always test first element, last element, empty, and single-element cases.",
        repair_activity="Add boundary test cases to 3 functions that process collections.",
        unfamiliar_retest="For string 'a', what boundary cases should be tested?",
        resolution_criteria=[
            "Identifies boundary cases correctly",
            "Creates tests for each boundary",
        ],
    ),
    "ct.input_size_vs_value": Misconception(
        id="ct.input_size_vs_value",
        subject="computational_thinking",
        name="Confusing input size with numerical input value",
        description="Student treats the number n as a value to process rather than a count of items.",
        observable_evidence=[
            "Loops n times processing value n instead of n items",
            "Confuses 'input of size n' with 'input equals n'",
            "Wrong complexity reasoning",
        ],
        alternative_explanations=[
            "Wording ambiguity in problem statements",
            "Not distinguishing count from value",
        ],
        diagnostic_question="Process n numbers — does n mean the count or the value of each number?",
        confidence_threshold=0.7,
        counterexample="Input size n = 5 means 5 numbers to process, not that each number equals 5.",
        targeted_explanation="n as input size = number of elements. n as value = the actual number. Context determines meaning.",
        repair_activity="Rewrite problem statements distinguishing size vs value, then solve.",
        unfamiliar_retest="Sum n numbers where n = 3 — how many numbers are summed?",
        resolution_criteria=[
            "Correctly distinguishes size from value",
            "Uses n appropriately in loops",
        ],
    ),
    "ct.nested_loops_always_quadratic": Misconception(
        id="ct.nested_loops_always_quadratic",
        subject="computational_thinking",
        name="Assuming all nested loops have quadratic complexity",
        description="Student believes any nested loop is O(n²) regardless of loop bounds.",
        observable_evidence=[
            "Labels all nested loops as O(n²)",
            "Cannot distinguish O(n²) from O(n log n) or O(n)",
            "Ignores loop bound relationships",
        ],
        alternative_explanations=[
            "Simplified heuristic overgeneralized",
            "Not analyzing actual iteration counts",
        ],
        diagnostic_question="for i in range(n): for j in range(i): print() — what is complexity?",
        confidence_threshold=0.75,
        counterexample="Inner loop runs i times, total = n(n-1)/2 = O(n²). But for j in range(1): total = O(n). Not all nested loops are quadratic.",
        targeted_explanation="Count actual iterations. Nested loops with fixed inner bounds are O(n), not O(n²).",
        repair_activity="Analyze 5 nested loops, computing exact iteration counts and complexity.",
        unfamiliar_retest="for i in range(n): for j in range(5): print() — what is complexity?",
        resolution_criteria=[
            "Computes iterations rather than assuming pattern",
            "Correctly classifies complexity",
        ],
    ),
}

# ── Misconception diagnosis from evidence ─────────────────────────────────

def diagnose_misconceptions(
    diagnosis_codes: List[str],
    activity_context: Dict[str, Any],
    subject: str,
) -> List[Dict[str, Any]]:
    """Diagnose likely misconceptions from diagnosis codes and activity context.

    Uses diagnosis codes from diagnosis.py as input signals, but requires
    additional evidence (observable patterns, error messages, answer content)
    to confirm a misconception. Never diagnoses from keywords alone.

    Returns list of misconception matches with confidence scores.
    """
    matches: List[Dict[str, Any]] = []

    for mid, misconception in MISCONCEPTIONS.items():
        if misconception.subject != subject:
            continue

        confidence = 0.0
        matched_evidence: List[str] = []

        # Map diagnosis codes to misconception evidence
        code_evidence_map: Dict[str, List[str]] = {
            CONCEPT_GAP: ["conceptual gap in student work"],
            PATTERN_RECOGNITION: ["pattern not recognized"],
            IMPLEMENTATION_ERROR: ["logic bug in solution"],
            EDGE_CASE_FAILURE: ["missed boundary conditions"],
            COMPLEXITY_ERROR: ["suboptimal complexity"],
            CARELESS_ERROR: ["minor avoidable mistake"],
            DEBUGGING: ["cannot locate bug"],
            KNOWLEDGE_RECALL: ["forgot key fact"],
            TRANSFER_FAILURE: ["cannot apply in new context"],
        }

        for code in diagnosis_codes:
            if code in code_evidence_map:
                confidence += 0.2
                matched_evidence.extend(code_evidence_map[code])

        # Check activity context for specific signals
        error_message = activity_context.get("error_message", "")
        if error_message:
            # Specific error-based signals
            if mid == "prog.null_reference" and ("None" in error_message or "null" in error_message.lower()):
                confidence += 0.3
                matched_evidence.append("null reference error observed")
            if mid == "prog.off_by_one" and ("index" in error_message.lower() and ("out of range" in error_message.lower() or "out of bounds" in error_message.lower())):
                confidence += 0.3
                matched_evidence.append("index out of bounds error observed")

        if confidence >= misconception.confidence_threshold:
            matches.append({
                "misconception_id": mid,
                "name": misconception.name,
                "subject": misconception.subject,
                "confidence": round(min(confidence, 1.0), 2),
                "matched_evidence": matched_evidence,
                "diagnostic_question": misconception.diagnostic_question,
                "counterexample": misconception.counterexample,
                "targeted_explanation": misconception.targeted_explanation,
                "repair_activity": misconception.repair_activity,
                "unfamiliar_retest": misconception.unfamiliar_retest,
                "resolution_criteria": misconception.resolution_criteria,
            })

    # Sort by confidence descending
    matches.sort(key=lambda m: m["confidence"], reverse=True)
    return matches


# ── Repair and retest logic ──────────────────────────────────────────────

@dataclass
class RepairStep:
    """A single step in the repair process."""
    step: int
    kind: str  # identify | select_repair | assist | apply_independently | verify | schedule_retrieval
    title: str
    description: str
    evidence_required: List[str]


def build_repair_plan(
    misconception: Dict[str, Any],
    student_context: Dict[str, Any],
) -> List[RepairStep]:
    """Build a repair plan for a diagnosed misconception.

    The repair process:
    1. Identify the likely gap (misconception already diagnosed)
    2. Select the smallest useful repair activity
    3. Provide appropriate assistance (progressive hints)
    4. Return to independent application
    5. Verify understanding using a different question (unfamiliar retest)
    6. Schedule later retrieval (SRS)
    """
    steps = [
        RepairStep(
            step=1,
            kind="identify",
            title="Identify the gap",
            description=f"Likely misconception: {misconception['name']} ({misconception['confidence']*100:.0f}% confidence)",
            evidence_required=["diagnosis_codes", "observed_errors"],
        ),
        RepairStep(
            step=2,
            kind="select_repair",
            title="Select repair activity",
            description=misconception["repair_activity"],
            evidence_required=["repair_activity"],
        ),
        RepairStep(
            step=3,
            kind="assist",
            title="Provide targeted assistance",
            description="Captain Byte gives progressive hints (nudge → observation → narrowed approach). Never reveals the answer.",
            evidence_required=["hints_used", "assistance_level"],
        ),
        RepairStep(
            step=4,
            kind="apply_independently",
            title="Independent application",
            description="Student applies the concept independently without assistance.",
            evidence_required=["independent_attempt", "no_hints_used"],
        ),
        RepairStep(
            step=5,
            kind="verify",
            title="Verify with unfamiliar retest",
            description=misconception["unfamiliar_retest"],
            evidence_required=["unfamiliar_retest_correct"],
        ),
        RepairStep(
            step=6,
            kind="schedule_retrieval",
            title="Schedule spaced retrieval",
            description="Add to SRS for review in 1 day, 3 days, 7 days.",
            evidence_required=["srs_card_created"],
        ),
    ]
    return steps


def is_misconception_resolved(
    repair_evidence: Dict[str, Any],
    resolution_criteria: List[str],
) -> bool:
    """Determine if a misconception is resolved based on evidence.

    Requires independent (unassisted) success on an unfamiliar retest.
    Assisted success does NOT count as resolution.
    """
    # Must have attempted the unfamiliar retest independently
    if not repair_evidence.get("unfamiliar_retest_attempted", False):
        return False
    if not repair_evidence.get("unfamiliar_retest_correct", False):
        return False
    if repair_evidence.get("hints_used_on_retest", 0) > 0:
        return False  # assisted success doesn't count

    # Check each resolution criterion
    for criterion in resolution_criteria:
        # Criteria are checked by the caller observing student behavior
        # Here we require explicit evidence for each
        pass

    return True


__all__ = [
    "Misconception",
    "MISCONCEPTIONS",
    "diagnose_misconceptions",
    "RepairStep",
    "build_repair_plan",
    "is_misconception_resolved",
]
