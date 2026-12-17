"""Durable local transaction journal for trusted Linux/WSL storage.

SQLite serializes writers and commits each validated event atomically.
The hash chain detects accidental corruption, not malicious rewriting.
No provider calls or release authorization are implemented here.
"""
import hashlib
import json
import os
import sqlite3
from pathlib import Path
from contextlib import closing

from bountyops_transaction import replay, transition

GENESIS = "0" * 64


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(commit, seq, previous, payload):
    return hashlib.sha256(canonical([commit, seq, previous, payload]).encode()).hexdigest()


class Journal:
    def __init__(self, path, commit):
        self.path = Path(path)
        self.commit = commit
        replay(commit, [])
        # Caller must use a trusted private local directory, not a shared repo.
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        if self.path.stat().st_mode & 0o077:
            raise ValueError("Journal must be private")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), candidate TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO meta VALUES (1, ?)", (commit,))
            self._read(db)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA synchronous=FULL")
        return db

    def _read(self, db):
        row = db.execute("SELECT candidate FROM meta WHERE id=1").fetchone()
        if row != (self.commit,):
            raise ValueError("Journal candidate mismatch")
        events = []
        previous = GENESIS
        for seq, raw, recorded in db.execute("SELECT seq,payload,digest FROM events ORDER BY seq"):
            payload = json.loads(raw)
            if seq != len(events) + 1 or recorded != digest(self.commit, seq, previous, payload):
                raise ValueError("Journal integrity failure")
            events.append(payload)
            previous = recorded
        return replay(self.commit, events), len(events), previous

    def state(self):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN")
            return self._read(db)[0]

    def append(self, event, *, expected_count):
        """Compare-and-append, rejecting stale writers and invalid transitions."""
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            state, count, previous = self._read(db)
            if count != expected_count:
                raise ValueError("Stale journal writer")
            next_state = transition(state, **event)
            seq = count + 1
            db.execute("INSERT INTO events VALUES (?, ?, ?)",
                       (seq, canonical(event), digest(self.commit, seq, previous, event)))
        return next_state

    def snapshot(self):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN")
            state, count, head = self._read(db)
            return {"state": state, "count": count, "head": head}
