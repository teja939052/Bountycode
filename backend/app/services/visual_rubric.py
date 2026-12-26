"""Small, deterministic clarity rubric for authored visual sequences.

This rubric checks presentation quality only. It never infers correctness or
runtime evidence. A sequence that passes is still an authored model unless its
provenance is independently recorded elsewhere.
"""
from __future__ import annotations


def _state(cells):
    if not isinstance(cells, list):
        return None
    return tuple(sorted(
        (str(cell.get("label")), str(cell.get("value")))
        for cell in cells
        if isinstance(cell, dict) and "label" in cell and "value" in cell
    ))


def assess_frame_sequence(frames, *, min_frames: int = 2, max_frames: int = 80):
    """Return a reviewable clarity result for a list of rendered frames."""
    issues = []
    if not isinstance(frames, list) or not min_frames <= len(frames) <= max_frames:
        return {"ok": False, "score": 0, "changed_transitions": 0,
                "issues": ["frame_count_out_of_bounds"]}
    previous = None
    changed_transitions = 0
    for frame in frames:
        if not isinstance(frame, dict):
            issues.append("frame_not_object")
            continue
        caption = frame.get("caption")
        if not isinstance(caption, str) or not caption.strip():
            issues.append("missing_caption")
        current = _state(frame.get("cells"))
        if current is None:
            issues.append("missing_cells")
        elif previous is not None and current != previous:
            changed_transitions += 1
        previous = current
    if changed_transitions == 0:
        issues.append("no_state_change")
    score = max(0, 100 - 25 * len(set(issues)))
    return {
        "ok": not issues,
        "score": score,
        "changed_transitions": changed_transitions,
        "issues": sorted(set(issues)),
    }
