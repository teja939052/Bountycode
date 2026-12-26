"""Project only explicit source-authored revision artifacts into replay frames.

The caller must have resolved the founder-approved reference answer. No source
changes, inference, code execution, answer review, grading or public approval.
"""
from app.services.practice_visuals import frame

VERSION = "revision-source-replay-v1"
MAX_FRAMES = 80


def scalar(value):
    if type(value) in (int, bool):
        return str(value)
    if value is None:
        return "None"
    if isinstance(value, str) and 0 < len(value.strip()) <= 180 and len(value) <= 180:
        return value
    raise ValueError("Unsupported source value")


def cell(label, value):
    return {"label": label, "value": scalar(value)}


def array_cells(prefix, values):
    if not isinstance(values, list) or not 1 <= len(values) <= 10:
        raise ValueError("Unsupported source array")
    return [cell(f"{prefix} {i}", v) for i, v in enumerate(values)]


def _frames(trace):
    if isinstance(trace, str):
        # Preserve exact authored lines; do not split prose into inferred
        # algorithm steps or simulate a branch that was not in the source.
        lines = [line.strip() for line in trace.splitlines() if line.strip()]
        if not 1 <= len(lines) <= MAX_FRAMES:
            return []
        result = []
        for line in lines:
            parts = [p.strip() for p in line.split("→")]
            if 2 <= len(parts) <= 12 and all(parts):
                cells = [cell(str(i + 1), part) for i, part in enumerate(parts)]
                layout = "flow"
            elif len(line) <= 180:
                cells, layout = [cell("Source", line)], "passage"
            else:
                # Long unstructured prose is left in the source explanation.
                return []
            result.append({"caption": line, "layout": layout, "cells": cells})
        return result
    if not isinstance(trace, dict):
        return []
    kind = trace.get("kind")
    frames = []
    if kind == "cpu_timeline":
        intervals = trace.get("intervals")
        if not isinstance(intervals, list) or not 1 <= len(intervals) <= MAX_FRAMES:
            return []
        for interval in intervals:
            if not isinstance(interval, dict) or set(interval) != {"process", "start", "end"}:
                return []
            if type(interval["start"]) is not int or type(interval["end"]) is not int or interval["end"] <= interval["start"]:
                return []
            frames.append({"caption": "Source scheduling interval", "layout": "timeline",
                           "cells": [cell("Process", interval["process"]), cell("Start", interval["start"]), cell("End", interval["end"])]})
    elif kind in {"allocation_trace", "page_trace"}:
        steps = trace.get("steps")
        if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_FRAMES:
            return []
        for step in steps:
            if not isinstance(step, dict):
                return []
            if kind == "allocation_trace" and set(step) == {"request_kb", "hole", "remaining_kb"}:
                cells = [cell("Request (KB)", step["request_kb"]), cell("Hole", step["hole"])]
                cells += array_cells("Remaining KB", step["remaining_kb"])
            elif kind == "page_trace" and set(step) == {"reference", "resident_pages", "fault", "evicted"}:
                cells = [cell("Reference", step["reference"]), cell("Fault", step["fault"]), cell("Evicted", step["evicted"])]
                cells += array_cells("Resident", step["resident_pages"])
            else:
                return []
            frames.append({"caption": "Source allocation step" if kind == "allocation_trace" else "Source page reference",
                           "layout": "relation", "cells": cells})
    elif kind == "disk_head_path":
        cylinders = trace.get("cylinders")
        if not isinstance(cylinders, list) or not 1 <= len(cylinders) <= MAX_FRAMES or any(type(v) is not int for v in cylinders):
            return []
        for i, cylinder in enumerate(cylinders):
            cells = [cell("Cylinder", cylinder)]
            if i:
                cells.insert(0, cell("Previous cylinder", cylinders[i - 1]))
            if i == len(cylinders) - 1 and type(trace.get("total_movement")) is int:
                cells.append(cell("Source total movement", trace["total_movement"]))
            frames.append({"caption": "Source disk head position", "layout": "timeline", "cells": cells})
    return frames


def source_replay(raw):
    """Return an allowlisted source model, or no model if unsupported."""
    if not isinstance(raw, dict):
        return None
    try:
        frames = _frames(raw.get("solution_trace") or raw.get("diagram_text"))
    except (ValueError, TypeError, KeyError):
        return None
    if not frames or len(frames) > MAX_FRAMES or any(frame(f) is None for f in frames):
        return None
    return {"version": VERSION, "provenance": "source_artifact", "execution_verified": False,
            "title": "Source-authored walkthrough", "frames": frames}
