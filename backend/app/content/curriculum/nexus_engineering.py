"""Original formative integration labs for the role; no operational side effects."""
from .nexus_lesson import lesson, explain, choice, order, check, teaching_case

RESOURCE_ORDER = lesson(
    "nexus_se_resource_order", "nexus_se_resource_order", "software_engineering.system_design_basics",
    "Concurrent engineering: resource ordering and bounded retries", 19,
    ["Explain a circular wait and design a bounded, idempotent retry policy."],
    [
        explain("feel","Feel · two workers, two locks","Worker A owns lock 1 and requests 2; B owns 2 and requests 1. Both wait. More retries alone cannot break a circular wait."),
        explain("discover","Discover · impose one order","Assume every worker acquires lock IDs in ascending order and releases in reverse. This eliminates circular wait for this lock set, but does not guarantee fairness or absence of other deadlocks.",request_preview="Unsafe: A holds 1 → waits 2; B holds 2 → waits 1\nSafe order: both request 1 then 2."),
        choice("predict","Predict · resource order","Which trace can create a cycle?",["Both request 1 then 2","A takes 1 then 2; B takes 2 then 1","Both use only 1","A releases 1 before taking 2"],1,"Opposite acquisition orders permit a cycle."),
        order("build","Build · bounded retry protocol","A transaction uses an idempotency key and retries only transient failures. Arrange the protocol.",["If transient and budget remains, back off then retry","Create one operation key","Stop and report terminal outcome","Attempt transaction with the same key"],[1,3,0,2],("Do not retry a business rejection. The final outcome may be success or exhausted budget.",)),
        choice("break","Break · ambiguous commit","A request times out after the server may have committed. What makes a retry safer?",["Use a new operation ID each time","Assume every timeout means rollback","Use the same key with atomic deduplication","Retry forever"],2,"The server must atomically deduplicate the same operation; retries alone cannot ensure exactly-once effects."),
        explain("contrast","Contrast · retry budget","Use a maximum attempt count and deadline. Backoff with jitter reduces synchronized retries. Release held resources before waiting; distinguish a transient fault from a permanent validation error.",request_preview="Attempts ≤ 3 total; deadline 2 s; transient only; same key; cancellation honored."),
        choice("transfer","Transfer · terminal failure","Attempt 3 of a three-attempt budget times out. What next?",["Fourth attempt immediately","Replace the key","Hide the outcome","Stop; report uncertain outcome and reconcile by key"],3,"A bounded system stops; an ambiguous result needs reconciliation."),
        explain("return","Return · explain the guarantee","Global resource ordering prevents lock cycles only when all participants follow it. Bounded retries prevent unbounded retry loops, and deduplication must be implemented at the appropriate atomic boundary.")
    ],
    [
        check("cycle","Which condition is broken by consistent lock ordering?",["Circular wait","Mutual exclusion","All contention","All latency"],0,"Ordering excludes a cycle."),
        check("budget","Three total attempts includes how many retries after the first?",["3","2","4","Unlimited"],1,"One initial attempt plus two retries."),
        check("key","Which key is reused across attempts of the same operation?",["A random new key","The password","The operation's idempotency key","No key"],2,"A stable operation key permits deduplication."),
        check("failure","Permanent invalid input: what should the retry policy do?",["Retry forever","Double the effects","Retry with a new identity","Stop and surface validation failure"],3,"Retrying permanent errors is not useful.")
    ],["docs/BOUNTYCODE_FINAL_PRD.md#j1"])

POLICY_BEFORE = """def fee(kind, total):
    if kind == "student":
        return total // 10
    return total // 5
assert fee("student", 100) == 10
assert fee("regular", 100) == 20
print("baseline passes")
"""
POLICY_AFTER = """class Checkout:
    def __init__(self, policy):
        self.policy = policy
    def fee(self, amount):
        return self.policy(amount)
student = Checkout(lambda n: n // 10)
regular = Checkout(lambda n: n // 5)
assert student.fee(100) == 10
assert regular.fee(100) == 20
weekend = Checkout(lambda n: n // 20)
assert weekend.fee(100) == 5
print("baseline and new policy pass")
"""

POLICY_REFACTOR = lesson(
    "nexus_oop_policy_refactor","nexus_oop_policy_refactor","coding.composition",
    "OOP refactoring: change a policy without breaking behavior",20,
    ["Use composition to separate a policy from its caller and protect behavior with regression tests."],
    [
        explain("feel","Feel · branches multiply","A toy checkout calculates a fee. Each new customer policy expands a conditional. First capture current behavior; do not rewrite and change behavior in one untested step."),
        explain("discover","Discover · characterize existing behavior","The two existing outcomes on 100 units are 10 and 20. These tests establish a narrow behavior contract for the later refactor.",teaching_cases=[teaching_case("Before",POLICY_BEFORE,"baseline passes","The original behavior is recorded."),teaching_case("After",POLICY_AFTER,"baseline and new policy pass","Inject a callable policy; callers use the same fee interface.")]),
        choice("predict","Predict · preserve the contract","After a pure refactor, regular fee on 100 should be?",["5","20","10","Undefined"],1,"A refactor preserves existing behavior."),
        order("build","Build · make the change safely","Arrange a behavior-preserving refactor followed by a new policy.",["Add a new policy and its test","Extract the policy interface","Capture existing behavior with tests","Run old tests after extraction"],[2,1,3,0]),
        choice("break","Break · mutation changes the result","Someone replaces the regular policy with n // 10. Which assertion catches it?",["student.fee(100)==10","weekend.fee(100)==5","regular.fee(100)==20","Checkout exists"],2,"The regular contract now fails."),
        explain("contrast","Contrast · composition and inheritance","Composition supplies a collaborator; inheritance substitutes a subtype under a base contract. Neither is automatically right. Use a small interface when behavior is interchangeable, and validate input in the owning domain."),
        choice("transfer","Transfer · test new behavior","A holiday policy charges n // 25. For 100 units, what new assertion fits?",["Equals 25","Equals 10","Equals 0","Equals 4"],3,"100 // 25 is 4; keep the earlier tests."),
        explain("return","Return · separate two commits","First preserve behavior with tests and refactor. Then add the new behavior and its tests. Explain why composition keeps the checkout logic stable.")
    ],
    [
        check("composition","What does Checkout receive?",["A policy collaborator","A global mutable fee","A database password","A hiring score"],0,"The policy is injected."),
        check("regression","What protects previous behavior?",["Changing every test","Running old behavioral tests","Removing assertions","Only a UI screenshot"],1,"Behavioral tests compare observable outputs."),
        check("new","What tests a new policy?",["A class name","A version string","An assertion for the new policy's outcome","A random delay"],2,"Assert behavior for a concrete input."),
        check("scope","Do passing small examples prove all pricing rules?",["Yes","Only in Python","Yes if compiled","No; boundaries and other cases need tests"],3,"Finite examples cover only specified cases.")
    ],["docs/BOUNTYCODE_FINAL_PRD.md#j1"],language="python")
