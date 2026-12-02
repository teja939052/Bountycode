"""Hand-crafted lesson content for Operating Systems & Networking batch 4 (lessons 21-30).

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


HAND_CRAFTED_OS_BATCH4_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_OS_BATCH4_LESSONS.update(dict([

    # =========================================================================
    # OS BATCH 4 (lessons 21-30)
    # =========================================================================
    _lesson(
        lesson_id="os-l03-01",
        theory=(
            "Deadlock: two or more processes blocked forever, each waiting for resource held by other. "
            "Conditions: mutual exclusion, hold and wait, no preemption, circular wait."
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
            {"mistake": "Thinking deadlock always happens", "fix": "Deadlock needs all 4 conditions."},
        ],
        exercise={
            "description": "List 4 deadlock conditions.",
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
            "Can be prevented, avoided, detected, or ignored",
        ],
        next_steps="Learn Banker's algorithm.",
    ),
    _lesson(
        lesson_id="os-l03-02",
        theory=(
            "Banker's Algorithm: deadlock avoidance. Checks if granting request leads to safe state."
        ),
        analogy=(
            "Banker's algorithm is like a banker checking if loan is safe before lending.",
        ),
        sections=[
            {
                "heading": "Banker's Algorithm",
                "body": "Check if granting request leads to safe state.",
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
            "starter_code": "# TODO: answer: safe state",
            "hints": "Banker's algorithm checks if granting request leads to safe state",
            "expected_output": "safe state",
        },
        quiz={
            "question": "Banker's algorithm checks?",
            "options": ["safe state", "unsafe state", "deadlock", "nothing"],
            "correct": 0,
            "explanation": "Banker's algorithm checks if granting request leads to safe state.",
        },
        key_takeaways=[
            "Banker's algorithm avoids deadlock",
            "Checks safe state",
            "Requires knowing max needs in advance",
        ],
        next_steps="Learn memory management.",
    ),
    _lesson(
        lesson_id="os-l02-03",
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
            "description": "List 4 memory management techniques.",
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
            "Virtual memory extends RAM",
        ],
        next_steps="Learn file system.",
    ),
    _lesson(
        lesson_id="os-l02-04",
        theory=(
            "File System: OS organizes files into directories/folders. "
            "Operations: create, read, write, delete, open, close."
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
        lesson_id="os-l02-05",
        theory=(
            "Device Management: OS manages I/O devices via device drivers. "
            "Each device has a device controller."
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
            "description": "List 5 devices.",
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
        lesson_id="os-l02-06",
        theory=(
            "Security: OS properly restricts resources from unauthorized access. "
            "Authentication, authorization, encryption, access control."
        ),
        analogy=(
            "OS security is like a bouncer — checks ID before letting anyone in."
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
        next_steps="Learn virtual memory.",
    ),
    _lesson(
        lesson_id="os-l02-07",
        theory=(
            "Virtual Memory: OS uses disk space as extension of RAM. "
            "Allows programs larger than physical memory. Uses page table."
        ),
        analogy=(
            "Virtual memory is like using a notebook when your brain (RAM) is full."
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
        lesson_id="os-l02-09",
        theory=(
            "Deadlock: two or more processes blocked forever, each waiting for resource held by other. "
            "Conditions: mutual exclusion, hold and wait, no preemption, circular wait."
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
            {"mistake": "Thinking deadlock always happens", "fix": "Deadlock needs all 4 conditions."},
        ],
        exercise={
            "description": "List 4 deadlock conditions.",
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
            "Can be prevented, avoided, detected, or ignored",
        ],
        next_steps="Learn Banker's algorithm.",
    ),
    _lesson(
        lesson_id="os-l02-09",
        theory=(
            "Banker's Algorithm: deadlock avoidance. Checks if granting request leads to safe state."
        ),
        analogy=(
            "Banker's algorithm is like a banker checking if loan is safe before lending.",
        ),
        sections=[
            {
                "heading": "Banker's Algorithm",
                "body": "Check if granting request leads to safe state.",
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
            "starter_code": "# TODO: answer: safe state",
            "hints": "Banker's algorithm checks if granting request leads to safe state",
            "expected_output": "safe state",
        },
        quiz={
            "question": "Banker's algorithm checks?",
            "options": ["safe state", "unsafe state", "deadlock", "nothing"],
            "correct": 0,
            "explanation": "Banker's algorithm checks if granting request leads to safe state.",
        },
        key_takeaways=[
            "Banker's algorithm avoids deadlock",
            "Checks safe state",
            "Requires knowing max needs in advance",
        ],
        next_steps="Learn memory management.",
    ),
    _lesson(
        lesson_id="os-l02-08",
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
            "description": "List 4 memory management techniques.",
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
            "Virtual memory extends RAM",
        ],
        next_steps="Learn file system.",
    ),
    _lesson(
        lesson_id="os-l02-09",
        theory=(
            "File System: OS organizes files into directories/folders. "
            "Operations: create, read, write, delete, open, close."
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
        lesson_id="os-l02-10",
        theory=(
            "Device Management: OS manages I/O devices via device drivers. "
            "Each device has a device controller."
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
            "description": "List 5 devices.",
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
        next_steps="OS fundamentals complete.",
    ),
]))