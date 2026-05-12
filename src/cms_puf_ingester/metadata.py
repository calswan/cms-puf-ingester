"""ingest_metadata writes (idempotency anchor)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from .config import PARSER_VERSION


def upsert_metadata(
    conn: sqlite3.Connection,
    *,
    quarter: str,
    source_url: str | None = None,
    file_sha256: str | None = None,
    downloaded_at: datetime | None = None,
    row_counts: dict[str, int] | None = None,
    completed: bool = False,
) -> None:
    conn.execute(
        """
        INSERT INTO ingest_metadata
          (quarter, source_url, downloaded_at, file_sha256, row_counts_json,
           parser_version, completed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(quarter) DO UPDATE SET
          source_url      = COALESCE(excluded.source_url, ingest_metadata.source_url),
          downloaded_at   = COALESCE(excluded.downloaded_at, ingest_metadata.downloaded_at),
          file_sha256     = COALESCE(excluded.file_sha256, ingest_metadata.file_sha256),
          row_counts_json = COALESCE(excluded.row_counts_json, ingest_metadata.row_counts_json),
          parser_version  = excluded.parser_version,
          completed_at    = COALESCE(excluded.completed_at, ingest_metadata.completed_at)
        """,
        (
            quarter,
            source_url,
            downloaded_at.isoformat() if downloaded_at else None,
            file_sha256,
            json.dumps(row_counts) if row_counts is not None else None,
            PARSER_VERSION,
            datetime.utcnow().isoformat() if completed else None,
        ),
    )


def is_complete(conn: sqlite3.Connection, quarter: str) -> bool:
    cur = conn.execute(
        "SELECT completed_at FROM ingest_metadata WHERE quarter = ?", (quarter,)
    )
    row = cur.fetchone()
    return bool(row and row[0])


def status_rows(conn: sqlite3.Connection) -> list[tuple]:
    cur = conn.execute(
        """
        SELECT quarter, source_url, downloaded_at, completed_at, parser_version,
               row_counts_json
        FROM ingest_metadata
        ORDER BY quarter DESC
        """
    )
    return list(cur.fetchall())
