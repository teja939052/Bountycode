"""Read historical JSON exports without a database server or database driver.

Files must be local, immutable, explicitly supplied exports. Missing source
files are errors, not empty collections. No connection to the retired store.
"""
import json
from pathlib import Path
import re
from typing import AsyncIterator, Optional
from datetime import datetime, timezone


def _decode(value):
    if isinstance(value, list):
        return [_decode(v) for v in value]
    if isinstance(value, dict):
        if set(value) == {"$oid"}:
            ident = value["$oid"]
            if not isinstance(ident, str) or not re.fullmatch(r"[0-9a-fA-F]{24}", ident):
                raise ValueError("Malformed archived identifier")
            return ident.lower()
        if set(value) == {"$date"}:
            date = value["$date"]
            if isinstance(date, dict) and set(date) == {"$numberLong"}:
                return datetime.fromtimestamp(int(date["$numberLong"])/1000, tz=timezone.utc)
            if isinstance(date, str):
                return datetime.fromisoformat(date.replace("Z","+00:00"))
            raise ValueError("Unsupported archived date")
        if set(value) in ({"$numberLong"}, {"$numberInt"}):
            return int(next(iter(value.values())))
        if set(value) == {"$numberDouble"}:
            return float(value["$numberDouble"])
        return {k:_decode(v) for k,v in value.items()}
    return value


class ExportReader:
    def __init__(self, source_dir: str | Path):
        self.root = Path(source_dir).expanduser().resolve()
        self.connected = False

    async def connect(self):
        if not self.root.is_dir():
            raise FileNotFoundError("Historical export directory does not exist")
        self.connected = True

    async def disconnect(self):
        self.connected = False

    def _documents(self, name: str):
        if not self.connected:
            raise RuntimeError("Export reader is not open")
        if not re.fullmatch(r"[a-zA-Z0-9_]+", name):
            raise ValueError("Invalid export filename")
        json_path = self.root / (name + ".json")
        ndjson_path = self.root / (name + ".jsonl")
        if json_path.is_file() == ndjson_path.is_file():
            raise ValueError(f"Exactly one explicit export required for {name}")
        if json_path.is_file():
            rows = json.loads(json_path.read_text(encoding="utf-8"))
            if not isinstance(rows, list):
                raise ValueError("JSON export must be an array")
        else:
            with ndjson_path.open(encoding="utf-8") as stream:
                rows = [json.loads(line) for line in stream if line.strip()]
        docs = [_decode(row) for row in rows]
        if any(not isinstance(row, dict) or not isinstance(row.get("_id"),str) or not row["_id"] for row in docs):
            raise ValueError(f"Missing or unsupported source identifier in {name}")
        ids = [row["_id"] for row in docs]
        if len(ids) != len(set(ids)):
            raise ValueError(f"Duplicate source identifiers in {name}")
        return sorted(docs,key=lambda row:row["_id"])

    async def collection_count(self, collection_name: str) -> int:
        return len(self._documents(collection_name))

    async def find_all(self, collection_name: str, batch_size: int=100,
                       after_id: Optional[str]=None) -> AsyncIterator[list[dict]]:
        if batch_size < 1:
            raise ValueError("Positive batch size required")
        rows = self._documents(collection_name)
        if after_id is not None:
            if after_id not in {row["_id"] for row in rows}:
                raise ValueError("Checkpoint not found in source export")
            rows = [row for row in rows if row["_id"] > after_id]
        for i in range(0,len(rows),batch_size):
            yield rows[i:i+batch_size]

    async def find_one(self, collection_name: str, query: dict) -> Optional[dict]:
        return next((row for row in self._documents(collection_name)
                     if all(row.get(k)==v for k,v in query.items())), None)
