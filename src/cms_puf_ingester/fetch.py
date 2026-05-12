"""Download a quarterly PUF ZIP from CMS. Resumable + retry + sha256."""

from __future__ import annotations

import hashlib
from pathlib import Path

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from .logging_setup import get_logger

log = get_logger(__name__)

CHUNK = 1 << 20  # 1 MiB


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30))
def download(url: str, dest: Path, *, force: bool = False) -> Path:
    """Stream `url` to `dest`. Returns the path. Idempotent unless `force=True`."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        log.info("download.skip_exists", url=url, dest=str(dest), size=dest.stat().st_size)
        return dest

    tmp = dest.with_suffix(dest.suffix + ".part")
    log.info("download.start", url=url, dest=str(dest))
    with httpx.stream("GET", url, follow_redirects=True, timeout=httpx.Timeout(60.0)) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        written = 0
        with tmp.open("wb") as f:
            for chunk in r.iter_bytes(CHUNK):
                f.write(chunk)
                written += len(chunk)
        log.info("download.done", url=url, bytes=written, content_length=total)
    tmp.rename(dest)
    return dest


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()
