"""Print a read-only P0-D content inventory as JSON.

Usage from ``backend``:
    python scripts/audit_p0d_content.py

The output is evidence for review only. It cannot promote, publish, or write
question content, and it cannot replace the PostgreSQL release gate.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.content_audit import audit_registered_banks


def main() -> None:
    backend_root = Path(__file__).resolve().parents[1]
    print(json.dumps(audit_registered_banks(backend_root), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
