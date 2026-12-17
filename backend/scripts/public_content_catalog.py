"""Pure skill index builder for reviewed public objects; no eligibility authority."""
from collections import defaultdict
from hashlib import sha256

PAGE_SIZE = 48


def build_catalog(entries, put):
    groups = defaultdict(list)
    for row in entries:
        key = (row["kind"], row["skill_id"])
        groups[key].append({k: row[k] for k in ("id", "version", "title", "hash")})
    buckets = defaultdict(list)
    for (kind, skill), rows in sorted(groups.items()):
        rows.sort(key=lambda row: row["id"])
        pages = [
            put({"schema": 1, "kind": kind, "skill_id": skill,
                 "page": offset // PAGE_SIZE + 1,
                 "entries": rows[offset:offset + PAGE_SIZE]})
            for offset in range(0, len(rows), PAGE_SIZE)
        ]
        bucket = kind + "-" + sha256(skill.encode("utf-8")).hexdigest()[:2]
        buckets[bucket].append({"skill_id": skill, "count": len(rows), "pages": pages})
    return {key: put({"schema": 1, "groups": value})
            for key, value in sorted(buckets.items())}
