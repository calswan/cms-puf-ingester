"""cms-puf CLI (typer)."""

from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Annotated

import polars as pl
import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .config import (
    DEFAULT_DATA_DIR,
    DEFAULT_DB_PATH,
    DEFAULT_STATES,
    current_quarter,
    parse_quarter_label,
    quarter_label,
)
from .db.filter_va import apply_va_cascade
from .db.load import insert_rows, replace_quarter
from .db.migrations import apply_schema, open_db
from .discover import find_latest_release, find_release, list_releases_for_year
from .fetch import download, sha256_of
from .logging_setup import configure_logging, get_logger
from .metadata import is_complete, status_rows, upsert_metadata
from .parse import REGISTRY, parse_to_lazyframe
from .unzip import discover_files, extract_zip

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Quarterly CMS Medicare Part D PUF ingester.",
)
console = Console()
log = get_logger("cli")


# --- Common options -------------------------------------------------------------------------

DataDirOpt = Annotated[Path, typer.Option("--data-dir", help="Local data root.")]
DbOpt = Annotated[Path, typer.Option("--db", help="SQLite path.")]
LogLevelOpt = Annotated[str, typer.Option("--log-level", help="DEBUG/INFO/WARNING/ERROR.")]


def _state_list(states_csv: str) -> tuple[str, ...]:
    return tuple(s.strip().upper() for s in states_csv.split(",") if s.strip())


def _resolve_quarter(quarter: str | None, latest: bool) -> str:
    if latest and quarter:
        raise typer.BadParameter("--quarter and --latest are mutually exclusive")
    if quarter:
        y, q = parse_quarter_label(quarter)
        return quarter_label(y, q)
    if latest:
        rel = find_latest_release()
        if rel is None or rel.year == 0:
            console.print("[red]Could not auto-detect latest CMS PUF release.[/red]")
            console.print(f"Visit landing page and pass --quarter manually.")
            raise typer.Exit(2)
        return rel.label
    y, q = current_quarter()
    return quarter_label(y, q)


# --- Commands -------------------------------------------------------------------------------

@app.callback()
def root(
    log_level: LogLevelOpt = "INFO",
) -> None:
    configure_logging(log_level)


@app.command()
def version() -> None:
    """Print version."""
    console.print(f"cms-puf-ingester {__version__}")


@app.command("init-db")
def init_db(db: DbOpt = DEFAULT_DB_PATH) -> None:
    """Create the SQLite schema (idempotent)."""
    apply_schema(db)
    console.print(f"[green]Schema applied[/green] -> {db}")


@app.command()
def discover(
    year: Annotated[int | None, typer.Option("--year")] = None,
) -> None:
    """List CMS PUF releases. With --year, lists all four quarters; otherwise finds the latest."""
    if year is not None:
        rels = list_releases_for_year(year)
        if not rels:
            console.print(f"[yellow]No quarterly PUF releases found for {year}.[/yellow]")
            raise typer.Exit(1)
        table = Table("Quarter", "URL")
        for r in rels:
            table.add_row(r.label, r.url)
        console.print(table)
        return

    rel = find_latest_release()
    if rel is None:
        console.print("[red]No release discovered.[/red]")
        raise typer.Exit(1)
    console.print(f"Latest: [green]{rel.label or '(unknown quarter)'}[/green] -> {rel.url}")


@app.command()
def fetch(
    quarter: Annotated[str | None, typer.Option("--quarter")] = None,
    latest: Annotated[bool, typer.Option("--latest")] = False,
    data_dir: DataDirOpt = DEFAULT_DATA_DIR,
    force: Annotated[bool, typer.Option("--force-redownload")] = False,
) -> None:
    """Download the quarterly ZIP from CMS."""
    label = _resolve_quarter(quarter, latest)
    y, q = parse_quarter_label(label)
    rel = find_release(y, q)
    if rel is None:
        console.print(f"[red]Could not locate CMS URL for {label}.[/red]")
        raise typer.Exit(2)
    dest = data_dir / "raw" / label / f"cms_puf_{label}.zip"
    download(rel.url, dest, force=force)
    sha = sha256_of(dest)
    console.print(f"[green]Downloaded[/green] {dest} sha256={sha[:12]}…")


def _parse_and_load(
    conn: sqlite3.Connection,
    extracted_dir: Path,
    quarter: str,
    states: tuple[str, ...],
) -> dict[str, int]:
    """Read each PUF, optionally pre-filter rows by state, insert into SQLite."""
    found = discover_files(extracted_dir)
    row_counts: dict[str, int] = {}

    for canonical, parser in REGISTRY.items():
        path = found.get(canonical)
        if path is None:
            log.warning("parse.skip_missing", canonical=canonical)
            continue
        log.info("parse.start", canonical=canonical, file=str(path))
        lf = parse_to_lazyframe(parser, path)

        # Pre-filter geographic_locator at parse time to keep staging table small.
        if canonical == "geographic_locator":
            lf = lf.filter(pl.col("state").is_in(list(states)))

        df = lf.collect()
        replace_quarter(conn, parser.table, quarter)
        cols = ("quarter", *parser.schema_columns)
        rows = ((quarter, *row) for row in df.iter_rows())
        n = insert_rows(conn, parser.table, cols, rows)
        row_counts[parser.table] = n
        log.info("parse.loaded", table=parser.table, rows=n)

    return row_counts


@app.command()
def load(
    quarter: Annotated[str, typer.Option("--quarter")],
    states: Annotated[str, typer.Option("--states")] = ",".join(DEFAULT_STATES),
    data_dir: DataDirOpt = DEFAULT_DATA_DIR,
    db: DbOpt = DEFAULT_DB_PATH,
    force: Annotated[bool, typer.Option("--force")] = False,
) -> None:
    """Parse extracted PUFs and load to SQLite. Requires a prior successful `fetch`."""
    label = _resolve_quarter(quarter, latest=False)
    state_tuple = _state_list(states)
    extracted_dir = data_dir / "extracted" / label
    zip_path = data_dir / "raw" / label / f"cms_puf_{label}.zip"

    if not extracted_dir.exists() or not any(extracted_dir.iterdir()):
        if not zip_path.exists():
            console.print(f"[red]No ZIP at {zip_path} and no extracted dir at {extracted_dir}.[/red]")
            raise typer.Exit(2)
        extract_zip(zip_path, extracted_dir)

    apply_schema(db)
    with open_db(db, bulk_load=True) as conn:
        if is_complete(conn, label) and not force:
            console.print(f"[yellow]{label} already loaded. Use --force to reingest.[/yellow]")
            return
        conn.execute("BEGIN")
        try:
            row_counts = _parse_and_load(conn, extracted_dir, label, state_tuple)
            deleted = apply_va_cascade(conn, label, state_tuple)
            upsert_metadata(
                conn,
                quarter=label,
                row_counts={"inserted": row_counts, "deleted_by_cascade": deleted},
                completed=True,
            )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    console.print(f"[green]Loaded {label}[/green] into {db}")


@app.command()
def run(
    quarter: Annotated[str | None, typer.Option("--quarter")] = None,
    latest: Annotated[bool, typer.Option("--latest")] = False,
    states: Annotated[str, typer.Option("--states")] = ",".join(DEFAULT_STATES),
    data_dir: DataDirOpt = DEFAULT_DATA_DIR,
    db: DbOpt = DEFAULT_DB_PATH,
    force: Annotated[bool, typer.Option("--force")] = False,
) -> None:
    """End-to-end: discover (if --latest), fetch, extract, parse, load, cascade-filter."""
    label = _resolve_quarter(quarter, latest=latest)
    y, q = parse_quarter_label(label)
    state_tuple = _state_list(states)

    apply_schema(db)
    with open_db(db, bulk_load=True) as conn:
        if is_complete(conn, label) and not force:
            console.print(f"[yellow]{label} already complete. Use --force to redo.[/yellow]")
            return

    rel = find_release(y, q)
    if rel is None:
        console.print(f"[red]Could not locate CMS URL for {label}.[/red]")
        raise typer.Exit(2)

    zip_path = data_dir / "raw" / label / f"cms_puf_{label}.zip"
    download(rel.url, zip_path, force=force)
    sha = sha256_of(zip_path)

    extracted_dir = data_dir / "extracted" / label
    extract_zip(zip_path, extracted_dir)

    with open_db(db, bulk_load=True) as conn:
        conn.execute("BEGIN")
        try:
            upsert_metadata(
                conn,
                quarter=label,
                source_url=rel.url,
                file_sha256=sha,
                downloaded_at=datetime.utcnow(),
            )
            row_counts = _parse_and_load(conn, extracted_dir, label, state_tuple)
            deleted = apply_va_cascade(conn, label, state_tuple)
            upsert_metadata(
                conn,
                quarter=label,
                row_counts={"inserted": row_counts, "deleted_by_cascade": deleted},
                completed=True,
            )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    console.print(f"[green]Run complete: {label}[/green] -> {db}")


@app.command()
def status(db: DbOpt = DEFAULT_DB_PATH) -> None:
    """Show ingest history."""
    if not db.exists():
        console.print(f"[yellow]No DB at {db}[/yellow]")
        raise typer.Exit(1)
    with open_db(db) as conn:
        rows = status_rows(conn)
    if not rows:
        console.print("[yellow]No ingest_metadata rows.[/yellow]")
        return
    table = Table("Quarter", "Downloaded", "Completed", "Parser", "Row Counts")
    for q, _url, downloaded, completed, parser_v, counts in rows:
        try:
            rc = json.loads(counts or "{}")
            short = ", ".join(f"{k}={sum(v.values()) if isinstance(v, dict) else v}" for k, v in rc.items())
        except json.JSONDecodeError:
            short = counts or ""
        table.add_row(q, downloaded or "", completed or "", parser_v or "", short)
    console.print(table)


if __name__ == "__main__":
    sys.exit(app())
