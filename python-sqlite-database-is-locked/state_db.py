"""SQLite state for automation scripts that may run at the same time.

Python 3.10+, standard library only. SQLite 3.35+ (for RETURNING).

    from state_db import open_db, write, mark_seen, get_state, set_state

    with open_db("state.db") as con:
        with write(con):
            new = mark_seen(con, "feed", urls)    # only the URLs not seen before
            set_state(con, "last_run", {"ok": True, "new": len(new)})
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if sqlite3.sqlite_version_info < (3, 35, 0):
    raise RuntimeError(f"SQLite {sqlite3.sqlite_version} is too old: RETURNING needs 3.35+")

SCHEMA = """
CREATE TABLE IF NOT EXISTS state (
    name    TEXT PRIMARY KEY,
    value   TEXT NOT NULL,              -- JSON
    updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS seen (
    scope      TEXT NOT NULL,           -- e.g. a feed name or a watched page
    key        TEXT NOT NULL,           -- e.g. a URL, a GUID or a file hash
    first_seen TEXT NOT NULL,
    last_seen  TEXT NOT NULL,
    hits       INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (scope, key)
);
"""


def utcnow() -> str:
    """ISO 8601 text in UTC. Avoids the default datetime adapter (deprecated in 3.12)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def open_db(path: str | os.PathLike, timeout: float = 30.0) -> Iterator[sqlite3.Connection]:
    """Open (and create) the database, and always close it."""
    con = sqlite3.connect(path, timeout=timeout, isolation_level=None)  # we send BEGIN ourselves
    try:
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")     # off by default, per connection
        if con.execute("PRAGMA journal_mode").fetchone()[0] != "wal":
            con.execute("PRAGMA journal_mode = WAL")   # stored in the file, so only once
        con.execute("PRAGMA synchronous = NORMAL")  # safe with WAL, fewer fsyncs
        with write(con):                            # executescript() would COMMIT early
            for statement in SCHEMA.split(";"):
                if statement.strip():
                    con.execute(statement)
        yield con
    finally:
        con.close()


@contextmanager
def write(con: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """One write transaction. BEGIN IMMEDIATE takes the write lock up front,
    so the busy timeout applies and read-then-write code can't lose updates."""
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
    except BaseException:
        con.execute("ROLLBACK")
        raise
    else:
        con.execute("COMMIT")


def get_state(con: sqlite3.Connection, name: str, default: Any = None) -> Any:
    row = con.execute("SELECT value FROM state WHERE name = ?", (name,)).fetchone()
    return default if row is None else json.loads(row["value"])


def set_state(con: sqlite3.Connection, name: str, value: Any) -> None:
    con.execute(
        "INSERT INTO state (name, value, updated) VALUES (?, ?, ?) "
        "ON CONFLICT(name) DO UPDATE SET value = excluded.value, updated = excluded.updated",
        (name, json.dumps(value), utcnow()),
    )


def mark_seen(con: sqlite3.Connection, scope: str, keys: Iterable[str]) -> list[str]:
    """Record keys as seen and return the ones that are new, in input order."""
    now = utcnow()
    new = []
    for key in dict.fromkeys(keys):          # drop duplicates, keep order
        hits = con.execute(
            "INSERT INTO seen (scope, key, first_seen, last_seen) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(scope, key) DO UPDATE SET last_seen = excluded.last_seen, hits = hits + 1 "
            "RETURNING hits",
            (scope, key, now, now),
        ).fetchone()[0]
        if hits == 1:
            new.append(key)
    return new


def backup(con: sqlite3.Connection, dest: str | os.PathLike) -> Path:
    """Consistent copy, including what is still in the -wal file. Safe while others write."""
    dest = Path(dest)
    tmp = dest.with_name(dest.name + ".part")
    tmp.unlink(missing_ok=True)
    target = sqlite3.connect(tmp)
    try:
        con.backup(target)
        target.execute("PRAGMA journal_mode = DELETE")  # one self-contained file
    finally:
        target.close()
    check = sqlite3.connect(f"file:{tmp}?mode=ro", uri=True)
    try:
        result = check.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        check.close()
    if result != "ok":
        raise RuntimeError(f"backup failed integrity_check: {result}")
    os.replace(tmp, dest)
    return dest


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python state_db.py DB [backup DEST]", file=sys.stderr)
        return 2
    with open_db(sys.argv[1]) as con:
        if sys.argv[2:3] == ["backup"]:
            print("backup written:", backup(con, sys.argv[3]))
            return 0
        print("journal_mode:", con.execute("PRAGMA journal_mode").fetchone()[0])
        for row in con.execute("SELECT scope, count(*) AS n FROM seen GROUP BY scope"):
            print(f"seen[{row['scope']}]: {row['n']} keys")
        for row in con.execute("SELECT name, value, updated FROM state ORDER BY name"):
            print(f"state[{row['name']}] = {row['value']}  ({row['updated']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
