"""Hand-crafted lesson content for Operating Systems & Networking.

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
    # OS BASICS (lessons 1-10)
    # =========================================================================
    _lesson(
        lesson_id="os-l01-01",
        theory=(
            "Operating System: software that manages computer hardware and software resources "
            "and provides common services for computer programs."
        ),
        analogy=(
            "OS is like a restaurant manager — coordinates staff, assigns tables, manages resources."
        ),
        sections=[
            {
                "heading": "OS functions",
                "body": "Process management, memory management, file system, device drivers, security.",
            },
        ],
        code_example=_code(
            "print('OS manages hardware and software resources')"
        ),
        common_mistakes=[
            {"mistake": "Thinking OS is just Windows", "fix": "OS includes Linux, macOS, Windows, Android, iOS."},
        ],
        exercise={
            "description": "Name 3 OS functions.",
            "starter_code": "# TODO: print process management, memory management, file system",
            "hints": "Process management, memory management, file system",
            "expected_output": "(3 functions listed)",
        },
        quiz={
            "question": "OS manages?",
            "options": ["hardware and software resources", "only hardware", "only software", "nothing"],
            "correct": 0,
            "explanation": "OS manages both hardware and software resources.",
        },
        key_takeaways=[
            "OS manages hardware and software",
            "Process management, memory, file system",
            "Provides services for programs",
        ],
        next_steps="Learn process management.",
    ),
    _lesson(
        lesson_id="os-l01-02",
        theory=(
            "Process: program in execution. Process states: new, ready, running, waiting, terminated. "
            "Process Control Block (PCB) stores process information."
        ),
        analogy=(
            "Process is like a recipe being cooked — ingredients (program) become active (process)."
        ),
        sections=[
            {
                "heading": "Process states",
                "body": "New → Ready → Running → Waiting/Blocked → Terminated",
            },
        ],
        code_example=_code(
            "states = ['new', 'ready', 'running', 'waiting', 'terminated']\nprint(states)"
        ),
        common_mistakes=[
            {"mistake": "Confusing process with program", "fix": "Program = static code, process = active execution."},
        ],
        exercise={
            "description": "List 5 process states.",
            "starter_code": "states = ['new', 'ready', 'running', 'waiting', 'terminated']\n# TODO print(states)",
            "hints": "new, ready, running, waiting, terminated",
            "expected_output": "['new', 'ready', 'running', 'waiting', 'terminated']",
        },
        quiz={
            "question": "Process state =?",
            "options": ["program in execution", "static code", "data file", "nothing"],
            "correct": 0,
            "explanation": "Process is a program in execution.",
        },
        key_takeaways=[
            "Process = program in execution",
            "5 states: new, ready, running, waiting, terminated",
            "PCB stores process info",
        ],
        next_steps="Learn process scheduling.",
    ),
    _lesson(
        lesson_id="os-l01-03",
        theory=(
            "Process Scheduler: decides which process runs next on CPU. Types: First-Come First-Served (FCFS), "
            "Shortest Job First (SJF), Round Robin (RR), Priority Scheduling."
        ),
        analogy=(
            "Scheduler is like a restaurant host — decides which customer (process) gets served next."
        ),
        sections=[
            {
                "heading": "Scheduler types",
                "body": "FCFS, SJF, Round Robin, Priority Scheduling.",
            },
        ],
        code_example=_code(
            "schedulers = ['FCFS', 'SJF', 'Round Robin', 'Priority']\nprint(schedulers)"
        ),
        common_mistakes=[
            {"mistake": "Thinking all schedulers are same", "fix": "Different schedulers optimize different metrics."},
        ],
        exercise={
            "description": "Name 4 scheduler types.",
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
        next_steps="Learn memory management.",
    ),
    _lesson(
        lesson_id="os-l01-04",
        theory=(
            "Memory Management: OS manages RAM. Techniques: partitioning, paging, segmentation, virtual memory."
        ),
        analogy=(
            "Memory management is like a hotel manager — assigns rooms (memory) to guests (processes)."
        ),
        sections=[
            {
                "heading": "Memory techniques",
                "body": "Partitioning, paging, segmentation, virtual memory.",
            },
        ],
        code_example=_code(
            "techniques = ['partitioning', 'paging', 'segmentation', 'virtual memory']\nprint(techniques)"
        ),
        common_mistakes=[
            {"mistake": "Thinking memory is unlimited", "fix": "RAM is limited, OS must manage carefully."},
        ],
        exercise={
            "description": "Name 4 memory management techniques.",
            "starter_code": "techniques = ['partitioning', 'paging', 'segmentation', 'virtual memory']\n# TODO print(techniques)",
            "hints": "partitioning, paging, segmentation, virtual memory",
            "expected_output": "['partitioning', 'paging', 'segmentation', 'virtual memory']",
        },
        quiz={
            "question": "Memory management techniques?",
            "options": ["partitioning, paging, segmentation, virtual memory", "only partitioning", "only paging", "nothing"],
            "correct": 0,
            "explanation": "Multiple memory management techniques exist.",
        },
        key_takeaways=[
            "OS manages RAM",
            "Partitioning, paging, segmentation, virtual memory",
            "Virtual memory extends RAM using disk",
        ],
        next_steps="Learn file system.",
    ),
    _lesson(
        lesson_id="os-l01-05",
        theory=(
            "File System: OS organizes files into directories/folders. Operations: create, read, write, delete, open, close."
        ),
        analogy=(
            "File system is like a filing cabinet — folders organize files.",
        ),
        sections=[
            {
                "heading": "File operations",
                "body": "create, read, write, delete, open, close.",
            },
        ],
        code_example=_code(
            "ops = ['create', 'read', 'write', 'delete', 'open', 'close']\nprint(ops)"
        ),
        common_mistakes=[
            {"mistake": "Thinking files are just names", "fix": "Files have metadata (size, date, permissions)."},
        ],
        exercise={
            "description": "List 6 file operations.",
            "starter_code": "ops = ['create', 'read', 'write', 'delete', 'open', 'close']\n# TODO print(ops)",
            "hints": "create, read, write, delete, open, close",
            "expected_output": "['create', 'read', 'write', 'delete', 'open', 'close']",
        },
        quiz={
            "question": "File operation?",
            "options": ["create, read, write, delete, open, close", "only read and write", "only create and delete", "nothing"],
            "correct": 0,
            "explanation": "Multiple file operations exist.",
        },
        key_takeaways=[
            "File system organizes files",
            "create, read, write, delete, open, close",
            "Files have metadata",
        ],
        next_steps="Learn device management.",
    ),
    _lesson(
        lesson_id="os-l01-06",
        theory=(
            "Device Management: OS manages I/O devices via device drivers. Each device has a device controller."
        ),
        analogy=(
            "Device management is like a translation service — OS talks to devices through drivers."
        ),
        sections=[
            {
                "heading": "Device management",
                "body": "Device drivers, device controllers, I/O operations.",
            },
        ],
        code_example=_code(
            "devices = ['keyboard', 'mouse', 'printer', 'monitor', 'disk']\nprint(devices)"
        ),
        common_mistakes=[
            {"mistake": "Thinking OS talks directly to hardware", "fix": "OS uses device drivers as intermediaries."},
        ],
        exercise={
            "description": "Name 4 devices.",
            "starter_code": "devices = ['keyboard', 'mouse', 'printer', 'monitor', 'disk']\n# TODO print(devices)",
            "hints": "keyboard, mouse, printer, monitor, disk",
            "expected_output": "['keyboard', 'mouse', 'printer', 'monitor', 'disk']",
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
        lesson_id="os-l01-07",
        theory=(
            "Security: OS protects resources from unauthorized access. Authentication, authorization, encryption."
        ),
        analogy=(
            "OS security is like a bouncer — checks ID before letting anyone in.",
        ),
        sections=[
            {
                "heading": "Security",
                "body": "Authentication, authorization, encryption.",
            },
        ],
        code_example=_code(
            "security = ['authentication', 'authorization', 'encryption']\nprint(security)"
        ),
        common_mistakes=[
            {"mistake": "Thinking OS is automatically secure", "fix": "OS needs proper configuration and updates."},
        ],
        exercise={
            "description": "Name 3 security mechanisms.",
            "starter_code": "security = ['authentication', 'authorization', 'encryption']\n# TODO print(security)",
            "hints": "authentication, authorization, encryption",
            "expected_output": "['authentication', 'authorization', 'encryption']",
        },
        quiz={
            "question": "OS security does?",
            "options": ["protects resources from unauthorized access", "creates users", "deletes files", "nothing"],
            "correct": 0,
            "explanation": "OS security protects resources from unauthorized access.",
        },
        key_takeaways=[
            "OS protects resources",
            "Authentication, authorization, encryption",
            "Proper configuration needed",
        ],
        next_steps="Learn virtual memory.",
    ),
    _lesson(
        lesson_id="os-l01-08",
        theory=(
            "Virtual Memory: OS uses disk space as extension of RAM. Allows programs larger than physical memory."
        ),
        analogy=(
            "Virtual memory is like using a notebook when your brain (RAM) is full.",
        ),
        sections=[
            {
                "heading": "Virtual memory",
                "body": "OS uses disk space as extension of RAM. Allows programs larger than physical memory.",
            },
        ],
        code_example=_code(
            "print('Virtual memory extends RAM using disk space')"
        ),
        common_mistakes=[
            {"mistake": "Thinking virtual memory is faster than RAM", "fix": "Disk is much slower than RAM."},
        ],
        exercise={
            "description": "What does virtual memory do?",
            "starter_code": "# TODO: print('extends RAM using disk space')",
            "hints": "extends RAM using disk space",
            "expected_output": "extends RAM using disk space",
        },
        quiz={
            "question": "Virtual memory uses?",
            "options": ["disk space as extension of RAM", "only RAM", "only disk", "nothing"],
            "correct": 0,
            "explanation": "Virtual memory uses disk space as extension of RAM.",
        },
        key_takeaways=[
            "Virtual memory extends RAM using disk",
            "Allows programs larger than physical memory",
            "Disk is slower than RAM",
        ],
        next_steps="Learn deadlock.",
    ),
    _lesson(
        lesson_id="os-l01-09",
        theory=(
            "Deadlock: two or more processes blocked forever, each waiting for the other. Conditions: mutual exclusion, "
            "hold and wait, no preemption, circular wait."
        ),
        analogy=(
            "Deadlock is like two people each holding one key needed by the other — neither can proceed."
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
            {"mistake": "Thinking deadlock can always be prevented", "fix": "Deadlock can be prevented, avoided, detected, or ignored."},
        ],
        exercise={
            "description": "Name 4 deadlock conditions.",
            "starter_code": "conditions = ['mutual exclusion', 'hold and wait', 'no preemption', 'circular wait']\n# TODO print(conditions)",
            "hints": "mutual exclusion, hold and wait, no preemption, circular wait",
            "expected_output": "['mutual exclusion', 'hold and wait', 'no preemption', 'circular wait']",
        },
        quiz={
            "question": "Deadlock =?",
            "options": ["processes blocked forever, each waiting for other", "processes running fast", "processes terminated", "nothing"],
            "correct": 0,
            "explanation": "Deadlock = processes blocked forever, each waiting for the other.",
        },
        key_takeaways=[
            "Deadlock = processes blocked forever",
            "4 conditions: mutual exclusion, hold and wait, no preemption, circular wait",
            "Can be prevented, avoided, detected, ignored",
        ],
        next_steps="Learn file system.",
    ),
    _lesson(
        lesson_id="os-l01-10",
        theory=(
            "File System: OS organizes files into directories/folders. Operations: create, read, write, delete, open, close."
        ),
        analogy=(
            "File system is like a filing cabinet — folders organize files.",
        ),
        sections=[
            {
                "heading": "File operations",
                "body": "create, read, write, delete, open, close.",
            },
        ],
        code_example=_code(
            "ops = ['create', 'read', 'write', 'delete', 'open', 'close']\nprint(ops)"
        ),
        common_mistakes=[
            {"mistake": "Thinking files are just names", "fix": "Files have metadata (size, date, permissions)."},
        ],
        exercise={
            "description": "List 6 file operations.",
            "starter_code": "ops = ['create', 'read', 'write', 'delete', 'open', 'close']\n# TODO print(ops)",
            "hints": "create, read, write, delete, open, close",
            "expected_output": "['create', 'read', 'write', 'delete', 'open', 'close']",
        },
        quiz={
            "question": "File operation?",
            "options": ["create, read, write, delete, open, close", "only read and write", "only create and delete", "nothing"],
            "correct": 0,
            "explanation": "Multiple file operations exist.",
        },
        key_takeaways=[
            "File system organizes files",
            "create, read, write, delete, open, close",
            "Files have metadata",
        ],
        next_steps="OS fundamentals complete.",
    ),
]))