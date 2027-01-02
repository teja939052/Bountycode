"""Company blueprints — file-backed, loaded once at import time.

The JSON file is the single source of truth. This module exposes
``company_blueprints`` as a dict with the same shape as the JSON root.

No LLM. No MongoDB writes for question content.
"""

from __future__ import annotations

import json
import os
from datetime import date
from typing import Dict, Any

_PATH = os.path.join(os.path.dirname(__file__), "company_blueprints.json")

try:
    with open(_PATH, "r", encoding="utf-8") as _f:
        company_blueprints: Dict[str, Any] = json.load(_f)
except Exception:
    company_blueprints = {"company_blueprints": {}}


def _has_source_evidence(blueprint: Dict[str, Any]) -> bool:
    """Require dated provenance; a label alone never establishes authorization."""
    sources = blueprint.get("sources")
    verified = blueprint.get("last_verified")
    status = blueprint.get("provenance_status")
    if not isinstance(sources, list) or not sources or any(
        not isinstance(source, str) or not source.startswith("https://")
        for source in sources
    ):
        return False
    if status not in {"pattern_relevant", "authorized_sample"}:
        return False
    try:
        date.fromisoformat(verified)
    except (TypeError, ValueError):
        return False
    return True

def verified_blueprints() -> Dict[str, Dict[str, Any]]:
    """Return source-declared blueprints that satisfy the metadata gate."""
    entries = company_blueprints.get("company_blueprints", {})
    if not isinstance(entries, dict):
        return {}
    return {
        key: value for key, value in entries.items()
        if isinstance(key, str) and isinstance(value, dict) and _has_source_evidence(value)
    }


def get_blueprint(company: str) -> Dict[str, Any] | None:
    """Resolve a validated exact key or an unambiguous company alias."""
    key = company.lower()
    entries = verified_blueprints()
    raw = company_blueprints.get("company_blueprints", {})
    if isinstance(raw, dict) and key in raw:
        return entries.get(key)
    matches = []
    for candidate in entries.values():
        aliases = candidate.get("companies", [])
        if isinstance(aliases, list) and any(
            isinstance(alias, str) and alias.lower() == key for alias in aliases
        ):
            matches.append(candidate)
    return matches[0] if len(matches) == 1 else None
