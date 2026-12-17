"""Draft cross-domain diagnostic probes. Never auto-promote.

Suggested skill IDs are provisional mappings, not publication approval.
Transfer items are candidates requiring independent novelty review.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Probe:
    id: str
    prompt: str
    correct: str
    misconception: str
    other: str
    purpose: str
    version: str = "1"
    trust_status: str = "draft"
    publication_status: str = "unpublished"

    def grade(self, answer: str) -> str:
        if answer not in (self.correct, self.misconception, self.other):
            raise ValueError("invalid_option")
        if answer == self.correct:
            return "correct"
        return "supporting" if answer == self.misconception else "other"


@dataclass(frozen=True)
class Model:
    subject: str
    id: str
    suggested_skill_id: Optional[str]
    explanation: str
    repair: str
    probes: tuple[Probe, ...]


ROWS = [
    ["programming", "prog.scalar_copy", "coding.variables", "Scalar assignment copies the current numeric value.", "Trace the two scalar variables.", "x=4; y=x; x=9. What is y?", "4", "9", "0", "a=2; b=a; a=7. What is b?", "2", "7", "0", "A numeric snapshot copies 8 before the score rises to 12. Snapshot?", "8", "12", "20"],
    ["c", "c.pointer_value_probe", "c.pointers", "Dereferencing a valid pointer accesses its object.", "Draw address and value boxes.", "int x=4; int *p=&x; *p=9; What is x?", "9", "4", "An address", "int a=3; int *q=&a; a=8; What is *q?", "8", "3", "An address", "int n=1; int *r=&n; *r+=4; What is n?", "5", "1", "4"],
    ["cpp", "cpp.reference_alias_probe", "cpp.object_lifetime", "An lvalue reference aliases its object.", "Trace an int and its reference.", "int a=2; int& b=a; b=5; What is a?", "5", "2", "0", "int x=7; int& y=x; x=3; What is y?", "3", "7", "0", "int count=6; int& alias=count; alias--; What is count?", "5", "6", "7"],
    ["python", "python.list_alias_probe", "python.object_references", "List assignment binds names to the same object.", "Compare assignment with list.copy().", "a=[1]; b=a; b.append(2); What is a?", "[1, 2]", "[1]", "[2]", "x=[4,5]; y=x; y[0]=8; What is x?", "[8, 5]", "[4, 5]", "[8]", "scores=[3]; backup=scores; scores.clear(); What is backup?", "[]", "[3]", "None"],
    ["java", "java.array_alias_probe", "java.arrays", "Array assignment copies a reference, not elements.", "Draw two references to one array.", "int[] a={1}; int[] b=a; b[0]=7; What is a[0]?", "7", "1", "0", "int[] x={2}; int[] y=x; x[0]=4; What is y[0]?", "4", "2", "0", "int[] marks={8}; int[] snapshot=marks; marks[0]++; What is snapshot[0]?", "9", "8", "0"],
    ["dsa", "dsa.closed_binary_search_probe", "dsa.binary_search", "With inclusive bounds, exclude a ruled-out midpoint.", "Trace a shrinking closed interval.", "Inclusive ascending binary search: a[mid]<target. New low?", "mid+1", "mid", "mid-1", "Inclusive bounds: low=3, high=4, mid=3 and a[3]<target. New low?", "4", "3", "2", "Search [2,5,8,11] for 9 with inclusive bounds. At mid=2, value=8. New low?", "3", "2", "1"],
    ["computational_thinking", "ct.accumulator_probe", "computational_thinking.counters_accumulators", "An accumulator retains prior contributions.", "Trace a running total.", "s=0; for v in [2,3]: s=s+v. Final s?", "5", "3", "2", "t=0; for v in [4,1,2]: t=t+v. Final t?", "7", "2", "4", "A bill starts at zero and adds 6 then 9. Total?", "15", "9", "6"],
    ["pseudocode", "pseudocode.exclusive_bound_probe", "pseudocode.iteration", "Starting at zero, incrementing by one while i<n visits n indices.", "List indices before tracing.", "i=0; while i<4 increment by 1. Iterations?", "4", "5", "3", "i=0; while i<7 increment by 1. Iterations?", "7", "8", "6", "Array has 3 cells; i starts at 0, repeats while i<3, increments by 1. Visits?", "3", "4", "2"],
    ["aptitude", "aptitude.weighted_average_probe", "aptitude.averages", "Overall mean is total sum divided by total count.", "Convert group means to totals.", "2 people average 10, 6 average 30. Overall mean?", "25", "20", "40", "3 people average 20, 1 averages 40. Overall mean?", "25", "30", "60", "10 students average 60, 30 average 80. Overall mean?", "75", "70", "140"],
    ["reasoning", "reasoning.converse_probe", "reasoning.syllogisms", "All A are B does not imply all B are A.", "Draw A inside B.", "All cats are mammals. Must all mammals be cats?", "No", "Yes", "Only if cats exist", "All squares are rectangles. Must all rectangles be squares?", "No", "Yes", "Only if squares exist", "All team A members have badges. Jo has a badge. Must Jo be in team A?", "No", "Yes", "Only if team A exists"],
    ["verbal", "verbal.agreement_probe", "verbal.grammar", "The head noun governs agreement in these sentences.", "Underline the head noun.", "The box of pencils ___ on the desk. Present tense.", "is", "are", "were", "The list of names ___ ready. Present tense.", "is", "are", "were", "The key to the cabinets ___ missing. Present tense.", "is", "are", "were"],
    ["sql", "sql.null_predicate_probe", "sql.where_filtering", "Use IS NULL to test for SQL nullness.", "Compare equality and null predicates.", "Which predicate selects NULL values in col?", "col IS NULL", "col = NULL", "col <> NULL", "Select rows with NULL manager_id.", "manager_id IS NULL", "manager_id = NULL", "manager_id <> NULL", "Select orders with NULL shipped_at.", "shipped_at IS NULL", "shipped_at = NULL", "shipped_at <> NULL"],
    ["dbms", "dbms.primary_key_probe", "sql.constraints", "Primary keys enforce uniqueness.", "Mark duplicate keys in a sample table.", "Can two rows share a single-column primary key?", "No", "Yes", "Only in small tables", "Can duplicate values occur in a single-column primary key if other columns differ?", "No", "Yes", "Only in small tables", "Two students have the same name. Can that name column alone be the primary key?", "No", "Yes", "Only if ages differ"],
    ["os", "os.fragmentation_probe", "os.memory_management", "Waste inside allocated memory is internal fragmentation.", "Shade unused space inside allocated blocks.", "4 KiB block holds 3 KiB. Name the waste inside it.", "Internal fragmentation", "External fragmentation", "Page fault", "16-byte allocation holds 13 bytes. Name the waste inside it.", "Internal fragmentation", "External fragmentation", "Deadlock", "A 4 KiB allocated page holds only 1000 bytes. Name the unused space inside it.", "Internal fragmentation", "External fragmentation", "Context switch"],
    ["cn", "cn.tcp_boundary_probe", "networking.tcp_ip_stack", "TCP preserves ordered bytes, not application send boundaries.", "Draw writes arriving in a single read.", "Can two TCP writes arrive in one application read?", "Yes", "No", "Only with UDP", "Can one TCP write require multiple reads?", "Yes", "No", "Only with UDP", "Can one TCP read return only part of an application message?", "Yes", "No", "Only with UDP"],
    ["oop", "oop.dispatch_probe", "coding.polymorphism", "Java overridden instance methods use runtime receiver type.", "Trace declared and actual types.", "Java: Animal a=new Dog(); Dog overrides speak(). Which speak runs?", "Dog", "Animal", "Neither", "Java: Shape s=new Circle(); Circle overrides draw(). Which draw runs?", "Circle", "Shape", "Neither", "Java: Vehicle v=new Car(); Car overrides start(). Which start runs?", "Car", "Vehicle", "Neither"],
    ["interview", "interview.nested_count_probe", "technical_interview.complexity_explanation", "Two full independent n-iteration loops multiply counts.", "Count iterations for n=2 and n=3.", "Two nested loops each run n times. Body count?", "n squared", "2n", "n", "For n=5, two full nested n-loops. Body count?", "25", "10", "5", "Compare every ordered pair from n elements, constant work per pair. Complexity?", "O(n^2)", "O(n)", "O(log n)"],
]

MODELS = {}
for subject, code, skill, explanation, repair, *items in ROWS:
    probes = tuple(
        Probe(f"{code}.v1.{i+1}", *items[i*4:i*4+4],
              "diagnostic" if i < 2 else "transfer")
        for i in range(3)
    )
    MODELS[code] = Model(subject, code, skill, explanation, repair, probes)

PROBES = {p.id: p for m in MODELS.values() for p in m.probes}

# Distinct guided items: formative only; never counted as independent mastery.
_REPAIR_ROWS = [
    ["prog.scalar_copy","x=6; y=x; x=2. Which statement is true?","y retains 6","y becomes 2","x remains 6"],
    ["c.pointer_value_probe","int x=5; int *p=&x; *p=8; Which object changes?","x changes to 8","Only p changes","Neither changes"],
    ["cpp.reference_alias_probe","int a=3; int& r=a; r=10; What is a?","10","3","0"],
    ["python.list_alias_probe","a=[2]; b=a; a.append(4). What is b?","[2, 4]","[2]","[4]"],
    ["java.array_alias_probe","int[] x={5}; int[] y=x; y[0]=3; What is x[0]?","3","5","0"],
    ["dsa.closed_binary_search_probe","Inclusive ascending search: mid=5, a[5]<target. Which index is the first remaining candidate?","6","5","4"],
    ["ct.accumulator_probe","total=0; add 3, then 8, then 1. What is total?","12","1","3"],
    ["pseudocode.exclusive_bound_probe","i starts at 0; while i<6, increment by 1. Last visited i before increment?","5","6","4"],
    ["aptitude.weighted_average_probe","One person averages 20 and three average 40. Combined average?","35","30","60"],
    ["reasoning.converse_probe","All roses are plants. A tree is a plant. Must it be a rose?","No","Yes","Only if roses exist"],
    ["verbal.agreement_probe","The basket of apples ___ heavy. Present tense.","is","are","were"],
    ["sql.null_predicate_probe","Choose the WHERE condition for a NULL email.","email IS NULL","email = NULL","email <> NULL"],
    ["dbms.primary_key_probe","A table already contains primary key 7. May another row use 7 as that primary key?","No","Yes","Only if other fields differ"],
    ["os.fragmentation_probe","A fixed 64-byte allocation stores 60 bytes. What is the four-byte unused space within it?","Internal fragmentation","External fragmentation","Deadlock"],
    ["cn.tcp_boundary_probe","A sender writes two messages to a TCP socket. Can the receiver get both in a single read?","Yes","No","Only with UDP"],
    ["oop.dispatch_probe","Java: Parent p=new Child(); Child overrides run(). Which run executes?","Child","Parent","Neither"],
    ["interview.nested_count_probe","Two nested loops each execute four times per outer iteration (outer runs four times). Total body executions?","16","8","4"],
]
REPAIR_PROBES = {code: Probe(f"{code}.v1.repair", prompt, correct, wrong, other, "repair")
                 for code, prompt, correct, wrong, other in _REPAIR_ROWS}
ALL_PROBES = {**PROBES, **{p.id: p for p in REPAIR_PROBES.values()}}

# Delayed retrieval items are separate from diagnostic, guided and transfer items.
_RETENTION_ROWS = [
    ["prog.scalar_copy","An integer variable holds 15. You assign its value to saved, then set the original to 21. What is saved?","15","21","36"],
    ["c.pointer_value_probe","int a=2; int *p=&a; *p=*p+3; What is a?","5","2","3"],
    ["cpp.reference_alias_probe","int x=11; int& ref=x; x=6; What is ref?","6","11","0"],
    ["python.list_alias_probe","first=[1,2]; second=first; second.pop(); What is first?","[1]","[1, 2]","[2]"],
    ["java.array_alias_probe","int[] a={4,5}; int[] b=a; a[1]=9; What is b[1]?","9","5","4"],
    ["dsa.closed_binary_search_probe","In inclusive binary search, low=8, high=9, mid=8, a[8]<target. Which new low guarantees progress?","9","8","7"],
    ["ct.accumulator_probe","A counter of points starts at 2, then adds 4 and 7. What total should it hold?","13","7","2"],
    ["pseudocode.exclusive_bound_probe","A loop starts with i=0 and increments by one while i<9. How many times is its body run?","9","10","8"],
    ["aptitude.weighted_average_probe","A group of 4 has average 15, a group of 6 has average 25. Combined average?","21","20","40"],
    ["reasoning.converse_probe","All violinists are musicians. Sam is a musician. Must Sam be a violinist?","No","Yes","Only if violinists exist"],
    ["verbal.agreement_probe","The cover of these books ___ blue. Present tense.","is","are","were"],
    ["sql.null_predicate_probe","Find rows where the optional phone field is NULL. Which predicate?","phone IS NULL","phone = NULL","phone <> NULL"],
    ["dbms.primary_key_probe","The primary key of a product table is product_id. Two rows have product_id 12 but different prices. Is this allowed?","No","Yes","Only if prices differ"],
    ["os.fragmentation_probe","A fixed 8 KiB block contains 6 KiB of data. Name the wasted space inside the block.","Internal fragmentation","External fragmentation","Page fault"],
    ["cn.tcp_boundary_probe","TCP sends a continuous stream. Does each socket read necessarily correspond to exactly one send?","No","Yes","Only for small messages"],
    ["oop.dispatch_probe","Java: Account a=new SavingsAccount(); SavingsAccount overrides fee(). Which fee runs?","SavingsAccount","Account","Neither"],
    ["interview.nested_count_probe","For an array of n elements, an algorithm performs a constant operation for every pair of indices i,j independently. Complexity?","O(n^2)","O(n)","O(log n)"],
]
RETENTION_PROBES = {code: Probe(f"{code}.v1.retention", prompt, correct, wrong, other, "retention")
                    for code, prompt, correct, wrong, other in _RETENTION_ROWS}
ALL_PROBES.update({p.id: p for p in RETENTION_PROBES.values()})
