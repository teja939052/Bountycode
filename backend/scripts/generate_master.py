"""Master generator for ALL remaining subjects: CT, aptitude, reasoning, SQL, OS, verbal.
Uses json.dumps for all strings (100% safe Python literals).
"""
import os, json

BACKEND_DATA = "D:\\Project-Fremen\\backend\\app\\data"

HEADER = '''"""Hand-crafted lesson content for {lang}.

Lesson ID format: {prefix}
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


HAND_CRAFTED_{var}LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_{var}LESSONS.update(dict([
'''

FOOTER = '''    ]))
'''


def render_lesson(l):
    p = []
    p.append('        _lesson(')
    p.append(f'            lesson_id={json.dumps(l["lesson_id"])},')
    p.append("            theory=(")
    p.append(f'                {json.dumps(l["theory"])},')
    p.append("            ),")
    p.append("            analogy=(")
    p.append(f'                {json.dumps(l["analogy"])},')
    p.append("            ),")
    p.append("            sections=[")
    for s in l["sections"]:
        p.append("            {")
        p.append(f'                "heading": {json.dumps(s["heading"])},')
        p.append('                "body": (')
        p.append(f'                    {json.dumps(s["body"])},')
        p.append("                ),")
        p.append("            },")
    p.append("        ],")
    if l.get("code_example"):
        p.append("        code_example=_code(")
        p.append(json.dumps(l["code_example"].rstrip("\n")))
        p.append("),")
    if l.get("common_mistakes"):
        p.append("        common_mistakes=[")
        for m in l["common_mistakes"]:
            p.append('            {"mistake": ')
            p.append(json.dumps(m["mistake"]) + ', "fix": ')
            p.append(json.dumps(m["fix"]) + '},')
        p.append("        ],")
    if l.get("exercise"):
        p.append("        exercise={")
        ex = l["exercise"]
        p.append(f'            "description": {json.dumps(ex["description"])},')
        p.append('            "starter_code": ')
        p.append(json.dumps(ex["starter_code"].rstrip("\n")))
        p.append(",")
        p.append(f'            "hints": {json.dumps(ex["hints"])},')
        p.append(f'            "expected_output": {json.dumps(ex["expected_output"])},')
        p.append("        },")
    if l.get("quiz"):
        p.append("        quiz={")
        q = l["quiz"]
        p.append(f'            "question": {json.dumps(q["question"])},')
        p.append("            \"options\": [")
        for o in q["options"]:
            p.append(f'                {json.dumps(o)},')
        p.append("            ],")
        p.append(f'            "correct": {q["correct"]},')
        p.append(f'            "explanation": {json.dumps(q["explanation"])},')
        p.append("        },")
    p.append("        key_takeaways=[")
    for t in l["key_takeaways"]:
        p.append(f'            {json.dumps(t)},')
    p.append("        ],")
    p.append(f'            next_steps={json.dumps(l["next_steps"])},')
    p.append("        ),")
    return "\n".join(p)


def mk(lid, theory, analogy, heading, body, code, m_mistake, m_fix,
       ex_desc, ex_starter, ex_hints, ex_expected, quiz, takeaways, next_step):
    return {
        "lesson_id": lid,
        "theory": theory, "analogy": analogy,
        "sections": [{"heading": heading, "body": body}],
        "code_example": code,
        "common_mistakes": [{"mistake": m_mistake, "fix": m_fix}],
        "exercise": {"description": ex_desc, "starter_code": ex_starter,
                     "hints": ex_hints, "expected_output": ex_expected},
        "quiz": quiz,
        "key_takeaways": takeaways, "next_steps": next_step,
    }


def write_lessons(filename, var, lang, prefix, lessons):
    rendered = "\n".join(render_lesson(l) for l in lessons)
    content = (HEADER.replace("{lang}", lang).replace("{prefix}", prefix).replace("{var}", var)
               + rendered + FOOTER)
    path = os.path.join(BACKEND_DATA, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    import ast
    ast.parse(content)
    return len(lessons)


# Write all subject files
n_ct = write_lessons("lesson_content_computational_thinking.py", "CT_", "Computational Thinking", "ct-lXX-XX", CT)
n_apt = write_lessons("lesson_content_aptitude.py", "APT_", "Aptitude", "apt-lXX-XX", APT)
n_rea = write_lessons("lesson_content_reasoning.py", "REA_", "Reasoning", "rea-lXX-XX", REA)
n_sql = write_lessons("lesson_content_sql.py", "SQL_", "SQL and DBMS", "sql-lXX-XX", SQL)
print(f"CT: {n_ct}, Aptitude: {n_apt}, Reasoning: {n_rea}, SQL: {n_sql}")
