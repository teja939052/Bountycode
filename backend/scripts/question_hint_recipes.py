"""Unreviewed, topic-specific thinking prompts for missing authored hints.

No reference answers, explanations, grading keys, employer labels, or learner
diagnoses enter this generator. These are review proposals, never published
hints; they ask for a method without supplying the result.
"""
RECIPES={
 "operators":("Parenthesize the expression according to precedence before working out its value.","Write the operands and their types, then track each operation and any update separately."),
 "operators and expressions":("Mark precedence and associativity before computing the expression.","Track operand types, conversions and side effects separately."),
 "control flow":("Identify the controlling condition and which statements belong to each branch or loop.","Write a small trace table with the condition and relevant values at each step."),
 "functions":("Identify the parameters, return contract and visible scope of the function.","Trace one call from argument evaluation to return; distinguish local from caller state."),
 "arrays":("Mark the valid index range before tracing any access.","Track the relevant indices and values before and after an update."),
 "strings":("Separate logical characters from storage representation and termination rules.","Trace indices or transformations against a short example without assuming an extra character exists."),
 "pointers":("Distinguish the pointer variable, referenced location and referenced value.","Check whether the referenced object is alive and whether each access is within its bounds."),
 "memory":("Identify where an object is stored, who owns it and when its lifetime begins and ends.","Trace allocation and cleanup, checking each use against that lifetime."),
 "debugging":("Find the first point where expected and observed behavior can diverge.","Check syntax and types separately from runtime state; isolate with the smallest relevant example."),
 "preprocessor":("Separate preprocessing from compilation and execution.","Write the source expansion or conditional inclusion before considering runtime behavior."),
 "structures":("Identify member layout, object identity and the type of each access.","Trace whether the operation changes a member, a copy or the original object."),
 "fundamentals":("Identify the language feature or library category the question is testing.","Compare each candidate with the language's declared contract, not with what another language happens to do."),
 "files":("Identify the file mode, current position and the operation's return contract.","Trace open, access and cleanup separately; consider what happens on failure."),
 "stl tracing":("Identify the container type and the operation on its elements or iterators.","Write the container state before and after each operation; check iterator validity."),
 "stl and algorithms":("Identify the container or range contract required by the algorithm.","Check what is changed, what is returned and the preconditions before choosing an implementation."),
 "arrays and strings":("Mark the valid index range and distinguish logical length from capacity.","Track values and positions across the operation without assuming an out-of-range element."),
 "object-oriented programming":("Identify the object, its declared type and its actual type if relevant.","Separate construction, member access and dispatch; ask which language rule decides the behavior."),
 "memory and resource management":("Draw the resource owner and any aliases before following the operation.","Check when ownership and lifetime change, especially on return or failure."),
 "templates and modern c++":("Identify which types and expressions must be resolved at compile time.","Trace deduction or overload selection separately from runtime behavior."),
 "functions and references":("Identify whether each parameter is copied or refers to an existing object.","Trace which updates can be observed by the caller after return."),
 "exceptions and concurrency":("Identify the boundary of the operation and what state is shared.","Trace normal and exceptional paths separately; check whether synchronization or cleanup is guaranteed."),
 "pointers and lifetime":("Mark the object's lifetime and every pointer or reference that aliases it.","Before each dereference, check whether the referenced object still exists."),
 "bit manipulation":("Write the relevant values in binary with aligned bit positions.","Apply the operator bit by bit and check whether the result depends on width or signedness."),
 "data structures":("Identify the collection's ordering, uniqueness and mutation rules.","Trace a small example and note whether the operation returns a new value or modifies the collection."),
 "basics":("Identify the value, type and operation requested by the prompt.","Compare the behavior against the language's own semantics rather than another language."),
 "mutability, memory and copying":("Draw the names and objects separately; two names may reference the same object.","Track which operation creates a new object and which changes an existing one."),
 "testing, logging and best practices":("Identify the behavior that must be checked or observed.","Separate the expected behavior, the evidence to collect and how a failure would be reported."),
 "control flow and comprehensions":("Identify the iteration order, filter and output expression.","Trace one iteration or branch at a time before assembling the result."),
 "exceptions and files":("Identify the operation that can fail and the corresponding handler or cleanup boundary.","Follow normal and exceptional paths separately."),
 "iterators, generators and context managers":("Separate creation of the object from the point when it produces values or acquires a resource.","Trace the protocol calls in order, including termination or cleanup."),
 "modules, packages and environments":("Separate source location, import name and active interpreter or environment.","Check which component resolves the name and which state is reused."),
 "concurrency and performance":("Identify which work can overlap and which state is shared.","Separate the language guarantee from implementation-dependent performance."),
 "numbers":("Write the type and representation of each number before evaluating.","Check the operator's numeric rules and whether rounding or conversion matters."),
 "number system":("List the given integers and the divisibility, remainder or factor condition.","Test the condition on the candidate or work backward from the required remainder/factors."),
 "percentages":("Choose the correct base quantity for each percentage.","Convert each percentage to a fraction of its own base before combining changes."),
 "ratio and proportion":("Write the compared quantities as parts and name their units.","Determine the value of one part or equate the two ratios before finding the requested amount."),
 "profit, loss and discount":("Label cost price, marked price and selling price separately.","Use the base specified for each percentage; compare the final selling price with cost."),
 "simplification and approximation":("Mark parentheses and the order of operations.","Reduce exact fractions or expressions first; approximate only where the question asks."),
 "hcf and lcm":("Write the prime factors or use repeated remainders.","Distinguish the greatest common divisor from the least positive shared multiple."),
 "averages":("Identify the total and number of terms.","If values are added or removed, update both total and count before dividing."),
 "fractions and decimals":("Express the values in compatible exact units or fractions.","Use a common denominator or decimal place value before the requested operation."),
 "problems on ages":("Assign variables to present ages and express each stated time relative to the present.","Translate each relationship into an equation before solving."),
 "simple and compound interest":("Identify principal, rate, duration and compounding frequency.","Track whether each period's interest uses the original principal or the updated balance."),
 "number series":("Write consecutive terms and compare differences, ratios and other explicitly stated rules.","Test the proposed pattern against every given transition before extending it."),
 "coding and decoding":("Write input symbols in order and identify the transformation described.","Apply each operation in the stated order and check wraparound or position rules."),
 "letter series":("Mark alphabet positions and account for wrapping if the prompt specifies it.","Compare successive shifts and verify that a proposed rule fits all given terms."),
 "directions":("Choose a consistent north/south and east/west coordinate system.","Track each signed displacement before computing the requested direction or distance."),
 "subject–verb agreement":("Find the grammatical subject and its head word, ignoring intervening phrases.","Compare singular or plural agreement with the tense and sentence context."),
 "pseudocode":("Identify the initial variables, control conditions and printed expressions.","Trace the state after each statement and record output only when a print statement is reached."),
}

def proposed_hints(question):
    topic=question.get("topic")
    if not isinstance(topic,str):return None
    hints=RECIPES.get(topic.casefold())
    return list(hints) if hints else None
