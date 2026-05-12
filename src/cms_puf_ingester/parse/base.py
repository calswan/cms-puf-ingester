"""Shared parsing primitives.

A PufParser declares: which PUF file (canonical name), the destination SQLite table, the
column rename map (CMS source name -> schema column name), and dtype overrides. The
`parse_to_lazyframe` helper streams the pipe-delimited file via polars `scan_csv` and applies
the rename + dtype coercion + column selection. It is tolerant of missing CMS columns (fills
NULL) and ignores extra CMS columns (logs them at WARN once per file).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from ..logging_setup import get_logger

log = get_logger(__name__)


@dataclass(frozen=True)
class PufParser:
    canonical_name: str                       # matches a key in config.FILE_SPECS
    table: str                                # destination SQLite table
    column_map: dict[str, str]                # CMS column header -> schema column
    dtype_overrides: dict[str, pl.DataType] = field(default_factory=dict)
    # schema columns *besides* `quarter` (which is added at the SQL load step).
    # Order here is the INSERT column order.
    schema_columns: tuple[str, ...] = field(default_factory=tuple)


def _scan(path: Path) -> pl.LazyFrame:
    """polars scan_csv with sensible defaults for CMS pipe-delimited text."""
    return pl.scan_csv(
        path,
        separator="|",
        has_header=True,
        infer_schema_length=0,         # read all as strings; we coerce explicitly
        ignore_errors=True,
        encoding="utf8-lossy",
        truncate_ragged_lines=True,
        null_values=["", "NA", "N/A", "."],
    )


def parse_to_lazyframe(parser: PufParser, path: Path) -> pl.LazyFrame:
    """Apply parser's rename + dtype + select to file at `path`."""
    lf = _scan(path)
    headers = lf.collect_schema().names()

    # Normalize headers to the parser's expected CMS-side names. CMS sometimes wraps headers
    # in quotes or pads with whitespace.
    normalized = {h: h.strip().strip('"').upper() for h in headers}
    lf = lf.rename(normalized)

    known_cms = set(parser.column_map.keys())
    present = set(normalized.values())
    missing = known_cms - present
    extra = present - known_cms
    if extra:
        log.warning(
            "parse.extra_columns",
            file=path.name,
            extra=sorted(extra),
            note="ignoring columns not in column_map",
        )
    if missing:
        log.warning(
            "parse.missing_columns",
            file=path.name,
            missing=sorted(missing),
            note="will fill NULL",
        )

    # Rename CMS -> schema, then add NULL columns for any missing ones.
    lf = lf.rename({k: v for k, v in parser.column_map.items() if k in present})
    for cms_name in missing:
        schema_name = parser.column_map[cms_name]
        lf = lf.with_columns(pl.lit(None).alias(schema_name))

    # dtype coercion
    casts = []
    for col, dtype in parser.dtype_overrides.items():
        casts.append(pl.col(col).cast(dtype, strict=False))
    if casts:
        lf = lf.with_columns(casts)

    if parser.schema_columns:
        lf = lf.select(list(parser.schema_columns))
    return lf
