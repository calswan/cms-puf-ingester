"""Extract a CMS PUF ZIP, flattening nested directories. Case-insensitive filename lookup."""

from __future__ import annotations

import fnmatch
import zipfile
from collections.abc import Iterable
from pathlib import Path

from .config import FILE_SPECS, FileSpec
from .logging_setup import get_logger

log = get_logger(__name__)


def extract_zip(zip_path: Path, dest_dir: Path) -> list[Path]:
    """Extract `zip_path` into `dest_dir` (flat). Returns extracted file paths."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            target = dest_dir / Path(info.filename).name
            with zf.open(info) as src, target.open("wb") as out:
                while chunk := src.read(1 << 20):
                    out.write(chunk)
            extracted.append(target)
    log.info("unzip.done", zip=str(zip_path), file_count=len(extracted))
    return extracted


def find_file(extracted_dir: Path, spec: FileSpec) -> Path | None:
    """First file in `extracted_dir` matching any of `spec.patterns` (case-insensitive)."""
    files = list(extracted_dir.iterdir())
    for pattern in spec.patterns:
        for f in files:
            if fnmatch.fnmatch(f.name.lower(), pattern.lower()):
                return f
    return None


def discover_files(extracted_dir: Path) -> dict[str, Path]:
    """Map canonical name -> actual path for every FileSpec we can locate."""
    found: dict[str, Path] = {}
    for name, spec in FILE_SPECS.items():
        path = find_file(extracted_dir, spec)
        if path is not None:
            found[name] = path
        else:
            log.warning("unzip.missing_file", canonical=name, patterns=spec.patterns)
    return found


def missing_canonicals(found: dict[str, Path], required: Iterable[str]) -> list[str]:
    return [name for name in required if name not in found]
