"""Strict read boundary for versioned question files. Never reads intake or promotes trust."""
from collections import Counter
from typing import Iterable

def released_questions(rows: Iterable[dict]) -> list[dict]:
    rows = [r for r in rows if isinstance(r, dict)]
    counts = Counter(r.get("id") for r in rows if isinstance(r.get("id"), str))
    return sorted(
        (r for r in rows if isinstance(r.get("id"), str) and r["id"]
         and counts[r["id"]] == 1
         and str(r.get("trust_status", "")).upper() == "TRUSTED"
         and str(r.get("serving_status", r.get("publication_status", ""))).upper() == "PUBLISHED"
         and bool(r.get("content_version") or r.get("version"))
         and isinstance(r.get("question", r.get("prompt")), str)
         and bool(r.get("question", r.get("prompt", "")).strip())),
        key=lambda r: r["id"],
    )

def public_question(row: dict) -> dict:
    # Allowlist rather than a shallow denylist. No correct flags, keys, tests or solutions.
    result = {k: row[k] for k in ("id", "type", "company", "companies", "role",
              "difficulty", "topic", "sub_topic", "title", "trust_status",
              "serving_status", "publication_status", "content_version", "version")
              if k in row}
    result["question"] = row.get("question", row.get("prompt"))
    result["options"] = [
        option if isinstance(option, str) else
        {k: option[k] for k in ("id", "text") if k in option}
        for option in row.get("options", []) if isinstance(option, (str, dict))
    ]
    return result

async def load_released_questions() -> list[dict]:
    from app.services.content_loader import load_all_questions
    return released_questions(await load_all_questions())
