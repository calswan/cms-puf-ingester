"""Bulk-insert helpers. One transaction per (quarter, table)."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Sequence


def replace_quarter(conn: sqlite3.Connection, table: str, quarter: str) -> int:
    """Delete existing rows for `quarter` in `table`. Returns deleted row count."""
    cur = conn.execute(f"DELETE FROM {table} WHERE quarter = ?", (quarter,))
    return cur.rowcount


def insert_rows(
    conn: sqlite3.Connection,
    table: str,
    columns: Sequence[str],
    rows: Iterable[tuple],
    *,
    batch_size: int = 10_000,
) -> int:
    """`executemany` insert; returns total rows inserted."""
    placeholders = ",".join("?" * len(columns))
    col_list = ",".join(columns)
    sql = f"INSERT OR REPLACE INTO {table} ({col_list}) VALUES ({placeholders})"
    total = 0
    batch: list[tuple] = []
    for row in rows:
        batch.append(row)
        if len(batch) >= batch_size:
            conn.executemany(sql, batch)
            total += len(batch)
            batch.clear()
    if batch:
        conn.executemany(sql, batch)
        total += len(batch)
    return total
