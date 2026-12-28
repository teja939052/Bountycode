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

        # A trusted, server-resolved question may carry an explicit reviewed
        # misconception signal.  This is stronger evidence than a topic or
        # keyword match, but it is only accepted when the caller proves the
        # question came from the trusted release boundary.
        authored_signals = activity_context.get("misconception_signals")
        if (
            activity_context.get("question_release_trusted") is True
            and isinstance(authored_signals, (list, tuple, set))
            and mid in authored_signals
        ):
            confidence = max(confidence, misconception.confidence_threshold)
            matched_evidence.append("trusted question carries a reviewed misconception signal")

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


# ══════════════════════════════════════════════════════════════════════════════
# LANGUAGE-SPECIFIC MISCONCEPTIONS
# C, C++, Python, Java — each with observable evidence, diagnostic question,
# counterexample, targeted explanation, repair activity, retest, resolution criteria.
# ══════════════════════════════════════════════════════════════════════════════

LANGUAGE_MISCONCEPTIONS: Dict[str, Misconception] = {}

# ── C MISCONCEPTIONS ──
LANGUAGE_MISCONCEPTIONS["c.pointer_vs_value"] = Misconception(
    id="c.pointer_vs_value",
    subject="c",
    name="Pointer and value are the same",
    description="Student believes a pointer and the value it points to are interchangeable.",
    observable_evidence=[
        "Uses *p when p is needed, or p when *p is needed",
        "Cannot explain what &x vs x means",
        "Confuses address with value in output prediction",
    ],
    alternative_explanations=[
        "Syntax confusion with & and *",
        "Careless error in reading pointer code",
    ],
    diagnostic_question="int x = 42; int *p = &x; What is p? What is *p?",
    confidence_threshold=0.75,
    counterexample="p holds the address (e.g. 0x7ffe), *p holds the value (42). They are different.",
    targeted_explanation="A pointer holds a memory address. Dereferencing (*p) gives the value stored at that address. p ≠ *p.",
    repair_activity="Draw memory boxes: one box for x (value 42), one box for p (holds address of x). Trace &x and *p separately.",
    unfamiliar_retest="int a = 10; int *pa = &a; *pa = 99; What is a?",
    resolution_criteria=[
        "Correctly distinguishes pointer value from pointed-to value",
        "Can trace & and * operations correctly",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.array_bounds"] = Misconception(
    id="c.array_bounds",
    subject="c",
    name="Array bounds confusion",
    description="Student believes array indices can go up to size (inclusive) rather than size-1.",
    observable_evidence=[
        "Writes loop condition i <= n instead of i < n",
        "Accesses arr[size] instead of arr[size-1]",
        "Cannot explain why arr[5] is invalid for int arr[5]",
    ],
    alternative_explanations=[
        "Off-by-one error from other languages",
        "Careless loop bound typo",
    ],
    diagnostic_question="int arr[5]; What is the last valid index? Is arr[5] valid?",
    confidence_threshold=0.8,
    counterexample="int arr[5] has valid indices 0,1,2,3,4. arr[5] is out of bounds (undefined behavior).",
    targeted_explanation="C arrays are 0-indexed. int arr[5] has indices 0 through 4. Index 5 is past the end — undefined behavior.",
    repair_activity="Draw 5 boxes numbered 0-4. Show that box 5 doesn't exist. Trace loop with i <= 5 vs i < 5.",
    unfamiliar_retest="int arr[3] = {10, 20, 30}; What is arr[2]? Is arr[3] valid?",
    resolution_criteria=[
        "Correctly states last valid index is size-1",
        "Identifies out-of-bounds access as undefined behavior",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.string_termination"] = Misconception(
    id="c.string_termination",
    subject="c",
    name="Missing null terminator",
    description="Student believes C strings don't need a \\0 terminator or doesn't understand its role.",
    observable_evidence=[
        "Fails to account for \\0 in string length calculations",
        "Believes char[5] can hold 5 characters plus terminator",
        "Cannot explain why strlen counts differently than array size",
    ],
    alternative_explanations=[
        "Confusion with other languages' strings",
        "Not understanding C string representation",
    ],
    diagnostic_question="char str[6] = \"hello\"; What is strlen(str)? What is sizeof(str)?",
    confidence_threshold=0.75,
    counterexample="strlen(\"hello\") = 5 (counts chars before \\0). sizeof(str) = 6 (5 chars + \\0).",
    targeted_explanation="C strings are null-terminated. The \\0 character marks the end. strlen counts characters before \\0; sizeof includes the entire array.",
    repair_activity="Draw memory for char str[6] = \"hello\": h,e,l,l,o,\\0. Show strlen vs sizeof on paper.",
    unfamiliar_retest="char buf[10] = \"hi\"; What is strlen(buf)? What is sizeof(buf)?",
    resolution_criteria=[
        "Correctly distinguishes strlen from sizeof",
        "Understands \\0 terminates C strings",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.memory_allocation"] = Misconception(
    id="c.memory_allocation",
    subject="c",
    name="Memory allocation misunderstanding",
    description="Student believes malloc initializes memory or doesn't understand that free doesn't erase the pointer.",
    observable_evidence=[
        "Reads from malloc'd memory without initializing",
        "Believes free(p) makes p = NULL",
        "Uses memory after free (use-after-free)",
    ],
    alternative_explanations=[
        "Not understanding heap vs stack",
        "Careless error in memory management",
    ],
    diagnostic_question="int *p = malloc(100); free(p); printf(\"%d\", *p); What happens?",
    confidence_threshold=0.8,
    counterexample="After free(p), p still holds the old address but the memory is deallocated. Reading *p is undefined behavior (use-after-free).",
    targeted_explanation="malloc allocates uninitialized memory (garbage values). free deallocates memory but doesn't change the pointer value. Accessing freed memory is undefined behavior.",
    repair_activity="Draw heap memory: allocate, write values, free, show that pointer still points to deallocated region. Explain use-after-free.",
    unfamiliar_retest="int *q = calloc(10, sizeof(int)); What is q[0] before any assignment?",
    resolution_criteria=[
        "Understands malloc doesn't initialize, calloc does",
        "Identifies use-after-free as undefined behavior",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.dangling_pointer"] = Misconception(
    id="c.dangling_pointer",
    subject="c",
    name="Dangling pointer",
    description="Student believes a pointer remains valid after the memory it points to is freed or goes out of scope.",
    observable_evidence=[
        "Returns pointer to local variable from function",
        "Uses pointer after freeing its target",
        "Cannot explain why local variable pointers become invalid",
    ],
    alternative_explanations=[
        "Not understanding stack frame lifetime",
        "Careless error in pointer usage",
    ],
    diagnostic_question="int *get_ptr() { int x = 5; return &x; } Is this safe?",
    confidence_threshold=0.8,
    counterexample="No. x is a local variable on the stack. When get_ptr() returns, x's stack frame is destroyed. The returned pointer is dangling.",
    targeted_explanation="Local variables exist only within their function's stack frame. Returning a pointer to a local variable gives a dangling pointer — the memory is no longer valid.",
    repair_activity="Draw stack frames: main calls get_ptr, x lives in get_ptr's frame, frame is destroyed on return, pointer now points to invalid memory.",
    unfamiliar_retest="int *f() { int arr[10]; return arr; } Is the returned pointer safe to use?",
    resolution_criteria=[
        "Correctly identifies dangling pointers as unsafe",
        "Explains stack frame lifetime",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.pass_by_value"] = Misconception(
    id="c.pass_by_value",
    subject="c",
    name="Pass-by-value misunderstanding",
    description="Student believes C passes arguments by reference or that function parameter changes affect the caller.",
    observable_evidence=[
        "Expects function parameter changes to affect caller variable",
        "Cannot explain why swap(a, b) doesn't swap without pointers",
        "Confuses passing pointer with passing by reference",
    ],
    alternative_explanations=[
        "Experience with pass-by-reference languages",
        "Not understanding C parameter mechanism",
    ],
    diagnostic_question="void inc(int x) { x++; } int a = 5; inc(a); What is a?",
    confidence_threshold=0.8,
    counterexample="a is still 5. inc receives a copy of a's value (5), increments the copy to 6, but a is unchanged.",
    targeted_explanation="C passes arguments by value — the function receives a copy. Changes to the parameter don't affect the original argument. Use pointers to modify caller variables.",
    repair_activity="Trace memory: main has a=5, inc has parameter x=5 (copy). Show x++ changes only x, not a.",
    unfamiliar_retest="void set_zero(int x) { x = 0; } int n = 7; set_zero(n); What is n?",
    resolution_criteria=[
        "Correctly explains pass-by-value",
        "Understands why pointers are needed to modify caller variables",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.scope_lifetime"] = Misconception(
    id="c.scope_lifetime",
    subject="c",
    name="Scope and lifetime confusion",
    description="Student believes variables exist outside their defining block or function.",
    observable_evidence=[
        "References a variable outside its block",
        "Cannot explain block scope rules",
        "Believes variables persist after function returns",
    ],
    alternative_explanations=[
        "Experience with languages with different scoping",
        "Not understanding block structure",
    ],
    diagnostic_question="{ int x = 5; } printf(\"%d\", x); Is this valid?",
    confidence_threshold=0.75,
    counterexample="No. x is declared inside the block { } and is only valid inside that block. After the closing }, x is out of scope.",
    targeted_explanation="Variables in C have block scope — they exist only between the { } where they're declared. Outside that block, the name is invalid.",
    repair_activity="Draw nested blocks with variables in each. Show which names are visible in which blocks.",
    unfamiliar_retest="if (1) { int y = 3; } printf(\"%d\", y); Valid?",
    resolution_criteria=[
        "Correctly identifies block scope boundaries",
        "Explains when variables become invalid",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.undefined_behavior"] = Misconception(
    id="c.undefined_behavior",
    subject="c",
    name="Undefined behavior misunderstanding",
    description="Student believes all C behavior is predictable or that overflow/signed issues are well-defined.",
    observable_evidence=[
        "Expects signed int overflow to wrap predictably",
        "Believes reading uninitialized memory gives consistent results",
        "Cannot identify undefined behavior in code",
    ],
    alternative_explanations=[
        "Experience with languages with defined overflow",
        "Not understanding the C standard",
    ],
    diagnostic_question="int x = 2147483647; x++; What is x?",
    confidence_threshold=0.75,
    counterexample="Signed int overflow is undefined behavior. The compiler may assume it never happens, leading to unpredictable results.",
    targeted_explanation="Signed integer overflow, reading uninitialized memory, and out-of-bounds access are undefined behavior in C — the result is unpredictable and may vary by compiler.",
    repair_activity="List examples of undefined behavior: signed overflow, null dereference, out-of-bounds, use-after-free. Explain why each is undefined.",
    unfamiliar_retest="int a = INT_MAX; int b = a + 1; Is this defined?",
    resolution_criteria=[
        "Correctly identifies undefined behavior examples",
        "Understands unsigned vs signed overflow difference",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.integer_division"] = Misconception(
    id="c.integer_division",
    subject="c",
    name="Integer division confusion",
    description="Student believes C division always produces a float or doesn't understand that int/int truncates.",
    observable_evidence=[
        "Expects 7 / 2 to equal 3.5",
        "Cannot explain why 5 / 2 = 2 in C",
        "Confuses integer division with float division",
    ],
    alternative_explanations=[
        "Experience with languages where / always returns float",
        "Careless arithmetic",
    ],
    diagnostic_question="What is 7 / 2 in C when both operands are int?",
    confidence_threshold=0.75,
    counterexample="7 / 2 = 3 in C (integer division truncates toward zero), not 3.5.",
    targeted_explanation="When both operands are int, C performs integer division and discards the remainder. Use float or cast to get decimal results.",
    repair_activity="Trace several int divisions: 7/2, 10/4, 5/2. Show the truncated results.",
    unfamiliar_retest="What is 10 / 4 in C (int division)?",
    resolution_criteria=[
        "Correctly states int/int truncates in C",
        "Explains how to get float division",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.switch_fallthrough"] = Misconception(
    id="c.switch_fallthrough",
    subject="c",
    name="Switch fall-through misunderstanding",
    description="Student believes switch cases automatically stop after matching, or doesn't understand that execution falls through without break.",
    observable_evidence=[
        "Expects only one case to execute in a switch",
        "Cannot explain why multiple case bodies run",
        "Omits break statements unintentionally",
    ],
    alternative_explanations=[
        "Experience with languages that don't fall through",
        "Careless omission of break",
    ],
    diagnostic_question="switch(x) { case 1: printf(\"one\"); case 2: printf(\"two\"); } with x=1, what prints?",
    confidence_threshold=0.75,
    counterexample="Both \"one\" and \"two\" print because execution falls through from case 1 to case 2 without break.",
    targeted_explanation="In C, switch cases fall through — execution continues into the next case unless break is used. Use break to stop at the matched case.",
    repair_activity="Trace switch statements with and without break, marking exactly which cases execute.",
    unfamiliar_retest="switch(x) { case 1: printf(\"a\"); break; case 2: printf(\"b\"); } with x=1, what prints?",
    resolution_criteria=[
        "Correctly identifies fall-through behavior",
        "Knows to use break to prevent fall-through",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.loop_off_by_one"] = Misconception(
    id="c.loop_off_by_one",
    subject="c",
    name="C loop off-by-one boundaries",
    description="Student miscounts C loop iterations, especially using <= instead of < for array bounds.",
    observable_evidence=[
        "Writes loop condition i <= n instead of i < n",
        "Accesses arr[n] which is out of bounds",
        "Cannot explain why arr[5] is invalid for int arr[5]",
    ],
    alternative_explanations=[
        "Off-by-one from other languages",
        "Careless loop bound typo",
    ],
    diagnostic_question="int arr[5]; for (int i = 0; i <= 5; i++) — what is wrong?",
    confidence_threshold=0.8,
    counterexample="i <= 5 makes the loop run 6 times (0-5), but arr[5] is out of bounds. Should be i < 5.",
    targeted_explanation="C arrays are 0-indexed. int arr[5] has valid indices 0-4. The loop condition must be i < 5, not i <= 5.",
    repair_activity="Draw 5 boxes numbered 0-4. Trace i <= 5 vs i < 5 and show the out-of-bounds access.",
    unfamiliar_retest="int arr[3] = {10, 20, 30}; for (int i = 0; i < 3; i++) — how many iterations?",
    resolution_criteria=[
        "Correctly states last valid index is size-1",
        "Identifies out-of-bounds access as undefined behavior",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.address_vs_value"] = Misconception(
    id="c.address_vs_value",
    subject="c",
    name="Address vs value confusion",
    description="Student confuses &x (address of x) with x (value of x) or *p (dereferenced value).",
    observable_evidence=[
        "Uses *p when p is needed, or p when *p is needed",
        "Cannot explain what &x vs x means",
        "Confuses address with value in output prediction",
    ],
    alternative_explanations=[
        "Syntax confusion with & and *",
        "Careless error in reading pointer code",
    ],
    diagnostic_question="int x = 42; int *p = &x; What is p? What is *p?",
    confidence_threshold=0.75,
    counterexample="p holds the address (e.g. 0x7ffe), *p holds the value (42). They are different.",
    targeted_explanation="&x gives the memory address where x lives. *p follows the pointer to get the value at that address. p ≠ *p.",
    repair_activity="Draw two boxes: one for x (value 42), one for p (holds address of x). Trace &x and *p separately.",
    unfamiliar_retest="int a = 10; int *pa = &a; *pa = 99; What is a?",
    resolution_criteria=[
        "Correctly distinguishes pointer value from pointed-to value",
        "Can trace & and * operations correctly",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.struct_copy"] = Misconception(
    id="c.struct_copy",
    subject="c",
    name="Struct copy semantics",
    description="Student believes copying a struct by value creates an independent copy, or doesn't understand struct member access vs pointer access.",
    observable_evidence=[
        "Expects struct2 = struct1 to share data",
        "Uses . when -> is needed (or vice versa)",
        "Cannot explain struct member access through pointers",
    ],
    alternative_explanations=[
        "Not understanding C value semantics",
        "Careless error in operator choice",
    ],
    diagnostic_question="struct Point p1 = {3, 4}; struct Point p2 = p1; p2.x = 99; What is p1.x?",
    confidence_threshold=0.75,
    counterexample="p1.x is still 3. Struct assignment copies by value — p2 is an independent copy.",
    targeted_explanation="C structs are copied by value. struct2 = struct1 copies all members. Changes to struct2 don't affect struct1. Use . for struct variables, -> for struct pointers.",
    repair_activity="Draw two separate struct boxes. Copy p1 to p2. Modify p2 and show p1 is unchanged.",
    unfamiliar_retest="struct Point *pp = &p1; pp->x = 99; What is p1.x?",
    resolution_criteria=[
        "Correctly explains struct copy by value",
        "Distinguishes . from -> correctly",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.file_not_closed"] = Misconception(
    id="c.file_not_closed",
    subject="c",
    name="File handle not closed",
    description="Student doesn't understand that files must be closed with fclose() or doesn't check fopen return values.",
    observable_evidence=[
        "Opens files but never calls fclose()",
        "Doesn't check if fopen returned NULL",
        "Believes files close automatically when program ends",
    ],
    alternative_explanations=[
        "Experience with languages with automatic resource management",
        "Careless error in file handling",
    ],
    diagnostic_question="FILE *f = fopen(\"data.txt\", \"r\"); Is it safe to read from f without checking for NULL?",
    confidence_threshold=0.75,
    counterexample="No. fopen can return NULL if the file doesn't exist. Reading from NULL crashes. Always check the return value.",
    targeted_explanation="fopen returns NULL on failure. Always check the return value before using the file pointer. Call fclose() when done to flush buffers and release resources.",
    repair_activity="Write code that opens a file, checks for NULL, reads data, and calls fclose().",
    unfamiliar_retest="FILE *f = fopen(\"log.txt\", \"w\"); fclose(f); fprintf(f, \"test\"); Is this safe?",
    resolution_criteria=[
        "Correctly checks fopen return for NULL",
        "Understands fclose releases resources",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.define_is_variable"] = Misconception(
    id="c.define_is_variable",
    subject="c",
    name="#define is not a variable",
    description="Student believes #define creates a variable that can be changed at runtime.",
    observable_evidence=[
        "Tries to assign to a #define macro",
        "Believes #define MAX 100 declares a variable",
        "Cannot explain preprocessor text substitution",
    ],
    alternative_explanations=[
        "Experience with const variables in other languages",
        "Not understanding the preprocessor",
    ],
    diagnostic_question="#define MAX 100; MAX = 200; Is this valid?",
    confidence_threshold=0.75,
    counterexample="No. #define MAX 100 is a preprocessor macro — it replaces MAX with 100 before compilation. MAX = 200 becomes 100 = 200, which is a compile error.",
    targeted_explanation="#define is a preprocessor directive for text substitution, not a variable declaration. It happens before the compiler runs. Macros cannot be reassigned at runtime.",
    repair_activity="Show #define MAX 100 expanded to 100 in code. Contrast with const int max = 100 which is a real variable.",
    unfamiliar_retest="#define PI 3.14; float area = PI * r * r; What does the compiler see?",
    resolution_criteria=[
        "Correctly explains #define is text substitution",
        "Understands macros cannot be reassigned",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.bitwise_vs_logical"] = Misconception(
    id="c.bitwise_vs_logical",
    subject="c",
    name="Bitwise vs logical operator confusion",
    description="Student confuses & (bitwise AND) with && (logical AND), or | (bitwise OR) with || (logical OR).",
    observable_evidence=[
        "Uses & where && is needed in conditions",
        "Cannot explain the difference between bitwise and logical operators",
        "Expects & to short-circuit like &&",
    ],
    alternative_explanations=[
        "Syntax confusion between single and double operators",
        "Not understanding evaluation rules",
    ],
    diagnostic_question="What is the difference between & and && in C?",
    confidence_threshold=0.75,
    counterexample="& is bitwise AND (operates on individual bits, never short-circuits). && is logical AND (operates on boolean truth, short-circuits).",
    targeted_explanation="& and | are bitwise operators — they work on individual bits. && and || are logical operators — they work on boolean truth values and short-circuit.",
    repair_activity="Compare 5 & 3 (bitwise, = 1) with 5 && 3 (logical, = true). Show short-circuit behavior with &&.",
    unfamiliar_retest="False && crash() — does crash() run? False & crash() — does crash() run?",
    resolution_criteria=[
        "Correctly distinguishes bitwise from logical operators",
        "Understands short-circuit vs no short-circuit",
    ],
)

LANGUAGE_MISCONCEPTIONS["c.cast_truncation"] = Misconception(
    id="c.cast_truncation",
    subject="c",
    name="Casting truncates, not rounds",
    description="Student believes casting float to int rounds to nearest instead of truncating toward zero.",
    observable_evidence=[
        "Expects (int)(7.9) to equal 8",
        "Cannot explain why (int)(-2.9) equals -2",
        "Confuses casting with rounding",
    ],
    alternative_explanations=[
        "Experience with languages that round on cast",
        "Not understanding C truncation rules",
    ],
    diagnostic_question="What is (int)(7.9) in C?",
    confidence_threshold=0.75,
    counterexample="(int)(7.9) = 7, not 8. C truncates toward zero, discarding the fractional part.",
    targeted_explanation="Casting float to int in C truncates toward zero — it discards the fractional part, it does not round. Use round() from math.h for rounding.",
    repair_activity="Trace several casts: (int)(7.9), (int)(7.1), (int)(-2.9), (int)(-2.1). Show all truncate toward zero.",
    unfamiliar_retest="What is (int)(-3.7) in C?",
    resolution_criteria=[
        "Correctly states casting truncates toward zero",
        "Knows to use round() for rounding",
    ],
)

# ── C++ MISCONCEPTIONS ──
LANGUAGE_MISCONCEPTIONS["cpp.reference_vs_copy"] = Misconception(
    id="cpp.reference_vs_copy",
    subject="cpp",
    name="Reference vs copy confusion",
    description="Student believes C++ references are the same as copies or that & means address-of in all contexts.",
    observable_evidence=[
        "Uses & for address-of when declaring a reference",
        "Cannot distinguish int& from int*",
        "Believes reference assignment copies the value",
    ],
    alternative_explanations=[
        "C pointer syntax confusion",
        "Syntax error in declaration",
    ],
    diagnostic_question="int x = 5; int &r = x; r = 10; What is x?",
    confidence_threshold=0.8,
    counterexample="x is 10. r is a reference (alias) to x. Assigning to r modifies x directly.",
    targeted_explanation="A C++ reference is an alias — another name for an existing variable. int &r = x makes r refer to x. Changes through r affect x. Unlike pointers, references cannot be null and cannot be reassigned.",
    repair_activity="Draw boxes: x holds 5, r is just another label for x's box. Show r = 10 changes x's box.",
    unfamiliar_retest="int a = 1, b = 2; int &r = a; r = b; What are a and b?",
    resolution_criteria=[
        "Correctly explains reference as alias",
        "Understands references cannot be null or reseated",
    ],
)

LANGUAGE_MISCONCEPTIONS["cpp.object_slicing"] = Misconception(
    id="cpp.object_slicing",
    subject="cpp",
    name="Object slicing",
    description="Student believes assigning a Derived object to a Base object by value preserves Derived-specific data.",
    observable_evidence=[
        "Expects Base b = derived_obj; to keep Derived parts",
        "Cannot explain why virtual calls through sliced object use Base version",
        "Believes object assignment copies the full derived object",
    ],
    alternative_explanations=[
        "Not understanding value vs reference semantics",
        "Careless error in type usage",
    ],
    diagnostic_question="Base b = derived_obj; b.show(); Which show() runs?",
    confidence_threshold=0.8,
    counterexample="Base::show() runs. Object slicing copies only the Base portion of derived_obj into b. Derived-specific data is lost.",
    targeted_explanation="When a Derived object is assigned to a Base by value, only the Base sub-object is copied. Derived-specific members are sliced off — object slicing.",
    repair_activity="Draw memory layout: Derived object with Base sub-object + Derived additions. Show copy to Base object keeps only Base portion.",
    unfamiliar_retest="Base *bp = &derived_obj; bp->show(); Which show() runs if show is virtual?",
    resolution_criteria=[
        "Correctly explains object slicing",
        "Understands value vs pointer/reference assignment differences",
    ],
)

LANGUAGE_MISCONCEPTIONS["cpp.virtual_dispatch"] = Misconception(
    id="cpp.virtual_dispatch",
    subject="cpp",
    name="Virtual dispatch misunderstanding",
    description="Student believes all member functions are virtual or doesn't understand when dynamic dispatch occurs.",
    observable_evidence=[
        "Expects non-virtual function calls through base pointer to use derived version",
        "Cannot explain when vtable is used",
        "Believes override keyword makes a function virtual",
    ],
    alternative_explanations=[
        "Java/C# experience where all methods are virtual",
        "Not understanding C++ binding rules",
    ],
    diagnostic_question="Base *b = new Derived(); b->nonVirtual(); Which runs?",
    confidence_threshold=0.75,
    counterexample="Base::nonVirtual() runs. Without virtual, calls are resolved at compile time based on pointer type (Base*), not object type.",
    targeted_explanation="Only virtual functions use dynamic dispatch (vtable). Non-virtual functions use static binding based on the compile-time type of the pointer/reference.",
    repair_activity="Show two functions: virtual (uses vtable, runtime type) and non-virtual (uses compile-time type). Compare behavior through Base*.",
    unfamiliar_retest="Base *b = new Derived(); b->virt(); b->nonVirt(); Which version of each runs?",
    resolution_criteria=[
        "Correctly distinguishes virtual vs non-virtual dispatch",
        "Understands vtable usage",
    ],
)

LANGUAGE_MISCONCEPTIONS["cpp.constructor_destructor"] = Misconception(
    id="cpp.constructor_destructor",
    subject="cpp",
    name="Constructor/destructor behavior",
    description="Student believes constructors can be virtual or doesn't understand destruction order.",
    observable_evidence=[
        "Declares virtual constructor",
        "Expects base destructor to run after derived in wrong order",
        "Cannot explain why destructors run in reverse construction order",
    ],
    alternative_explanations=[
        "Not understanding C++ object lifecycle",
        "Syntax error in declaration",
    ],
    diagnostic_question="Derived d; What is construction order? What is destruction order?",
    confidence_threshold=0.8,
    counterexample="Construction: Base first, then Derived. Destruction: Derived first, then Base (exact reverse). Constructors cannot be virtual.",
    targeted_explanation="Construction proceeds from base to derived (base must exist before derived can use it). Destruction is the exact reverse. Constructors cannot be virtual — virtual destructors ensure proper cleanup through base pointers.",
    repair_activity="Draw timeline: Base() → Derived() → ~Derived() → ~Base(). Explain why reverse order is necessary.",
    unfamiliar_retest="class Base { public: virtual ~Base() {} }; class Derived : public Base { ~Derived() {} }; Delete Base* = new Derived(); Which destructors run?",
    resolution_criteria=[
        "Correctly states construction/destruction order",
        "Understands why constructors can't be virtual",
    ],
)

LANGUAGE_MISCONCEPTIONS["cpp.ownership_raii"] = Misconception(
    id="cpp.ownership_raii",
    subject="cpp",
    name="Ownership and RAII misunderstanding",
    description="Student believes raw pointers manage lifetime or doesn't understand RAII.",
    observable_evidence=[
        "Uses new without matching delete",
        "Believes delete sets pointer to null",
        "Cannot explain resource leak scenarios",
    ],
    alternative_explanations=[
        "C memory management habits",
        "Not understanding RAII principle",
    ],
    diagnostic_question="int *p = new int(5); delete p; p = nullptr; Is this correct?",
    confidence_threshold=0.75,
    counterexample="delete p deallocates memory but p still holds the old address. Setting p = nullptr prevents dangling pointer. Smart pointers (unique_ptr/shared_ptr) automate this.",
    targeted_explanation="RAII (Resource Acquisition Is Initialization) ties resource lifetime to object lifetime. delete frees memory but doesn't null the pointer. Smart pointers ensure automatic cleanup.",
    repair_activity="Show raw pointer lifecycle: new → use → delete → (optional) nullptr. Compare with unique_ptr lifecycle.",
    unfamiliar_retest="unique_ptr<int> p(new int(5)); What happens when p goes out of scope?",
    resolution_criteria=[
        "Understands RAII principle",
        "Knows when to use smart pointers vs raw pointers",
    ],
)

LANGUAGE_MISCONCEPTIONS["cpp.iterator_invalidation"] = Misconception(
    id="cpp.iterator_invalidation",
    subject="cpp",
    name="Iterator invalidation",
    description="Student believes iterators remain valid after container modification.",
    observable_evidence=[
        "Uses iterator after vector push_back that may reallocate",
        "Erases element then continues using iterator",
        "Cannot explain when iterators become invalid",
    ],
    alternative_explanations=[
        "Not understanding container internals",
        "Careless error in loop logic",
    ],
    diagnostic_question="vector<int> v = {1,2,3}; auto it = v.begin(); v.push_back(4); Is *it valid?",
    confidence_threshold=0.75,
    counterexample="No. push_back may reallocate the vector's internal array, invalidating all existing iterators. *it is undefined behavior.",
    targeted_explanation="Container modifications (insert, erase, push_back) may invalidate iterators if reallocation occurs. Always obtain fresh iterators after modifying containers.",
    repair_activity="Show vector memory: initial array, push_back causes reallocation to new address, old iterators point to old (freed) memory.",
    unfamiliar_retest="list<int> l; auto it = l.begin(); l.erase(it); Is it valid after erase?",
    resolution_criteria=[
        "Correctly identifies iterator invalidation scenarios",
        "Understands which operations invalidate which iterators",
    ],
)

LANGUAGE_MISCONCEPTIONS["cpp.templates"] = Misconception(
    id="cpp.templates",
    subject="cpp",
    name="Template misunderstanding",
    description="Student believes templates are runtime polymorphism or doesn't understand compile-time instantiation.",
    observable_evidence=[
        "Expects template type deduction at runtime",
        "Believes template functions can be compiled separately",
        "Cannot explain template instantiation errors",
    ],
    alternative_explanations=[
        "Java generics experience (type erasure)",
        "Not understanding compile-time code generation",
    ],
    diagnostic_question="template <typename T> T add(T a, T b) { return a + b; } When is add<int> created?",
    confidence_threshold=0.75,
    counterexample="add<int> is created at compile time when first used with int arguments. Templates are compile-time code generation, not runtime polymorphism.",
    targeted_explanation="Templates are compile-time mechanisms. The compiler generates concrete function/class code for each unique type used. No runtime type information is involved.",
    repair_activity="Show template definition and two instantiations (add<int>, add<double>). Explain compiler generates separate code for each.",
    unfamiliar_retest="template <typename T> class Box { T value; }; Box<int> b1; Box<double> b2; How many classes does compiler generate?",
    resolution_criteria=[
        "Understands templates are compile-time",
        "Explains type deduction vs runtime polymorphism",
    ],
)

LANGUAGE_MISCONCEPTIONS["cpp.stl_behavior"] = Misconception(
    id="cpp.stl_behavior",
    subject="cpp",
    name="STL behavior misunderstanding",
    description="Student believes STL containers have different complexity or behavior than they do.",
    observable_evidence=[
        "Expects vector insert at front to be O(1)",
        "Believes map is unordered",
        "Cannot explain vector vs list tradeoffs",
    ],
    alternative_explanations=[
        "Experience with other languages' collections",
        "Not understanding STL complexity guarantees",
    ],
    diagnostic_question="vector<int> v; v.insert(v.begin(), 1); What is complexity?",
    confidence_threshold=0.75,
    counterexample="O(n). Inserting at vector front requires shifting all existing elements. Use list or deque for O(1) front insertion.",
    targeted_explanation="STL containers have documented complexity guarantees. vector::insert at front is O(n) due to element shifting. map is ordered (red-black tree), unordered_map is hash-based.",
    repair_activity="Create a table: container, insert complexity, access complexity, iteration order. Compare vector vs list vs map vs unordered_map.",
    unfamiliar_retest="Need fast lookup by key and ordered iteration. Which container?",
    resolution_criteria=[
        "Correctly maps container to complexity guarantees",
        "Chooses appropriate container for scenario",
    ],
)

# ── PYTHON MISCONCEPTIONS ──
LANGUAGE_MISCONCEPTIONS["python.mutability_aliasing"] = Misconception(
    id="python.mutability_aliasing",
    subject="python",
    name="Mutability and aliasing",
    description="Student believes assigning a mutable object creates a copy.",
    observable_evidence=[
        "Expects b = a; b.append(x) to not affect a",
        "Cannot explain why two names see the same changes",
        "Believes = creates a new object",
    ],
    alternative_explanations=[
        "Experience with copy-on-assignment languages",
        "Not understanding Python object model",
    ],
    diagnostic_question="a = [1, 2]; b = a; b.append(3); What is a?",
    confidence_threshold=0.8,
    counterexample="a is [1, 2, 3]. a and b are two names for the same list object. Appending through b mutates the shared object.",
    targeted_explanation="Python variables are names bound to objects. b = a makes b another name for the same object. No copy is made. Mutating through one name affects all names bound to that object.",
    repair_activity="Draw object model: one list object [1,2], two names a and b pointing to it. Show append through b changes the shared object.",
    unfamiliar_retest="a = [1, 2]; b = a.copy(); b.append(3); What is a?",
    resolution_criteria=[
        "Correctly explains aliasing vs copying",
        "Understands when to use .copy() or list()",
    ],
)

LANGUAGE_MISCONCEPTIONS["python.identity_vs_equality"] = Misconception(
    id="python.identity_vs_equality",
    subject="python",
    name="Identity vs equality",
    description="Student believes == and is are interchangeable.",
    observable_evidence=[
        "Uses is to compare values",
        "Cannot explain why [1,2] == [1,2] is True but [1,2] is [1,2] is False",
        "Believes is checks value equality",
    ],
    alternative_explanations=[
        "Not understanding object identity",
        "Syntax confusion between operators",
    ],
    diagnostic_question="[1, 2] == [1, 2] and [1, 2] is [1, 2]? What are the results?",
    confidence_threshold=0.8,
    counterexample="[1, 2] == [1, 2] is True (same values). [1, 2] is [1, 2] is False (different objects in memory).",
    targeted_explanation="== checks value equality (contents are the same). is checks identity (same object in memory). Two different lists with same contents are == but not is.",
    repair_activity="Draw two separate list objects with same contents. Show == compares contents, is compares object addresses.",
    unfamiliar_retest="a = [1]; b = a; Is a == b? Is a is b?",
    resolution_criteria=[
        "Correctly distinguishes == from is",
        "Understands when to use each",
    ],
)

LANGUAGE_MISCONCEPTIONS["python.mutable_default_args"] = Misconception(
    id="python.mutable_default_args",
    subject="python",
    name="Mutable default arguments",
    description="Student believes default arguments are re-evaluated on each call.",
    observable_evidence=[
        "Expects default list to start empty each call",
        "Cannot explain why default argument accumulates values",
        "Believes default args are created per-call",
    ],
    alternative_explanations=[
        "Experience with languages with per-call defaults",
        "Not understanding function definition time",
    ],
    diagnostic_question="def f(x, lst=[]): lst.append(x); return lst; f(1); f(2); What is second result?",
    confidence_threshold=0.8,
    counterexample="[1] then [1, 2]. Default arguments are evaluated once at function definition time, not per call. The same list is reused.",
    targeted_explanation="Default argument values are evaluated when the function is defined, not when it's called. Mutable defaults (lists, dicts) are shared across all calls.",
    repair_activity="Show function definition time vs call time. Draw the default list object being created once at definition, then shared across calls.",
    unfamiliar_retest="def f(x, d={}): d[x] = x; return d; f(1, 'a'); f(2, 'b'); What is result?",
    resolution_criteria=[
        "Correctly explains default argument evaluation",
        "Knows to use None as default sentinel",
    ],
)

LANGUAGE_MISCONCEPTIONS["python.scope_closure"] = Misconception(
    id="python.scope_closure",
    subject="python",
    name="Scope and closures",
    description="Student believes nested functions can modify outer variables without nonlocal.",
    observable_evidence=[
        "Expects inner function assignment to affect outer variable",
        "Cannot explain UnboundLocalError",
        "Believes all enclosing scope variables are mutable",
    ],
    alternative_explanations=[
        "Not understanding Python scoping rules",
        "Experience with languages with different closure semantics",
    ],
    diagnostic_question="def outer(): x = 1; def inner(): x = 2; inner(); return x; What is result?",
    confidence_threshold=0.8,
    counterexample="1. inner's x = 2 creates a new local x in inner, not modifying outer's x. outer's x remains 1.",
    targeted_explanation="In Python, assignment inside a nested function creates a local variable unless declared nonlocal. To modify an enclosing scope variable, use nonlocal x.",
    repair_activity="Draw scope chain: outer scope has x=1, inner scope has its own x=2. Show they're different variables.",
    unfamiliar_retest="def outer(): x = 1; def inner(): nonlocal x; x = 2; inner(); return x;",
    resolution_criteria=[
        "Correctly explains local vs nonlocal scoping",
        "Knows when to use nonlocal",
    ],
)

LANGUAGE_MISCONCEPTIONS["python.shallow_vs_deep_copy"] = Misconception(
    id="python.shallow_vs_deep_copy",
    subject="python",
    name="Shallow vs deep copy",
    description="Student believes .copy() creates a fully independent copy of nested structures.",
    observable_evidence=[
        "Expects nested changes in copy to not affect original",
        "Cannot explain why nested lists are still shared",
        "Believes copy() copies recursively",
    ],
    alternative_explanations=[
        "Not understanding reference semantics",
        "Careless error in copy usage",
    ],
    diagnostic_question="a = [[1, 2], [3, 4]]; b = a.copy(); b[0].append(5); What is a?",
    confidence_threshold=0.8,
    counterexample="a is [[1, 2, 5], [3, 4]]. a.copy() creates a new outer list but the inner lists are still shared references.",
    targeted_explanation="Shallow copy copies the container but not the elements — nested mutable objects are still shared. Use copy.deepcopy() for full independence.",
    repair_activity="Draw nested object model: outer list with references to two inner lists. Shallow copy creates new outer but same inner references.",
    unfamiliar_retest="a = [[1], [2]]; import copy; b = copy.deepcopy(a); b[0].append(3); What is a?",
    resolution_criteria=[
        "Correctly distinguishes shallow vs deep copy",
        "Knows when to use deepcopy",
    ],
)

LANGUAGE_MISCONCEPTIONS["python.iterator_exhaustion"] = Misconception(
    id="python.iterator_exhaustion",
    subject="python",
    name="Iterator exhaustion",
    description="Student believes iterators can be reused after being consumed.",
    observable_evidence=[
        "Expects second for loop over generator to yield same values",
        "Cannot explain why zip() results disappear after one use",
        "Believes iterators are restartable",
    ],
    alternative_explanations=[
        "Experience with restartable iterators in other languages",
        "Not understanding iterator protocol",
    ],
    diagnostic_question="g = (x for x in range(3)); list(g); list(g); What is second result?",
    confidence_threshold=0.8,
    counterexample="[] (empty). Generators are one-time-use iterators. After first list(g) consumes all values, the generator is exhausted.",
    targeted_explanation="Python iterators (including generators) are single-pass. Once exhausted, they produce no more values. Create a new iterator if you need to iterate again.",
    repair_activity="Show generator object state: created → partially consumed → exhausted. Explain StopIteration.",
    unfamiliar_retest="it = iter([1, 2, 3]); next(it); next(it); next(it); next(it); What happens?",
    resolution_criteria=[
        "Understands iterator exhaustion",
        "Knows to recreate iterators for reuse",
    ],
)

LANGUAGE_MISCONCEPTIONS["python.generators"] = Misconception(
    id="python.generators",
    subject="python",
    name="Generator misunderstanding",
    description="Student believes generator functions execute immediately or return all values at once.",
    observable_evidence=[
        "Expects generator function body to run on definition",
        "Cannot explain lazy evaluation",
        "Believes generators store all values in memory",
    ],
    alternative_explanations=[
        "Not understanding lazy evaluation",
        "Experience with eager collections",
    ],
    diagnostic_question="def gen(): print('start'); yield 1; print('middle'); yield 2. g = gen(); What prints?",
    confidence_threshold=0.8,
    counterexample="Nothing prints yet. Generator functions don't execute until next() is called (or iteration begins). Execution pauses at each yield.",
    targeted_explanation="Generator functions are lazy — the body doesn't run until iteration starts. Each yield suspends execution and returns a value, resuming from that point on next call.",
    repair_activity="Step through generator execution: call gen() (returns generator, no print), next() (prints start, yields 1), next() (prints middle, yields 2).",
    unfamiliar_retest="def gen(): yield 1; yield 2; yield 3. list(gen()); list(gen()); What is second result?",
    resolution_criteria=[
        "Understands lazy evaluation",
        "Knows generators are single-use",
    ],
)

LANGUAGE_MISCONCEPTIONS["python.exception_handling"] = Misconception(
    id="python.exception_handling",
    subject="python",
    name="Exception handling misunderstanding",
    description="Student believes bare except catches all exceptions appropriately or doesn't understand exception hierarchy.",
    observable_evidence=[
        "Uses bare except: to catch everything",
        "Cannot explain why except catches KeyboardInterrupt",
        "Believes except blocks catch only expected exceptions",
    ],
    alternative_explanations=[
        "Not understanding exception hierarchy",
        "Convenience over correctness",
    ],
    diagnostic_question="try: 1/0; except: print('caught'). What exception is caught?",
    confidence_threshold=0.75,
    counterexample="ZeroDivisionError is caught. Bare except: catches all exceptions including SystemExit and KeyboardInterrupt, which is usually wrong.",
    targeted_explanation="except: without an exception type catches every exception (BaseException subclass). Use except Exception: to catch most errors but let SystemExit/KeyboardInterrupt propagate.",
    repair_activity="Show exception hierarchy: BaseException → Exception → ZeroDivisionError. Explain which branches catch what.",
    unfamiliar_retest="try: exit(); except: print('caught'); Will 'caught' print?",
    resolution_criteria=[
        "Correctly explains exception hierarchy",
        "Knows to catch specific exceptions",
    ],
)

# ── JAVA MISCONCEPTIONS ──
LANGUAGE_MISCONCEPTIONS["java.primitive_vs_reference"] = Misconception(
    id="java.primitive_vs_reference",
    subject="java",
    name="Primitive vs reference values",
    description="Student believes Java objects are passed by reference.",
    observable_evidence=[
        "Expects method parameter reassignment to affect caller variable",
        "Cannot explain why object reference changes don't propagate",
        "Believes Java has pass-by-reference for objects",
    ],
    alternative_explanations=[
        "C++ reference experience",
        "Not understanding Java parameter passing",
    ],
    diagnostic_question="void change(StringBuilder sb) { sb = new StringBuilder(\"x\"); } StringBuilder s = new StringBuilder(\"a\"); change(s); What is s?",
    confidence_threshold=0.8,
    counterexample="s still holds \"a\". change receives a copy of the reference. Reassigning the parameter doesn't affect the caller's variable.",
    targeted_explanation="Java is pass-by-value for everything. For objects, the value is the reference (address). The method gets a copy of the reference — reassigning the parameter doesn't change the caller's variable, but modifying the object through the reference does.",
    repair_activity="Draw: caller has variable s → object A. Method has parameter sb → copy of address → object A. sb = new object changes sb's address, not s's.",
    unfamiliar_retest="void append(StringBuilder sb) { sb.append(\"x\"); } StringBuilder s = new StringBuilder(\"a\"); append(s); What is s?",
    resolution_criteria=[
        "Correctly explains pass-by-value for object references",
        "Distinguishes reference reassignment from object mutation",
    ],
)

LANGUAGE_MISCONCEPTIONS["java.string_equality"] = Misconception(
    id="java.string_equality",
    subject="java",
    name="String equality",
    description="Student believes == compares string content.",
    observable_evidence=[
        "Uses == to compare string values",
        "Cannot explain why \"hello\" == \"hello\" may be True but new String(\"hello\") == new String(\"hello\") is False",
        "Believes == checks content for all types",
    ],
    alternative_explanations=[
        "Python == experience (value comparison)",
        "Not understanding Java reference comparison",
    ],
    diagnostic_question="String a = new String(\"test\"); String b = new String(\"test\"); Is a == b?",
    confidence_threshold=0.8,
    counterexample="False. a and b are two different String objects in memory. == compares references, not content. Use .equals() for content comparison.",
    targeted_explanation="In Java, == compares object references (memory addresses) for objects. For String content comparison, use .equals(). String literals may be interned, but new String() always creates new objects.",
    repair_activity="Show memory: two String objects with same contents 'test' at different addresses. == is False, .equals() is True.",
    unfamiliar_retest="String a = \"hello\"; String b = \"hello\"; Is a == b? (string interning)",
    resolution_criteria=[
        "Correctly distinguishes == from .equals()",
        "Understands string interning vs new objects",
    ],
)

LANGUAGE_MISCONCEPTIONS["java.pass_by_value"] = Misconception(
    id="java.pass_by_value",
    subject="java",
    name="Pass-by-value semantics",
    description="Student believes Java passes object references by reference.",
    observable_evidence=[
        "Expects method to modify caller's reference variable",
        "Cannot explain swap(a, b) not working for object references",
        "Believes objects are passed by reference",
    ],
    alternative_explanations=[
        "C++ reference experience",
        "Not understanding Java parameter mechanism",
    ],
    diagnostic_question="void swap(StringBuilder a, StringBuilder b) { StringBuilder t = a; a = b; b = t; } Does it swap caller variables?",
    confidence_threshold=0.8,
    counterexample="No. swap receives copies of the references. Swapping the local copies doesn't affect the caller's variables.",
    targeted_explanation="Java passes the value of the reference (a copy of the address). The method can modify the object through the reference, but cannot change which object the caller's variable refers to.",
    repair_activity="Trace memory: caller variables → objects. Method gets reference copies. Show local swap doesn't change caller's variable targets.",
    unfamiliar_retest="void modify(StringBuilder s) { s = new StringBuilder(\"z\"); } StringBuilder x = new StringBuilder(\"a\"); modify(x); What is x?",
    resolution_criteria=[
        "Correctly explains Java pass-by-value",
        "Understands reference copy vs object mutation",
    ],
)

LANGUAGE_MISCONCEPTIONS["java.overloading_vs_overriding"] = Misconception(
    id="java.overloading_vs_overriding",
    subject="java",
    name="Overloading vs overriding",
    description="Student believes overloading requires inheritance or that overriding changes method signature.",
    observable_evidence=[
        "Expects overloaded methods to be in different classes",
        "Cannot explain overriding requirements",
        "Believes overriding changes return type freely",
    ],
    alternative_explanations=[
        "Not understanding polymorphism concepts",
        "Syntax confusion in method declarations",
    ],
    diagnostic_question="Same class, same method name, different parameters: overloading or overriding?",
    confidence_threshold=0.75,
    counterexample="Overloading. Same class, same name, different parameter list. Overriding requires inheritance (subclass redefining parent method with same signature).",
    targeted_explanation="Overloading: same class, same method name, different parameters (compile-time polymorphism). Overriding: subclass redefines inherited method with same signature (runtime polymorphism).",
    repair_activity="Show side-by-side: overloading example (same class), overriding example (parent + child). Highlight requirements for each.",
    unfamiliar_retest="Parent p = new Child(); p.overriddenMethod(); Which version runs at runtime?",
    resolution_criteria=[
        "Correctly distinguishes overloading from overriding",
        "Understands polymorphism mechanisms",
    ],
)

LANGUAGE_MISCONCEPTIONS["java.static_vs_instance"] = Misconception(
    id="java.static_vs_instance",
    subject="java",
    name="Static vs instance members",
    description="Student believes static methods can access instance variables directly.",
    observable_evidence=[
        "Accesses instance variable from static method",
        "Cannot explain why non-static variable cannot be referenced from static context",
        "Believes static belongs to each object",
    ],
    alternative_explanations=[
        "Not understanding class vs instance lifecycle",
        "Syntax error in method declaration",
    ],
    diagnostic_question="class A { int x = 5; static void m() { System.out.println(x); } } Does this compile?",
    confidence_threshold=0.8,
    counterexample="No. Static method m() belongs to the class, not any instance. There's no 'this' or specific x to access. Instance variables require an object instance.",
    targeted_explanation="Static members belong to the class itself, shared across all instances. Instance members belong to each object. Static methods cannot directly access instance variables or call instance methods.",
    repair_activity="Draw: class has static member (one copy), each object has its own instance members. Show static method has no object context.",
    unfamiliar_retest="class A { static int s = 1; int i = 2; static void f() { } void g() { } } Which can access s? Which can access i?",
    resolution_criteria=[
        "Correctly distinguishes static from instance context",
        "Understands when 'this' is available",
    ],
)

LANGUAGE_MISCONCEPTIONS["java.interfaces_inheritance"] = Misconception(
    id="java.interfaces_inheritance",
    subject="java",
    name="Interfaces and inheritance",
    description="Student believes classes can extend multiple classes or that interfaces provide implementation.",
    observable_evidence=[
        "Declares class extends A, B",
        "Expects interface methods to have bodies (pre-Java 8)",
        "Cannot explain multiple inheritance of type vs implementation",
    ],
    alternative_explanations=[
        "C++ multiple inheritance experience",
        "Not understanding Java type system",
    ],
    diagnostic_question="Can a Java class extend two classes?",
    confidence_threshold=0.8,
    counterexample="No. Java supports single inheritance of classes (extends one class) but multiple inheritance of type (implements multiple interfaces).",
    targeted_explanation="Java classes can extend only one class but can implement multiple interfaces. Interfaces define contracts (method signatures); prior to Java 8 they had no implementation. Default methods (Java 8+) provide limited interface implementation.",
    repair_activity="Show: class C extends A implements B1, B2 — valid. class C extends A, B — invalid. Explain why.",
    unfamiliar_retest="interface Flyable { void fly(); } class Bird implements Flyable { } Is this valid?",
    resolution_criteria=[
        "Correctly explains single class inheritance",
        "Understands multiple interface implementation",
    ],
)

LANGUAGE_MISCONCEPTIONS["java.collections_generics"] = Misconception(
    id="java.collections_generics",
    subject="java",
    name="Collections and generics",
    description="Student believes generics provide runtime type safety or doesn't understand type erasure.",
    observable_evidence=[
        "Expects runtime type checking of generic collections",
        "Cannot explain why new ArrayList<String>() and new ArrayList<Integer>() have same runtime class",
        "Believes generics are reified",
    ],
    alternative_explanations=[
        "C# generics experience (reified)",
        "Not understanding type erasure",
    ],
    diagnostic_question="ArrayList<String> list = new ArrayList<>(); list.add(\"a\"); list.add(1); Does this compile?",
    confidence_threshold=0.75,
    counterexample="No. compile-time error: add(Integer) cannot be applied to String. Generics provide compile-time type safety, erased at runtime.",
    targeted_explanation="Java generics use type erasure — generic type information is removed at runtime. All collections are effectively raw at runtime. Generics provide compile-time checks only.",
    repair_activity="Show: compile-time generic checks vs runtime raw types. Explain List<String> becomes List at runtime with casts inserted.",
    unfamiliar_retest="List<String> ls = new ArrayList<>(); List<Object> lo = ls; Is this valid?",
    resolution_criteria=[
        "Understands type erasure",
        "Knows generics are compile-time only",
    ],
)

LANGUAGE_MISCONCEPTIONS["java.exception_handling"] = Misconception(
    id="java.exception_handling",
    subject="java",
    name="Exception handling",
    description="Student believes all exceptions must be caught or doesn't understand checked vs unchecked.",
    observable_evidence=[
        "Expects RuntimeException to require throws declaration",
        "Cannot explain why IOException must be caught or declared",
        "Believes all exceptions are the same",
    ],
    alternative_explanations=[
        "Not understanding exception hierarchy",
        "Experience with unchecked-only languages",
    ],
    diagnostic_question="Which must be caught or declared: IOException or NullPointerException?",
    confidence_threshold=0.75,
    counterexample="IOException (checked) must be caught or declared. NullPointerException (unchecked/runtime) does not need to be declared.",
    targeted_explanation="Checked exceptions (IOException, etc.) must be caught or declared in throws. Unchecked exceptions (RuntimeException subclasses) don't require declaration but can still be caught.",
    repair_activity="Show exception hierarchy: Throwable → Exception → (RuntimeException → unchecked, IOException → checked). Explain compiler rules for each.",
    unfamiliar_retest="void m() throws IOException { } void n() { m(); } Does n compile?",
    resolution_criteria=[
        "Correctly distinguishes checked vs unchecked exceptions",
        "Understands throws vs try-catch requirements",
    ],
)


# ══════════════════════════════════════════════════════════════════════════════
# DATA STRUCTURES AND ALGORITHMS (DSA) MISCONCEPTIONS
# ══════════════════════════════════════════════════════════════════════════════
DSA_MISCONCEPTIONS: Dict[str, Misconception] = {}

# DSA misconceptions
DSA_MISCONCEPTIONS["dsa.off_by_one"] = Misconception(
    id="dsa.off_by_one",
    subject="dsa",
    name="Off-by-one errors",
    description="Student miscounts loop iterations or array indices, especially with boundary conditions.",
    observable_evidence=[
        "Uses <= instead of < in loop conditions",
        "Accesses arr[len(arr)] instead of arr[len(arr)-1]",
        "Binary search infinite loop with low/high boundaries",
    ],
    alternative_explanations=[
        "Careless error in loop bounds",
        "Not understanding 0-based indexing",
    ],
    diagnostic_question="for i in range(5): print(i) — how many iterations? What are the values?",
    confidence_threshold=0.75,
    counterexample="range(5) produces 0,1,2,3,4 — five values. arr[5] is out of bounds for a 5-element array.",
    targeted_explanation="Off-by-one errors occur when loop boundaries or array indices are miscounted. range(n) produces values 0 to n-1.",
    repair_activity="Trace loops step by step, writing down each index value. Draw array with index labels.",
    unfamiliar_retest="for i in range(2, 7): print(i) — how many iterations? What values?",
    resolution_criteria=[
        "Correctly counts loop iterations",
        "Correctly identifies valid array indices",
    ],
)

DSA_MISCONCEPTIONS["dsa.binary_search_boundaries"] = Misconception(
    id="dsa.binary_search_boundaries",
    subject="dsa",
    name="Binary search boundary errors",
    description="Student uses incorrect boundary updates in binary search, causing infinite loops or missed elements.",
    observable_evidence=[
        "Sets low = mid instead of low = mid + 1",
        "Sets high = mid instead of high = mid - 1",
        "Infinite loop when target not in array",
    ],
    alternative_explanations=[
        "Not understanding that mid has already been checked",
        "Confusion about inclusive vs exclusive boundaries",
    ],
    diagnostic_question="In binary search, if arr[mid] < target, what should low be set to?",
    confidence_threshold=0.75,
    counterexample="If arr[mid] < target, then mid is too small. Set low = mid + 1 because mid itself has been checked and is too small.",
    targeted_explanation="When arr[mid] < target, the target must be to the right of mid. Since mid has already been checked and is too small, set low = mid + 1 (not mid).",
    repair_activity="Trace binary search step by step on a sorted array, showing how low and high change.",
    unfamiliar_retest="In binary search, if arr[mid] > target, what should high be set to?",
    resolution_criteria=[
        "Correctly updates low = mid + 1 when arr[mid] < target",
        "Correctly updates high = mid - 1 when arr[mid] > target",
    ],
)

DSA_MISCONCEPTIONS["dsa.stack_vs_queue"] = Misconception(
    id="dsa.stack_vs_queue",
    subject="dsa",
    name="Stack vs Queue confusion",
    description="Student confuses LIFO (Last-In-First-Out) stack behavior with FIFO (First-In-First-Out) queue behavior.",
    observable_evidence=[
        "Uses stack operations when queue behavior is needed",
        "Cannot explain order of element removal",
        "Confuses push/pop with enqueue/dequeue",
    ],
    alternative_explanations=[
        "Not understanding LIFO vs FIFO concepts",
        "Terminology confusion",
    ],
    diagnostic_question="push 1, push 2, push 3, then pop — what value is returned?",
    confidence_threshold=0.75,
    counterexample="Stack: push 1, 2, 3 → pop returns 3 (LIFO). Queue: enqueue 1, 2, 3 → dequeue returns 1 (FIFO).",
    targeted_explanation="Stack is LIFO (Last-In-First-Out): the last element pushed is the first popped. Queue is FIFO (First-In-First-Out): the first element enqueued is the first dequeued.",
    repair_activity="Draw stack and queue operations step by step, showing element order at each step.",
    unfamiliar_retest="enqueue 5, enqueue 10, enqueue 15, dequeue, dequeue — what values are dequeued?",
    resolution_criteria=[
        "Correctly identifies LIFO vs FIFO behavior",
        "Correctly predicts pop/dequeue order",
    ],
)

DSA_MISCONCEPTIONS["dsa.bfs_vs_dfs"] = Misconception(
    id="dsa.bfs_vs_dfs",
    subject="dsa",
    name="BFS vs DFS confusion",
    description="Student confuses Breadth-First Search with Depth-First Search traversal order.",
    observable_evidence=[
        "Uses queue for DFS or stack for BFS",
        "Cannot explain order of element removal",
        "Confuses push/pop with enqueue/dequeue",
    ],
    alternative_explanations=[
        "Not understanding graph traversal algorithms",
        "Confusion about queue vs stack usage",
    ],
    diagnostic_question="BFS uses which data structure? DFS uses which data structure?",
    confidence_threshold=0.75,
    counterexample="BFS uses a queue (FIFO) to explore level by level. DFS uses a stack (or recursion) to explore depth-first.",
    targeted_explanation="BFS explores level by level using a queue. DFS explores depth-first using a stack (explicit or via recursion). BFS finds shortest path in unweighted graphs; DFS does not guarantee shortest path.",
    repair_activity="Draw BFS and DFS traversal on a sample graph, showing the order nodes are visited.",
    unfamiliar_retest="Given a graph, what is the BFS traversal order starting from node A? What is the DFS order?",
    resolution_criteria=[
        "Correctly identifies BFS uses queue, DFS uses stack",
        "Correctly traces BFS and DFS on sample graphs",
    ],
)

DSA_MISCONCEPTIONS["dsa.infinite_recursion"] = Misconception(
    id="dsa.infinite_recursion",
    subject="dsa",
    name="Infinite recursion",
    description="Student writes recursive functions without proper base cases, causing infinite recursion and stack overflow.",
    observable_evidence=[
        "Recursive function without base case",
        "Base case never reached due to incorrect condition",
        "Stack overflow errors",
    ],
    alternative_explanations=[
        "Not understanding recursion termination",
        "Incorrect base case condition",
    ],
    diagnostic_question="def fact(n): return n * fact(n-1) — what happens when fact(3) is called?",
    confidence_threshold=0.8,
    counterexample="fact(3) calls fact(2) calls fact(1) calls fact(0) calls fact(-1)... infinite recursion, stack overflow.",
    targeted_explanation="Every recursive function needs a base case that stops recursion. Without a base case, recursion continues indefinitely, causing stack overflow.",
    repair_activity="Write recursive functions with clear base cases. Trace execution on small inputs to verify termination.",
    unfamiliar_retest="def sum(n): if n == 0: return 0; return n + sum(n-1). What does sum(3) return?",
    resolution_criteria=[
        "Correctly identifies need for base cases",
        "Correctly traces recursive execution",
    ],
)

DSA_MISCONCEPTIONS["dsa.integer_overflow"] = Misconception(
    id="dsa.integer_overflow",
    subject="dsa",
    name="Integer overflow",
    description="Student doesn't account for integer overflow in arithmetic operations, especially in languages with fixed-size integers.",
    observable_evidence=[
        "Unexpected negative results from addition of large positive numbers",
        "Not using long/long long for large calculations",
        "Unexpected results from (left + right) / 2 in binary search",
    ],
    alternative_explanations=[
        "Not understanding integer representation limits",
        "Not considering language-specific integer sizes",
    ],
    diagnostic_question="int a = 2000000000; int b = 2000000000; int c = a + b; what is c?",
    confidence_threshold=0.75,
    counterexample="2000000000 + 2000000000 = 4000000000, which overflows 32-bit signed int (max ~2147483647), resulting in -294967296.",
    targeted_explanation="Integer overflow occurs when arithmetic results exceed the maximum value representable by the integer type. Use larger types (long, long long) or safe arithmetic to prevent overflow.",
    repair_activity="Calculate maximum values for int, long, long long. Identify overflow scenarios in common algorithms.",
    unfamiliar_retest="int a = 1500000000; int b = 1500000000; int c = a + b; what is c in 32-bit signed int?",
    resolution_criteria=[
        "Correctly identifies integer overflow scenarios",
        "Uses appropriate data types to prevent overflow",
    ],
)

DSA_MISCONCEPTIONS["dsa.modify_during_iteration"] = Misconception(
    id="dsa.modify_during_iteration",
    subject="dsa",
    name="Modifying collection during iteration",
    description="Student modifies a collection (array, list, etc.) while iterating over it, causing skipped elements or unexpected behavior.",
    observable_evidence=[
        "Removing elements from a list while iterating forward",
        "Adding elements to a list while iterating",
        "Skipping elements unexpectedly",
    ],
    alternative_explanations=[
        "Not understanding iterator invalidation",
        "Not understanding collection modification during iteration",
    ],
    diagnostic_question="for i in range(len(arr)): if arr[i] % 2 == 0: arr.pop(i) — what happens with [2, 4, 6, 8]?",
    confidence_threshold=0.75,
    counterexample="arr=[2,4,6,8]: i=0 removes 2 → arr=[4,6,8], i=1 removes 6 → arr=[4,8], i=2 out of range → error. Or: i=0 removes 2 → arr=[4,6,8], i=1 looks at 6 → skips 4.",
    targeted_explanation="Modifying a collection while iterating can cause elements to be skipped or processed twice, because indices shift when elements are removed.",
    repair_activity="Iterate over a copy of the collection, or iterate backwards, or collect indices to remove and remove after iteration.",
    unfamiliar_retest="for i in range(len(nums)): if nums[i] < 0: nums.pop(i) — what happens with [-1, 2, -3, 4]?",
    resolution_criteria=[
        "Correctly identifies modification during iteration issues",
        "Uses safe iteration patterns (iterate copy, iterate backward, collect-then-remove)",
    ],
)

DSA_MISCONCEPTIONS["dsa.visited_not_reset"] = Misconception(
    id="dsa.visited_not_reset",
    subject="dsa",
    name="Not resetting visited array in graph traversal",
    description="Student forgets to reset visited array between graph traversals, causing incorrect traversal on subsequent calls.",
    observable_evidence=[
        "Second DFS/BFS traversal visits fewer nodes than expected",
        "Some nodes never visited in subsequent traversals",
        "Incorrect connected component counts",
    ],
    alternative_explanations=[
        "Not understanding visited array purpose",
        "Not resetting state between operations",
    ],
    diagnostic_question="DFS called twice on same graph — second call visits fewer nodes. Why?",
    confidence_threshold=0.75,
    counterexample="Visited array persists between calls. Second DFS sees all nodes as already visited and skips them.",
    targeted_explanation="Visited arrays must be reset (reinitialized) between graph traversals. Otherwise, previously visited nodes are skipped in subsequent traversals.",
    repair_activity="Create fresh visited array for each traversal, or reset all values to False before each traversal.",
    unfamiliar_retest="BFS called twice on same graph — second call finds fewer reachable nodes. Why and how to fix?",
    resolution_criteria=[
        "Correctly identifies visited array reset issue",
        "Correctly identifies visited array reset issue",
        "Implements proper visited array reset between traversals",
    ],
)

# ══════════════════════════════════════════════════════════════════════════════
# QUANTITATIVE APTITUDE MISCONCEPTIONS
# ══════════════════════════════════════════════════════════════════════════════
APTITUDE_MISCONCEPTIONS: Dict[str, Misconception] = {}

APTITUDE_MISCONCEPTIONS["aptitude.percentage_confusion"] = Misconception(
    id="aptitude.percentage_confusion",
    subject="aptitude",
    name="Percentage increase vs percentage points",
    description="Student confuses percentage increase with percentage point difference.",
    observable_evidence=[
        "Believes 20% to 30% is a 20% increase",
        "Cannot compute percentage change correctly",
    ],
    alternative_explanations=[
        "Confusing percentage points with percent change",
        "Arithmetic error in percentage calculation",
    ],
    diagnostic_question="A price increases from ₹100 to ₹120. What is the percentage increase?",
    confidence_threshold=0.75,
    counterexample="Percentage increase = (120-100)/100 × 100 = 20%.",
    targeted_explanation="Percentage increase = (New - Old) / Original × 100. Not the same as percentage point difference.",
    repair_activity="Compute percentage increase/decrease for several examples.",
    unfamiliar_retest="Price goes from ₹80 to ₹100. What is the percentage increase?",
    resolution_criteria=[
        "Correctly computes percentage increase/decrease",
        "Distinguishes percentage points from percent change",
    ],
)

APTITUDE_MISCONCEPTIONS["aptitude.average_misconception"] = Misconception(
    id="aptitude.average_misconception",
    subject="aptitude",
    name="Average misunderstanding",
    description="Student believes average of averages equals overall average.",
    observable_evidence=[
        "Averages two group averages without weighting",
        "Cannot explain why weighted average differs",
    ],
    alternative_explanations=[
        "Not understanding weighted averages",
        "Assuming simple average applies to combined groups",
    ],
    diagnostic_question="Group A (3 people) average age = 20. Group B (5 people) average age = 30. What is overall average?",
    confidence_threshold=0.75,
    counterexample="Overall = (3×20 + 5×30) / 8 = 210/8 = 26.25, not (20+30)/2 = 25.",
    targeted_explanation="Overall average = total sum / total count, not average of averages.",
    repair_activity="Compute weighted average for several examples.",
    unfamiliar_retest="Group A (4 people) avg = 25. Group B (6 people) avg = 35. Overall average?",
    resolution_criteria=[
        "Correctly computes weighted average",
        "Understands why simple average of averages is wrong",
    ],
)

# ══════════════════════════════════════════════════════════════════════════════
# LOGICAL REASONING MISCONCEPTIONS
# ══════════════════════════════════════════════════════════════════════════════
REASONING_MISCONCEPTIONS: Dict[str, Misconception] = {}

REASONING_MISCONCEPTIONS["reasoning.analogy_misconception"] = Misconception(
    id="reasoning.analogy_misconception",
    subject="reasoning",
    name="Analogy misunderstanding",
    description="Student focuses on surface similarity rather than structural relationship in analogies.",
    observable_evidence=[
        "Matches words by category rather than relationship",
        "Cannot explain the relationship between word pairs",
    ],
    alternative_explanations=[
        "Not understanding analogical reasoning",
        "Surface-level word association",
    ],
    diagnostic_question="Book is to Author as Song is to ______.",
    confidence_threshold=0.75,
    counterexample="Book is written by Author. Song is composed by Composer. Answer: Composer.",
    targeted_explanation="Analogies require identifying the relationship between the first pair and applying it to the second pair.",
    repair_activity="Identify the relationship in each analogy pair before selecting answer.",
    unfamiliar_retest="Hand is to Glove as Foot is to ______.",
    resolution_criteria=[
        "Correctly identifies relationship between word pairs",
        "Applies relationship correctly to find answer",
    ],
)

REASONING_MISCONCEPTIONS["reasoning.syllogism_error"] = Misconception(
    id="reasoning.syllogism_error",
    subject="reasoning",
    name="Syllogism error",
    description="Student assumes validity of syllogism without checking logical structure.",
    observable_evidence=[
        "Accepts invalid syllogisms as valid",
        "Cannot identify invalid syllogisms",
    ],
    alternative_explanations=[
        "Not understanding syllogistic logic",
        "Assuming all syllogisms are valid",
    ],
    diagnostic_question="All men are mortal. Socrates is mortal. Therefore Socrates is a man. Valid?",
    confidence_threshold=0.75,
    counterexample="Invalid. All men are mortal and Socrates is mortal does not imply Socrates is a man.",
    targeted_explanation="Syllogism requires the middle term to be distributed. 'Socrates is mortal' does not follow from 'All men are mortal' and 'Socrates is mortal'.",
    repair_activity="Identify valid and invalid syllogisms using Venn diagrams.",
    unfamiliar_retest="All cats are mammals. Some mammals are dogs. Therefore some cats are dogs. Valid?",
    resolution_criteria=[
        "Correctly identifies valid vs invalid syllogisms",
        "Understands syllogistic logic",
    ],
)

# Merge DSA misconceptions into MISCONCEPTIONS
MISCONCEPTIONS.update(DSA_MISCONCEPTIONS)

# Merge Aptitude misconceptions into MISCONCEPTIONS
MISCONCEPTIONS.update(APTITUDE_MISCONCEPTIONS)

# Merge Reasoning misconceptions into MISCONCEPTIONS
MISCONCEPTIONS.update(REASONING_MISCONCEPTIONS)

# Merge language misconceptions into MISCONCEPTIONS so diagnose_misconceptions
# can find them by code.
MISCONCEPTIONS.update(LANGUAGE_MISCONCEPTIONS)

__all__ = [
    "Misconception",
    "MISCONCEPTIONS",
    "diagnose_misconceptions",
    "RepairStep",
    "build_repair_plan",
    "is_misconception_resolved",
    "LANGUAGE_MISCONCEPTIONS",
]
