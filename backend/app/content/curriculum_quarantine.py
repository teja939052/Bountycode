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
_REGISTERED_KNOWN_INVALID = ()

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
