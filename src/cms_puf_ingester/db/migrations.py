"""Apply schema.sql to a SQLite DB. Idempotent — safe to call on every run."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def open_db(db_path: Path, *, bulk_load: bool = False) -> sqlite3.Connection:
    """Open SQLite with sensible defaults; pass `bulk_load=True` during heavy inserts."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, isolation_level=None)  # explicit transactions
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA journal_mode=WAL;")
    if bulk_load:
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA cache_size=-200000;")  # ~200 MB page cache
        conn.execute("PRAGMA temp_store=MEMORY;")
    return conn


def apply_schema(db_path: Path) -> None:
    sql = SCHEMA_PATH.read_text()
    with open_db(db_path) as conn:
        conn.executescript(sql)
