#!/usr/bin/env python3
"""Fix non-canonical skill IDs in generated lesson packages."""

import json
import os

PKG_DIR = "backend/app/content/lesson_packages"

# Mapping of incorrect -> canonical skill IDs
FIXES = {
    # Aptitude
    "aptitude.clocks_calendars": "reasoning.clocks_calendars",
    # C++ - no canonical cpp.references, use cpp.classes_objects
    "cpp.references": "cpp.classes_objects",
    # Python - no python.* subskills for these, use coding.* equivalents
    "python.dicts": "coding.dicts",
    "python.sets": "coding.sets",
    "python.lists": "coding.lists",
    "python.conditionals": "coding.conditionals",
    "python.parameters": "coding.parameters",
    "python.scope": "coding.scope",
    "python.while": "coding.while",
    "python.for_loops": "coding.for_loops",
    "python.oop.classes": "coding.classes",
    "python.oop.encapsulation": "coding.encapsulation",
    "python.oop.inheritance": "coding.inheritance",
    "python.oop.polymorphism": "coding.polymorphism",
    "python.strings": "coding.strings",
    "python.modules": "coding.modules",
    # English/verbal - use communication domain
    "verbal.cover_letter": "communication.cover_letter",
    "verbal.group_discussion": "communication.group_discussion",
    "verbal.presentation_skills": "communication.presentation_skills",
    "verbal.resume_writing": "communication.resume_writing",
    # SQL/DBMS
    "cs_fundamentals.database_design": "software_engineering.database_design",
    "sql.database_design": "software_engineering.database_design",
}

files = [f for f in os.listdir(PKG_DIR) if f.endswith('.json')]
fixed = 0
for f in files:
    filepath = os.path.join(PKG_DIR, f)
    with open(filepath) as fh:
        data = json.load(fh)
    
    changed = False
    if data.get("skill_id") in FIXES:
        data["skill_id"] = FIXES[data["skill_id"]]
        changed = True
    
    for prereq in data.get("prerequisites", []):
        if prereq in FIXES:
            idx = data["prerequisites"].index(prereq)
            data["prerequisites"][idx] = FIXES[prereq]
            changed = True
    
    if changed:
        with open(filepath, "w") as fh:
            json.dump(data, fh, indent=2)
        fixed += 1

print(f"Fixed {fixed} packages")
