"""Hand-crafted lesson content for Operating Systems & Networking (batch 2).

Lesson ID format: os-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_OS_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_OS_LESSONS.update(dict([

    # =========================================================================
    # OS BATCH 2 (lessons 11-20)
    # =========================================================================
    _lesson(
        lesson_id="os-l02-01",
        theory=(
            "Process scheduling algorithms: FCFS (First Come First Served), SJF (Shortest Job First), "
            "Round Robin, Priority."
        ),
        analogy=(
            "Scheduler is like a restaurant host — decides which customer gets served next."
        ),
        sections=[
            {
                "heading": "Scheduler types",
                "body": "FCFS, SJF, Round Robin, Priority.",
            },
        ],
        code_example=_code(
            "schedulers = ['FCFS', 'SJF', 'Round Robin', 'Priority']\nprint(schedulers)"
        ),
        common_mistakes=[
            {"mistake": "Thinking all schedulers are same", "fix": "Different schedulers optimize different metrics."},
        ],
        exercise={
            "description": "List 4 scheduler types.",
            "starter_code": "schedulers = ['FCFS', 'SJF', 'Round Robin', 'Priority']\n# TODO print(schedulers)",
            "hints": "FCFS, SJF, Round Robin, Priority",
            "expected_output": "['FCFS', 'SJF', 'Round Robin', 'Priority']",
        },
        quiz={
            "question": "Scheduler does?",
            "options": ["decides which process runs next", "creates processes", "deletes processes", "nothing"],
            "correct": 0,
            "explanation": "Scheduler decides which process runs next on CPU.",
        },
        key_takeaways=[
            "Scheduler decides process order",
            "FCFS, SJF, Round Robin, Priority",
            "Different schedulers for different goals",
        ],
        next_steps="Learn Round Robin.",
    ),
    _lesson(
        lesson_id="os-l02-02",
        theory=(
            "Round Robin: each process gets fixed time slice (quantum). If not done, goes to back of queue."
        ),
        analogy=(
            "Round Robin is like taking turns — everyone gets equal time."
        ),
        sections=[
            {
                "heading": "Round Robin",
                "body": "Each process gets time quantum. If not done, goes to back of ready queue.",
            },
        ],
        code_example=_code(
            "quantum = 4\nprocesses = [5, 3, 8]\n# Simulate Round Robin\nfor p in processes:\n    print(f'Process {p}: runs {min(p, quantum)}, remaining {max(0, p - quantum)}')"
        ),
        common_mistakes=[
            {"mistake": "Forgetting to requeue unfinished processes", "fix": "Unfinished processes go back to queue."},
        ],
        exercise={
            "description": "Round Robin with quantum 4, processes [5, 3, 8].",
            "starter_code": "processes = [5, 3, 8]\nquantum = 4\n# TODO simulate Round Robin",
            "hints": "P1: runs 4, remains 1. P2: runs 3, done. P3: runs 4, remains 4.",
            "expected_output": "P1: runs 4, remains 1. P2: runs 3, done. P3: runs 4, remains 4.",
        },
        quiz={
            "question": "Round Robin uses?",
            "options": ["time quantum", "no time limit", "infinite time", "nothing"],
            "correct": 0,
            "explanation": "Round Robin uses time quantum (fixed time slice).",
        },
        key_takeaways=[
            "Round Robin uses time quantum",
            "Each process gets equal time",
            "Unfinished processes go back to queue",
        ],
        next_steps="Learn SJF.",
    ),
    _lesson(
        lesson_id="os-l02-03",
        theory=(
            "SJF (Shortest Job First): schedule shortest job first. Minimizes average waiting time."
        ),
        analogy=(
            "SJF is like serving quick customers first at a coffee shop.",
        ),
        sections=[
            {
                "heading": "SJF",
                "body": "Schedule shortest job first.",
            },
        ],
        code_example=_code(
            "jobs = [5, 3, 8, 2]\njobs.sort()\nprint(jobs)  # [2, 3, 5, 8]"
        ),
        common_mistakes=[
            {"mistake": "Thinking SJF is always best", "fix": "SJF can starve long jobs."},
        ],
        exercise={
            "description": "Sort jobs [5, 3, 8, 2] by SJF.",
            "starter_code": "jobs = [5, 3, 8, 2]\n# TODO jobs.sort()\n# TODO print(jobs)",
            "hints": "jobs.sort() → [2, 3, 5, 8]",
            "expected_output": "[2, 3, 5, 8]",
        },
        quiz={
            "question": "SJF schedules?",
            "options": ["shortest job first", "longest job first", "random", "nothing"],
            "correct": 0,
            "explanation": "SJF schedules shortest job first.",
        },
        key_takeaways=[
            "SJF schedules shortest job first",
            "Minimizes average waiting time",
            "Can starve long jobs",
        ],
        next_steps="Learn Priority Scheduling.",
    ),
    _lesson(
        lesson_id="os-l02-04",
        theory=(
            "Priority Scheduling: each process has priority. Higher priority runs first."
        ),
        analogy=(
            "Priority Scheduling is like VIP line — priority customers served first.",
        ),
        sections=[
            {
                "heading": "Priority Scheduling",
                "body": "Schedule by priority. Higher priority = runs first.",
            },
        ],
        code_example=_code(
            "processes = [(3, 'P1'), (1, 'P2'), (5, 'P3')]\nprocesses.sort(reverse=True)\nprint(processes)"
        ),
        common_mistakes=[
            {"mistake": "Starving low priority processes", "fix": "Use aging to increase priority over time."},
        ],
        exercise={
            "description": "Sort processes [(3, 'P1'), (1, 'P2'), (5, 'P3')] by priority.",
            "starter_code": "processes = [(3, 'P1'), (1, 'P2'), (5, 'P3')]\n# TODO processes.sort(reverse=True)\n# TODO print(processes)",
            "hints": "processes.sort(reverse=True) → [(5, 'P3'), (3, 'P1'), (1, 'P2')]",
            "expected_output": "[(5, 'P3'), (3, 'P1'), (1, 'P2')]",
        },
        quiz={
            "question": "Priority Scheduling schedules?",
            "options": ["highest priority first", "lowest priority first", "random", "nothing"],
            "correct": 0,
            "explanation": "Priority Scheduling schedules highest priority first.",
        },
        key_takeaways=[
            "Priority Scheduling schedules by priority",
            "Higher priority runs first",
            "Can starve low priority",
        ],
        next_steps="Learn deadlock.",
    ),
    _lesson(
        lesson_id="os-l02-05",
        theory=(
            "Deadlock: two or more processes blocked forever, each waiting for resource held by other."
        ),
        analogy=(
            "Deadlock is like two people each holding one key needed by the other.",
        ),
        sections=[
            {
                "heading": "Deadlock conditions",
                "body": "Mutual exclusion, hold and wait, no preemption, circular wait.",
            },
        ],
        code_example=_code(
            "conditions = ['mutual exclusion', 'hold and wait', 'no preemption', 'circular wait']\nprint(conditions)"
        ),
        common_mistakes=[
            {"mistake": "Thinking deadlock always happens", "fix": "Deadlock needs all 4 conditions."},
        ],
        exercise={
            "description": "List 4 deadlock conditions.",
            "starter_code": "conditions = ['mutual exclusion', 'hold and wait', 'no preemption', 'circular wait']\n# TODO print(conditions)",
            "hints": "mutual exclusion, hold and wait, no preemption, circular wait",
            "expected_output": "['mutual exclusion', 'hold and wait', 'no preemption', 'circular wait']",
        },
        quiz={
            "question": "Deadlock needs?",
            "options": ["4 conditions: mutual exclusion, hold and wait, no preemption, circular wait", "only mutual exclusion", "only hold and wait", "nothing"],
            "correct": 0,
            "explanation": "Deadlock needs all 4 conditions.",
        },
        key_takeaways=[
            "Deadlock = processes blocked forever",
            "4 conditions needed",
            "Can be prevented, avoided, detected, ignored",
        ],
        next_steps="Learn deadlock prevention.",
    ),
    _lesson(
        lesson_id="os-l02-06",
        theory=(
            "Deadlock prevention: ensure at least one condition cannot hold. "
            "Deadlock avoidance: use Banker's algorithm to avoid unsafe states."
        ),
        analogy=(
            "Deadlock prevention is like removing one condition; avoidance is like careful planning."
        ),
        sections=[
            {
                "heading": "Deadlock prevention vs avoidance",
                "body": "Prevention: break one condition. Avoidance: Banker's algorithm.",
            },
        ],
        code_example=_code(
            "methods = ['prevention', 'avoidance', 'detection', 'ignorance']\nprint(methods)"
        ),
        common_mistakes=[
            {"mistake": "Thinking prevention is always best", "fix": "Each method has trade-offs."},
        ],
        exercise={
            "description": "List 4 deadlock handling methods.",
            "starter_code": "methods = ['prevention', 'avoidance', 'detection', 'ignorance']\n# TODO print(methods)",
            "hints": "prevention, avoidance, detection, ignorance",
            "expected_output": "['prevention', 'avoidance', 'detection', 'ignorance']",
        },
        quiz={
            "question": "Deadlock handling methods?",
            "options": ["prevention, avoidance, detection, ignorance", "only prevention", "only avoidance", "nothing"],
            "correct": 0,
            "explanation": "Four methods: prevention, avoidance, detection, ignorance.",
        },
        key_takeaways=[
            "4 methods: prevention, avoidance, detection, ignorance",
            "Each has trade-offs",
            "Choose based on system needs",
        ],
        next_steps="Learn Banker's algorithm.",
    ),
    _lesson(
        lesson_id="os-l02-07",
        theory=(
            "Banker's algorithm: deadlock avoidance. Checks if granting request leads to safe state."
        ),
        analogy=(
            "Banker's algorithm is like a banker checking if loan is safe before lending.",
        ),
        sections=[
            {
                "heading": "Banker's algorithm",
                "body": "Check if state is safe before allocating resources.",
            },
        ],
        code_example=_code(
            "available = [3, 3, 2]\nmax_need = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]\nprint('Banker\\'s algorithm checks safe state')"
        ),
        common_mistakes=[
            {"mistake": "Thinking Banker's algorithm always works", "fix": "Banker's algorithm requires knowing max needs in advance."},
        ],
        exercise={
            "description": "What does Banker's algorithm check?",
            "starter_code": "# TODO answer: safe state",
            "hints": "Banker's algorithm checks if granting request leads to safe state",
            "expected_output": "safe state",
        },
        quiz={
            "question": "Banker's algorithm checks?",
            "options": ["safe state", "unsafe state", "deadlock", "nothing"],
            "correct": 0,
            "explanation": "Banker's algorithm checks if state is safe before allocating.",
        },
        key_takeaways=[
            "Banker's algorithm avoids deadlock",
            "Checks safe state",
            "Requires knowing max needs",
        ],
        next_steps="Learn memory management.",
    ),
    _lesson(
        lesson_id="os-l02-08",
        theory=(
            "Memory Management: partitioning, paging, segmentation. Virtual memory extends RAM."
        ),
        analogy=(
            "Memory management is like a hotel manager assigning rooms to guests.",
        ),
        sections=[
            {
                "heading": "Memory management",
                "body": "Partitioning, paging, segmentation, virtual memory.",
            },
        ],
        code_example=_code(
            "techniques = ['partitioning', 'paging', 'segmentation', 'virtual memory']\nprint(techniques)"
        ),
        common_mistakes=[
            {"mistake": "Thinking paging and segmentation are same", "fix": "Paging divides into fixed pages; segmentation divides into variable segments."},
        ],
        exercise={
            "description": "List 4 memory management techniques.",
            "starter_code": "techniques = ['partitioning', 'paging', 'segmentation', 'virtual memory']\n# TODO print(techniques)",
            "hints": "partitioning, paging, segmentation, virtual memory",
            "expected_output": "['partitioning', 'paging', 'segmentation', 'virtual memory']",
        },
        quiz={
            "question": "Paging divides memory into?",
            "options": ["fixed-size pages", "variable segments", "random sizes", "nothing"],
            "correct": 0,
            "explanation": "Paging divides memory into fixed-size pages.",
        },
        key_takeaways=[
            "Paging divides into fixed pages",
            "Segmentation divides into variable segments",
            "Virtual memory extends RAM",
        ],
        next_steps="Learn file system.",
    ),
    _lesson(
        lesson_id="os-l02-09",
        theory=(
            "File System: organizes files into directories. Operations: create, read, write, delete, open, close, rename."
        ),
        analogy=(
            "File system is like a filing cabinet — folders organize files.",
        ),
        sections=[
            {
                "heading": "File system",
                "body": "create, read, write, delete, open, close, rename.",
            },
        ],
        code_example=_code(
            "ops = ['create', 'read', 'write', 'delete', 'open', 'close', 'rename']\nprint(ops)"
        ),
        common_mistakes=[
            {"mistake": "Thinking files are just names", "fix": "Files have metadata (size, date, permissions, owner)."},
        ],
        exercise={
            "description": "List 7 file operations.",
            "starter_code": "ops = ['create', 'read', 'write', 'delete', 'open', 'close', 'rename']\n# TODO print(ops)",
            "hints": "create, read, write, delete, open, close, rename",
            "expected_output": "['create', 'read', 'write', 'delete', 'open', 'close', 'rename']",
        },
        quiz={
            "question": "File system organizes?",
            "options": ["files into directories", "only files", "only directories", "nothing"],
            "correct": 0,
            "explanation": "File system organizes files into directories.",
        },
        key_takeaways=[
            "File system organizes files",
            "7 operations: create, read, write, delete, open, close, rename",
            "Files have metadata",
        ],
        next_steps="Learn device management.",
    ),
    _lesson(
        lesson_id="os-l02-10",
        theory=(
            "Device Management: OS manages I/O devices via device drivers. Buffering, spooling."
        ),
        analogy=(
            "Device management is like a translation service — OS talks to devices through drivers.",
        ),
        sections=[
            {
                "heading": "Device management",
                "body": "Device drivers, device controllers, I/O operations, buffering, spooling.",
            },
        ],
        code_example=_code(
            "devices = ['keyboard', 'mouse', 'printer', 'monitor', 'disk', 'scanner']\nprint(devices)"
        ),
        common_mistakes=[
            {"mistake": "Thinking OS talks directly to hardware", "fix": "OS uses device drivers as intermediaries."},
        ],
        exercise={
            "description": "List 6 I/O devices.",
            "starter_code": "devices = ['keyboard', 'mouse', 'printer', 'monitor', 'disk', 'scanner']\n# TODO print(devices)",
            "hints": "keyboard, mouse, printer, monitor, disk, scanner",
            "expected_output": "['keyboard', 'mouse', 'printer', 'monitor', 'disk', 'scanner']",
        },
        quiz={
            "question": "Device driver does?",
            "options": ["translates OS commands to device commands", "creates devices", "deletes devices", "nothing"],
            "correct": 0,
            "explanation": "Device driver translates OS commands to device-specific commands.",
        },
        key_takeaways=[
            "OS manages I/O devices",
            "Device drivers translate commands",
            "Device controllers manage hardware",
        ],
        next_steps="Learn security.",
    ),
    _lesson(
        lesson_id="os-l02-10",
        theory=(
            "Security: OS protects resources via authentication, authorization, encryption, access control."
        ),
        analogy=(
            "OS security is like a bouncer — checks ID before letting anyone in.",
        ),
        sections=[
            {
                "heading": "Security",
                "body": "Authentication, authorization, encryption, access control.",
            },
        ],
        code_example=_code(
            "security = ['authentication', 'authorization', 'encryption', 'access control']\nprint(security)"
        ),
        common_mistakes=[
            {"mistake": "Thinking OS is automatically secure", "fix": "OS needs proper configuration and updates."},
        ],
        exercise={
            "description": "List 4 security mechanisms.",
            "starter_code": "security = ['authentication', 'authorization', 'encryption', 'access control']\n# TODO print(security)",
            "hints": "authentication, authorization, encryption, access control",
            "expected_output": "['authentication', 'authorization', 'encryption', 'access control']",
        },
        quiz={
            "question": "OS security protects?",
            "options": ["resources from unauthorized access", "creates users", "deletes files", "nothing"],
            "correct": 0,
            "explanation": "OS security protects resources from unauthorized access.",
        },
        key_takeaways=[
            "OS protects resources",
            "Authentication, authorization, encryption, access control",
            "Proper configuration needed",
        ],
        next_steps="OS fundamentals complete.",
    ),
]))