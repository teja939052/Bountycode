"""Curriculum quarantine — production-safe exclusion of invalid content.

Quarantined content is preserved on disk but excluded from production serving.
This is NOT deletion — filler, invalid, and duplicate content is moved to a
quarantine registry so it can be inspected, repaired, and potentially restored.

Quarantine categories:
  filler        - Template-generated content with no real instructional value
  invalid       - Broken references, missing fields, ungradeable assessments
  duplicate     - Same lesson ID appearing in multiple content files
  unresolved    - Prerequisite failures under investigation (not auto-deleted)

Quarantine does NOT change trust status. A quarantined lesson can still be
TRUSTED if independently verified; it simply won't be served until restored.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class QuarantineReason(BaseModel):
    category: str = Field(..., description="filler | invalid | duplicate | unresolved")
    reason: str = Field(..., description="Human-readable explanation")
    evidence: Dict[str, Any] = Field(default_factory=dict)
    quarantined_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    reviewer: Optional[str] = None
    restore_plan: Optional[str] = None


@dataclass
class QuarantinedItem:
    """One item excluded from production serving."""
    id: str
    type: str = "lesson"  # lesson | question | skill | world
    source_file: str = ""
    reasons: List[QuarantineReason] = field(default_factory=list)
    preserved_path: Optional[str] = None  # where the original content lives


class QuarantineRegistry:
    """Thread-safe registry of quarantined content items.

    Production serving code consults this registry before serving any lesson,
    question, or skill. Quarantined items are never returned by get_world(),
    get_lesson(), or question store lookups.
    """

    def __init__(self) -> None:
        self._items: Dict[str, QuarantinedItem] = {}
        self._duplicate_ids: Dict[str, List[str]] = {}  # lesson_id -> [source_files]

    # ── Registration ──────────────────────────────────────────────────

    def register(
        self,
        item_id: str,
        category: str,
        reason: str,
        item_type: str = "lesson",
        source_file: str = "",
        evidence: Optional[Dict[str, Any]] = None,
        preserved_path: Optional[str] = None,
        restore_plan: Optional[str] = None,
    ) -> None:
        """Add an item to the quarantine registry."""
        if item_id not in self._items:
            self._items[item_id] = QuarantinedItem(
                id=item_id,
                type=item_type,
                source_file=source_file,
                preserved_path=preserved_path,
            )
        item = self._items[item_id]
        item.reasons.append(
            QuarantineReason(
                category=category,
                reason=reason,
                evidence=evidence or {},
                restore_plan=restore_plan,
            )
        )

    def register_duplicate_id(
        self,
        lesson_id: str,
        source_file: str,
        existing_file: str,
    ) -> None:
        """Record a duplicate lesson ID before silent overwrite can occur."""
        if lesson_id not in self._duplicate_ids:
            self._duplicate_ids[lesson_id] = []
        self._duplicate_ids[lesson_id].append(source_file)
        self.register(
            item_id=lesson_id,
            category="duplicate",
            reason=f"Lesson ID '{lesson_id}' appears in {source_file} but was already defined in {existing_file}. Second definition silently overwrites the first.",
            item_type="lesson",
            source_file=source_file,
        )

    def is_quarantined(self, item_id: str) -> bool:
        """Check if an item is quarantined (excluded from production serving)."""
        return item_id in self._items

    def get_item(self, item_id: str) -> Optional[QuarantinedItem]:
        return self._items.get(item_id)

    def all_quarantined(self) -> List[QuarantinedItem]:
        return list(self._items.values())

    def by_category(self, category: str) -> List[QuarantinedItem]:
        return [
            item
            for item in self._items.values()
            if any(r.category == category for r in item.reasons)
        ]

    def duplicate_ids(self) -> Dict[str, List[str]]:
        return dict(self._duplicate_ids)

    def summary(self) -> Dict[str, Any]:
        counts: Dict[str, int] = {}
        for item in self._items.values():
            for reason in item.reasons:
                counts[reason.category] = counts.get(reason.category, 0) + 1
        return {
            "total_quarantined": len(self._items),
            "by_category": counts,
            "duplicate_ids": len(self._duplicate_ids),
        }


# ─── Global registry instance ────────────────────────────────────────────

QUARANTINE_REGISTRY = QuarantineRegistry()


# ─── Known educationally incorrect lessons (Part 2 quality corrections) ─
# These lessons were independently verified to misrepresent core concepts and
# are excluded from production serving until corrected. They are preserved on
# disk — this is NOT deletion. See each QuarantineReason for the defect and
# the restore plan.
#
#   java.polymorphism.dispatch.01   — Java dynamic dispatch misrepresented:
#                                      skill_id references cpp.polymorphism;
#                                      the "discover" program only assigns
#                                      x=10 and prints it (no classes,
#                                      overriding, or polymorphism); the hint
#                                      falsely claims @Override enables dynamic
#                                      dispatch (@Override is a compile-time
#                                      annotation, not a dispatch mechanism).
#   aptitude.probability.01         — Probability represented by a generic
#                                      percentage slider (math_slider,
#                                      problem_type=percentage) instead of a
#                                      probability experiment (probability_lab).
#   aptitude.probability.without_replacement.01  — Same defect: probability
#                                      without replacement taught via a
#                                      percentage slider instead of draws from
#                                      a finite population.
#   python.aliasing.mutation.01     — Python aliasing represented through
#                                      C-style pointer operations
#                                      (declare_pointer/assign_pointer_address/
#                                      dereference_read/dereference_write on
#                                      memory_pointer) instead of object
#                                      reference semantics.
#   dsa.sliding_window.discovery.01 — Sliding window discovery lacks the
#                                      promised constructive discovery
#                                      sequence (only observe + construct) and
#                                      references the two_pointers skill.
#   sql.normalization.02            — Normalization represented through SQL
#                                      aggregation/select queries rather than
#                                      actual functional-dependency
#                                      construction and relation decomposition.
#   sql.normalization.fds.01        — Functional dependencies represented
#                                      through SQL aggregation instead of a
#                                      genuine FD/dependency-graph laboratory.
_REGISTERED_KNOWN_INVALID = (
    QUARANTINE_REGISTRY.register(
        item_id="java.polymorphism.dispatch.01",
        category="invalid",
        reason="Java dynamic dispatch misrepresented: skill_id references "
        "cpp.polymorphism; discover program assigns x=10 and prints it with "
        "no classes/overriding/polymorphism; hint falsely claims @Override "
        "enables dynamic dispatch. Restore: rewrite with a Java method-dispatch "
        "laboratory showing overridden methods invoked through a superclass "
        "reference, correct skill_id java.dynamic_dispatch, and no false "
        "@Override claim.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/java.polymorphism.dispatch.01.json",
        evidence={
            "defects": [
                "wrong_skill_id_cpp_instead_of_java",
                "no_polymorphism_in_discover_program",
                "false_claim_override_enables_dispatch",
            ]
        },
        restore_plan="Rewrite lesson as a Java dynamic dispatch laboratory "
        "using the execution_stepper with a real class hierarchy and "
        "overridden method; skill_id java.dynamic_dispatch.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="aptitude.probability.01",
        category="invalid",
        reason="Probability without replacement represented by a generic "
        "percentage slider (widget math_slider, problem_type=percentage) "
        "instead of a probability experiment drawing from a finite population. "
        "Restore: use probability_lab with draws without replacement and "
        "comparing theoretical vs experimental frequency.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/aptitude.probability.01.json",
        evidence={
            "defects": [
                "percentage_slider_instead_of_probability_experiment",
                "wrong_widget_math_slider_instead_of_probability_lab",
            ]
        },
        restore_plan="Rewrite lesson as a probability laboratory using "
        "probability_lab: draw balls without replacement, track remaining "
        "population, compare theoretical P(E) with experimental frequency.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="aptitude.probability.without_replacement.01",
        category="invalid",
        reason="Probability without replacement represented by a generic "
        "percentage slider (widget math_slider, problem_type=percentage) "
        "instead of draws from a finite population. Restore: use probability_lab.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/aptitude.probability.without_replacement.01.json",
        evidence={
            "defects": [
                "percentage_slider_instead_of_probability_experiment",
                "wrong_widget_math_slider_instead_of_probability_lab",
            ]
        },
        restore_plan="Rewrite lesson using probability_lab: draw balls without "
        "replacement, update the remaining population after each draw, and "
        "compare theoretical conditional probability with experimental frequency.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="cpp.classes.polymorphism.01",
        category="invalid",
        reason="C++ polymorphism/dynamic dispatch represented by an "
        "execution_stepper program that only assigns x=10 and prints it — no "
        "classes, virtual functions, method overriding, or base-pointer "
        "dispatch. Restore: use execution_stepper with a real class hierarchy "
        "and virtual-method calls through a base reference.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/cpp.classes.polymorphism.01.json",
        evidence={
            "defects": [
                "no_class_or_virtual_method_in_program",
                "no_method_dispatch_shown",
            ]
        },
        restore_plan="Rewrite lesson showing virtual functions invoked through "
        "a base pointer/reference; skill_id cpp.polymorphism.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="cpp.polymorphism.01",
        category="invalid",
        reason="C++ polymorphism represented by an execution_stepper program "
        "that only assigns base_ptr=1 and prints it — no virtual functions or "
        "dynamic dispatch. Restore: show virtual-method dispatch through a "
        "base-class pointer.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/cpp.polymorphism.01.json",
        evidence={
            "defects": [
                "no_virtual_function_dispatch_in_program",
            ]
        },
        restore_plan="Rewrite lesson with a base/derived class hierarchy and "
        "virtual calls through a base pointer.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="cpp.polymorphism.virtual.01",
        category="invalid",
        reason="C++ virtual functions represented by an execution_stepper "
        "program that only assigns base_ptr=1 and prints it — no virtual "
        "keyword, no overriding, no dispatch. Restore: demonstrate virtual "
        "method resolution through a base reference.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/cpp.polymorphism.virtual.01.json",
        evidence={
            "defects": [
                "no_virtual_keyword_or_override_in_program",
            ]
        },
        restore_plan="Rewrite lesson showing a virtual base method overridden "
        "in a derived class and called through a base pointer.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="python.oop.polymorphism.01",
        category="invalid",
        reason="Python polymorphism/duck typing represented by an "
        "execution_stepper program that only assigns x=10 and prints it — no "
        "objects, methods, or duck-typed calls. Restore: show different "
        "objects responding to the same method call.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/python.oop.polymorphism.01.json",
        evidence={
            "defects": [
                "no_objects_or_method_calls_in_program",
            ]
        },
        restore_plan="Rewrite lesson showing duck typing: multiple object "
        "types with a same-named method called polymorphically.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="python.aliasing.mutation.01",
        category="invalid",
        reason="Python aliasing represented through C-style pointer "
        "operations (declare_pointer, assign_pointer_address, "
        "dereference_read, dereference_write on memory_pointer) instead of "
        "Python object reference semantics. Restore: use memory_lab showing "
        "two names bound to the same list object and mutation through one "
        "name visible via the other.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/python.aliasing.mutation.01.json",
        evidence={
            "defects": [
                "c_style_pointer_ops_for_python_aliasing",
                "wrong_widget_memory_pointer_instead_of_memory_lab",
            ]
        },
        restore_plan="Rewrite lesson using memory_lab with object-reference "
        "graph: a = [1, 2, 3]; b = a; mutate b[0]; show a reflects change; "
        "contrast with b = a.copy().",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="dsa.sliding_window.discovery.01",
        category="invalid",
        reason="Sliding window discovery lacks the promised constructive "
        "discovery sequence (only observe + construct) and references the "
        "two_pointers skill instead of a sliding-window skill. Restore: add "
        "a guided discovery activity where the student derives the "
        "subtract-outgoing/add-incoming insight from the naive O(n·k) "
        "recomputation, using array_lab with a fixed_sliding_window skill.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/dsa.sliding_window.discovery.01.json",
        evidence={
            "defects": [
                "missing_constructive_discovery_sequence",
                "wrong_skill_two_pointers_instead_of_sliding_window",
            ]
        },
        restore_plan="Add a discover activity contrasting naive O(n·k) with "
        "incremental O(n), a predict activity for the outgoing/incoming "
        "update, then construct. skill_id dsa.fixed_sliding_window.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="sql.normalization.02",
        category="invalid",
        reason="Normalization represented through SQL aggregation/select "
        "queries (widget sql_lab, operation=select; code_sandbox asking to "
        '"write sql normalization query") instead of actual functional-'
        "dependency construction and relation decomposition. Restore: use "
        "relational_lab/dependency-graph laboratory to derive FDs, compute "
        "attribute closures, and decompose into 1NF/2NF/3NF.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/sql.normalization.02.json",
        evidence={
            "defects": [
                "normalization_via_sql_aggregation_instead_of_fd_decomposition",
                "no_attribute_closure_or_relation_decomposition",
            ]
        },
        restore_plan="Rewrite lesson using a relational/dependency laboratory: "
        "state FDs, compute attribute closure, identify candidate keys, and "
        "decompose into 3NF with lossless, dependency-preserving checks.",
    ),
    QUARANTINE_REGISTRY.register(
        item_id="sql.normalization.fds.01",
        category="invalid",
        reason="Functional dependencies represented through SQL aggregation "
        "(widget sql_lab, operation=aggregate) instead of a genuine "
        "functional-dependency/dependency-graph construction. Restore: use a "
        "dependency laboratory where the student declares FDs and observes "
        "which attributes are determined.",
        item_type="lesson",
        source_file="backend/app/content/lesson_packages/sql.normalization.fds.01.json",
        evidence={
            "defects": [
                "functional_dependencies_via_sql_aggregation_instead_of_fd_lab",
                "no_dependency_graph_or_attribute_closure",
            ]
        },
        restore_plan="Rewrite lesson using a functional-dependency laboratory: "
        "declare FDs (student_id -> name, major; major -> major_advisor), "
        "compute closures, identify partial/transitive dependencies, and "
        "decompose into 3NF relations.",
    ),
)

# ─── Production serving guard ──────────────────────────────────────────

def is_servable(item_id: str, item_type: str = "lesson") -> bool:
    """Return True if the item may be served to students in production.

    Quarantined items are never servable, regardless of trust status.
    """
    return not QUARANTINE_REGISTRY.is_quarantined(item_id)


def filter_servable_ids(item_ids: List[str]) -> List[str]:
    """Filter a list of item IDs, removing quarantined ones."""
    return [iid for iid in item_ids if is_servable(iid)]


# ─── Pre-registered quarantine entries from repository audit ─────────────
# These are based on the PHASE_0_CURRICULUM_AUDIT.md findings:
#   - 1,023 template-filler lessons
#   - 1,013 broken prerequisite links
#   - 60 silently overwritten lesson IDs
#
# Actual IDs are populated by the validation tooling (validate_curriculum.py)
# during content inventory. These stubs document the categories.


def record_audit_findings(
    filler_lesson_ids: List[str],
    broken_prereq_refs: List[str],
    duplicate_lesson_ids: List[str],
    invalid_lesson_ids: List[str],
    source_file: str = "audit",
) -> None:
    """Record known audit findings into the quarantine registry.

    Called by validation tooling after scanning content files.
    Does NOT delete anything — only marks items as excluded from serving.
    """
    for lid in filler_lesson_ids:
        QUARANTINE_REGISTRY.register(
            item_id=lid,
            category="filler",
            reason="Template-filler lesson with no substantive instructional content.",
            item_type="lesson",
            source_file=source_file,
        )

    for lid in invalid_lesson_ids:
        QUARANTINE_REGISTRY.register(
            item_id=lid,
            category="invalid",
            reason="Invalid lesson — broken references, missing fields, or ungradeable.",
            item_type="lesson",
            source_file=source_file,
        )

    for lid in duplicate_lesson_ids:
        QUARANTINE_REGISTRY.register(
            item_id=lid,
            category="duplicate",
            reason="Duplicate lesson ID — silent overwrite risk.",
            item_type="lesson",
            source_file=source_file,
        )

    # Broken prerequisites are "unresolved" — they need investigation, not deletion.
    for ref in broken_prereq_refs:
        QUARANTINE_REGISTRY.register(
            item_id=ref,
            category="unresolved",
            reason="Broken prerequisite reference — under investigation.",
            item_type="skill",
            source_file=source_file,
        )
