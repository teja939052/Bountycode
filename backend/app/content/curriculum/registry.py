"""
Lesson registry — maps a lesson slug to its authored content dict.

The LessonService and lesson route are generic: they operate on whatever
lesson dict is looked up here by slug. Add a new foundation lesson by
authoring a content module and registering it below.
"""
from typing import Dict, Any, Optional, List

from app.content.curriculum.vertical_slice_variables import VERTICAL_SLICE
from app.content.curriculum.control_flow import CONTROL_FLOW_SLICE
from app.content.curriculum.c_control_flow import C_CONTROL_FLOW_LESSONS
from app.content.curriculum.c_loops import C_LOOPS_LESSONS
from app.content.curriculum.c_functions import C_FUNCTIONS_LESSONS
from app.content.curriculum.c_arrays_strings import C_ARRAYS_LESSONS
from app.content.curriculum.c_pointers_memory import C_POINTERS_LESSONS
from app.content.curriculum.c_structs_files import C_STRUCTS_LESSONS
from app.content.curriculum.cpp_classes import CPP_CLASSES_LESSONS
from app.content.curriculum.cpp_inheritance import CPP_INHERITANCE_LESSONS
from app.content.curriculum.cpp_templates import CPP_TEMPLATES_LESSONS
from app.content.curriculum.python_fundamentals import PYTHON_FUNDAMENTALS_LESSONS
from app.content.curriculum.python_oop import PYTHON_OOP_LESSONS
from app.content.curriculum.python_collections import PYTHON_COLLECTIONS_LESSONS
from app.content.curriculum.python_fundamentals import PYTHON_FUNDAMENTALS_LESSONS
from app.content.curriculum.quant_percentages import PERCENTAGES_LESSON
from app.content.curriculum.quant_ratio_proportion import RATIO_PROPORTION_LESSON
from app.content.curriculum.quant_averages import AVERAGES_LESSON
from app.content.curriculum.quant_time_work import TIME_WORK_LESSON
from app.content.curriculum.quant_number_systems import NUMBER_SYSTEMS_LESSON
from app.content.curriculum.logical_series import LOGICAL_SERIES_LESSON
from app.content.curriculum.logical_blood_relations import BLOOD_RELATIONS_LESSON
from app.content.curriculum.logical_coding_decoding import CODING_DECODING_LESSON
from app.content.curriculum.verbal_reading_comprehension import READING_COMPREHENSION_LESSON
from app.content.curriculum.cs_sql_basics import SQL_BASICS_LESSON
from app.content.curriculum.cs_oop_basics import OOP_BASICS_LESSON
from app.content.curriculum.cs_debugging import DEBUGGING_LESSON
from app.content.curriculum.dsa_arrays_strings import ARRAYS_STRINGS_LESSON
from app.content.curriculum.cs_git_testing import GIT_TESTING_LESSON
from app.content.curriculum.cs_http_api import HTTP_API_LESSON
from app.content.curriculum.css_basics import CSS_BASICS_LESSON
from app.content.curriculum.javascript_basics import JAVASCRIPT_BASICS_LESSON
from app.content.curriculum.c_fundamentals import C_FUNDAMENTALS_LESSON
from app.content.curriculum.cpp_fundamentals import CPP_FUNDAMENTALS_LESSONS
from app.content.curriculum.java_fundamentals import JAVA_FUNDAMENTALS_LESSONS
from app.content.curriculum.java_classes import JAVA_CLASSES_LESSONS
from app.content.curriculum.pseudocode_fundamentals import PSEUDOCODE_FUNDAMENTALS_LESSON
from app.content.curriculum.binary_search import BINARY_SEARCH_LESSON
from app.content.curriculum.sorting_basics import SORTING_BASICS_LESSON
from app.content.curriculum.linked_list import LINKED_LIST_LESSON
from app.content.curriculum.computational_thinking import CT_LESSONS, get_lesson as get_ct_lesson
from app.data.worlds_data import WORLD_REGISTRY
from app.content.curriculum.kinetic_intake import load_kinetic_intake

LESSON_REGISTRY: Dict[str, Dict[str, Any]] = {
    "variables_state": VERTICAL_SLICE,
    "control_flow": CONTROL_FLOW_SLICE,
    # Quant aptitude (service-company foundation)
    "quant_percentages": PERCENTAGES_LESSON,
    "quant_ratio_proportion": RATIO_PROPORTION_LESSON,
    "quant_averages": AVERAGES_LESSON,
    "quant_time_work": TIME_WORK_LESSON,
    "quant_number_systems": NUMBER_SYSTEMS_LESSON,
    # Logical reasoning
    "logical_series": LOGICAL_SERIES_LESSON,
    "logical_blood_relations": BLOOD_RELATIONS_LESSON,
    "logical_coding_decoding": CODING_DECODING_LESSON,
    # Verbal ability
    "verbal_reading_comprehension": READING_COMPREHENSION_LESSON,
    # Computer science / technical
    "cs_sql_basics": SQL_BASICS_LESSON,
    "cs_oop_basics": OOP_BASICS_LESSON,
    "cs_debugging": DEBUGGING_LESSON,
    "dsa_arrays_strings": ARRAYS_STRINGS_LESSON,
    "cs_git_testing": GIT_TESTING_LESSON,
    "cs_http_api": HTTP_API_LESSON,
    "css_basics_01": CSS_BASICS_LESSON,
    "javascript_basics_01": JAVASCRIPT_BASICS_LESSON,
    "python_loops_01": PYTHON_FUNDAMENTALS_LESSONS["python.basics.intro.01"],
    "c_fundamentals_01": C_FUNDAMENTALS_LESSON,
    "cpp_fundamentals_01": CPP_FUNDAMENTALS_LESSONS,
    "java_fundamentals_01": JAVA_FUNDAMENTALS_LESSONS,
    "pseudocode_fundamentals_01": PSEUDOCODE_FUNDAMENTALS_LESSON,
    "dsa_binary_search_01": BINARY_SEARCH_LESSON,
    "dsa_sorting_basics_01": SORTING_BASICS_LESSON,
    "dsa_linked_list_01": LINKED_LIST_LESSON,
    # Sprint-compatible aliases (service_company_sprint.json references these slugs)
    "number_systems": NUMBER_SYSTEMS_LESSON,
    "ratio_proportion": RATIO_PROPORTION_LESSON,
    "averages": AVERAGES_LESSON,
    "time_work": TIME_WORK_LESSON,
    "number_series": LOGICAL_SERIES_LESSON,
    "coding_decoding": CODING_DECODING_LESSON,
    "blood_relations": BLOOD_RELATIONS_LESSON,
    "reading_comprehension": READING_COMPREHENSION_LESSON,
    "data_structures_intro": ARRAYS_STRINGS_LESSON,
    # C Programming lessons
    "c.fundamentals.intro.01": C_FUNDAMENTALS_LESSON,
    "c.control_flow.if_else.01": C_CONTROL_FLOW_LESSONS["c.control_flow.if_else.01"],
    "c.loops.for.02": C_LOOPS_LESSONS["c.loops.for.02"],
    "c.loops.while.02": C_LOOPS_LESSONS["c.loops.while.02"],
    "c.functions.intro.02": C_FUNCTIONS_LESSONS["c.functions.intro.02"],
    "c.functions.pass_by_value.02": C_FUNCTIONS_LESSONS["c.functions.pass_by_value.02"],
    "c.arrays.declaration.02": C_ARRAYS_LESSONS["c.arrays.declaration.02"],
    "c.arrays.multidimensional.02": C_ARRAYS_LESSONS["c.arrays.multidimensional.02"],
    "c.pointers.intro.02": C_POINTERS_LESSONS["c.pointers.intro.02"],
    "c.pointers.arithmetic.02": C_POINTERS_LESSONS["c.pointers.arithmetic.02"],
    "c.structs.definition.02": C_STRUCTS_LESSONS["c.structs.definition.02"],
    "c.structs.fileio.01": C_STRUCTS_LESSONS["c.structs.fileio.01"],
    # C++ Programming lessons
    "cpp.fundamentals.intro.01": CPP_FUNDAMENTALS_LESSONS["cpp.fundamentals.intro.01"],
    "cpp.functions.intro.01": CPP_FUNDAMENTALS_LESSONS["cpp.functions.intro.01"],
    "cpp.classes.objects.01": CPP_CLASSES_LESSONS["cpp.classes.objects.01"],
    "cpp.constructors.destructors.01": CPP_CLASSES_LESSONS["cpp.constructors.destructors.01"],
    "cpp.inheritance.intro.01": CPP_INHERITANCE_LESSONS["cpp.inheritance.intro.01"],
    "cpp.inheritance.virtual.01": CPP_INHERITANCE_LESSONS["cpp.inheritance.virtual.01"],
    "cpp.templates.intro.01": CPP_TEMPLATES_LESSONS["cpp.templates.intro.01"],
    "cpp.stl.vector.01": CPP_TEMPLATES_LESSONS["cpp.stl.vector.01"],
    # Python Programming lessons
    "python.basics.intro.01": PYTHON_FUNDAMENTALS_LESSONS["python.basics.intro.01"],
    "python.control_flow.if_else.01": PYTHON_FUNDAMENTALS_LESSONS["python.control_flow.if_else.01"],
    "python.collections.lists.01": PYTHON_COLLECTIONS_LESSONS["python.collections.lists.01"],
    "python.collections.dicts.01": PYTHON_COLLECTIONS_LESSONS["python.collections.dicts.01"],
    "python.oop.classes.01": PYTHON_OOP_LESSONS["python.oop.classes.01"],
    "python.oop.inheritance.01": PYTHON_OOP_LESSONS["python.oop.inheritance.01"],
    # Java Programming lessons
    "java.fundamentals.intro.01": JAVA_FUNDAMENTALS_LESSONS["java.fundamentals.intro.01"],
    "java.classes.objects.01": JAVA_CLASSES_LESSONS["java.classes.objects.01"],
    "java.constructors.01": JAVA_CLASSES_LESSONS["java.constructors.01"],
}

# Register Computational Thinking lessons (50 lessons, Session 1 + Session 2 integrated)
for _ct_lid, _ct_lesson in CT_LESSONS.items():
    LESSON_REGISTRY[_ct_lesson["slug"]] = _ct_lesson


# Coordinator proposal: NEXUS candidates remain preview-only.
from app.content.curriculum.nexus_role_candidates import NEXUS_ROLE_CANDIDATES

for _nexus_slug, _nexus_lesson in NEXUS_ROLE_CANDIDATES.items():
    if _nexus_slug in LESSON_REGISTRY:
        raise ValueError(f"Duplicate NEXUS lesson identity: {_nexus_slug}")
    LESSON_REGISTRY[_nexus_slug] = _nexus_lesson

# Keep the draft intake separate from published content; lesson_access enforces release.
for _draft_slug, _draft in load_kinetic_intake().items():
    if _draft_slug in LESSON_REGISTRY:
        raise ValueError(f"Duplicate draft lesson identity: {_draft_slug}")
    LESSON_REGISTRY[_draft_slug] = _draft


# Immutable index of unambiguous legacy world identities. Never pick the first
# of two distinct lessons sharing a slug: an attempt/checkpoint could then be
# attributed to the wrong knowledge. Keep both source rows for review; do not
# invent replacement IDs or mutate historical progress.
_WORLD_LEVEL_INDEX = {}
_ambiguous_slugs = set()
for _world in WORLD_REGISTRY.values():
    for _town in _world.towns:
        for _level in _town.levels:
            if (_level.id in _WORLD_LEVEL_INDEX or _level.id in LESSON_REGISTRY
                    or _level.id in _ambiguous_slugs):
                _ambiguous_slugs.add(_level.id)
                _WORLD_LEVEL_INDEX.pop(_level.id, None)
            else:
                _WORLD_LEVEL_INDEX[_level.id] = _level
AMBIGUOUS_LESSON_SLUGS = frozenset(_ambiguous_slugs)

def _world1_for_slug(slug: str) -> Optional[Dict[str, Any]]:
    level = _WORLD_LEVEL_INDEX.get(slug)
    return level.model_dump() if level is not None else None


def _world2_for_slug(slug: str) -> Optional[Dict[str, Any]]:
    return _world1_for_slug(slug)


def get_lesson_dict(slug: str) -> Optional[Dict[str, Any]]:
    """Return the lesson for a unique slug, or None if unknown/ambiguous."""
    if slug in AMBIGUOUS_LESSON_SLUGS:
        return None
    lesson = LESSON_REGISTRY.get(slug)
    if lesson is not None:
        if slug.startswith("kinetic."):
            from app.content.lesson_release import approved_projection, load_approvals
            return approved_projection(lesson, slug, load_approvals().get(slug))
        return lesson
    lesson = _world1_for_slug(slug)
    if lesson is not None:
        return lesson
    return _world2_for_slug(slug)


LESSON_SLUGS: List[str] = list(LESSON_REGISTRY.keys()) + sorted(
    lvl.id for w in WORLD_REGISTRY.values() for t in w.towns for lvl in t.levels
)
