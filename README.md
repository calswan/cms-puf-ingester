# cms-puf-ingester

Quarterly CMS Medicare Part D / MA-PD Public Use File (PUF) ingester. Downloads the latest
CMS Plan Finder PUF release, parses the pipe-delimited files, filters to a configurable set
of states (default: VA), and writes the result into a local SQLite database.

**Scope (v0.1):** download + parse + load. **No cost calculation, no API.**

## Quickstart

```bash
uv sync
uv run cms-puf discover --year 2026
uv run cms-puf run --latest --states VA
uv run cms-puf status
```

The SQLite database lands at `data/cms_puf.db`. Raw ZIPs at `data/raw/{quarter}/`, extracted
files at `data/extracted/{quarter}/`.

## CLI

```
cms-puf discover [--year YEAR]
cms-puf fetch    --quarter 2026Q2 | --latest
cms-puf parse    --quarter 2026Q2 [--states VA]
cms-puf load     --quarter 2026Q2 [--states VA] [--db PATH]
cms-puf run      --latest [--states VA]
cms-puf status   [--db PATH]
cms-puf init-db  [--db PATH]
```

Global flags: `--data-dir`, `--db`, `--force-redownload`, `--dry-run`, `--log-level`.

## Source files & schema

See `src/cms_puf_ingester/db/schema.sql` for the full table layout. Each table carries a
`quarter` column so multiple quarters can coexist.

## CMS source URL

The CMS Plan Finder PUF download URL is documented in `src/cms_puf_ingester/config.py`. Confirm
the pattern against [cms.gov Part D coverage](https://www.cms.gov/medicare/prescription-drug-coverage/prescriptiondrugcovgenin/)
when starting a new quarter — historically stable but occasionally renamed.

## Disk usage per quarter

~500MB raw ZIP, ~8GB extracted, ~1GB DB. No prune command in v0.1 — clean `data/raw/` and
`data/extracted/` manually when disk pressure matters.
