"""Discover the latest available CMS quarterly PUF release.

Strategy: build candidate URLs from CMS_PUF_URL_CANDIDATES and HEAD-probe each. Walk backwards
from the most recent quarter (or the requested year) until one HEAD returns 200. If none of
the candidate patterns work, fall back to scraping the landing page for any `.zip` link.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup

from .config import (
    CMS_PUF_LANDING_URL,
    CMS_PUF_URL_CANDIDATES,
    current_quarter,
    previous_quarter,
    quarter_label,
)
from .logging_setup import get_logger

log = get_logger(__name__)

HTTP_TIMEOUT = httpx.Timeout(20.0)


@dataclass(frozen=True)
class DiscoveredRelease:
    year: int
    quarter: int
    url: str

    @property
    def label(self) -> str:
        return quarter_label(self.year, self.quarter)


def _candidate_urls(year: int, quarter: int) -> list[str]:
    return [
        tpl.format(year=year, quarter=quarter, Q=f"Q{quarter}")
        for tpl in CMS_PUF_URL_CANDIDATES
    ]


def _head_ok(client: httpx.Client, url: str) -> bool:
    try:
        r = client.head(url, follow_redirects=True, timeout=HTTP_TIMEOUT)
        return r.status_code == 200
    except httpx.HTTPError:
        return False


def find_release(year: int, quarter: int) -> DiscoveredRelease | None:
    """Return the first candidate URL that HEAD-probes 200 for the given quarter."""
    with httpx.Client() as client:
        for url in _candidate_urls(year, quarter):
            log.debug("discover.head", url=url)
            if _head_ok(client, url):
                return DiscoveredRelease(year=year, quarter=quarter, url=url)
    return None


def find_latest_release(max_lookback: int = 4) -> DiscoveredRelease | None:
    """Walk backwards from current quarter looking for the first available release."""
    year, quarter = current_quarter()
    for _ in range(max_lookback):
        rel = find_release(year, quarter)
        if rel is not None:
            return rel
        year, quarter = previous_quarter(year, quarter)
    log.warning("discover.fallback_to_scrape")
    return scrape_landing_page()


def list_releases_for_year(year: int) -> list[DiscoveredRelease]:
    """All quarters in `year` that HEAD-probe successfully."""
    out: list[DiscoveredRelease] = []
    for q in (1, 2, 3, 4):
        rel = find_release(year, q)
        if rel is not None:
            out.append(rel)
    return out


def scrape_landing_page() -> DiscoveredRelease | None:
    """Fallback: parse the CMS landing page for a `.zip` link matching a quarterly PUF."""
    try:
        with httpx.Client(timeout=HTTP_TIMEOUT) as client:
            r = client.get(CMS_PUF_LANDING_URL, follow_redirects=True)
            r.raise_for_status()
    except httpx.HTTPError as e:
        log.error("discover.landing_fetch_failed", error=str(e))
        return None
    soup = BeautifulSoup(r.text, "html.parser")
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.lower().endswith(".zip") and "puf" in href.lower():
            log.info("discover.scraped_link", href=href)
            # We don't know the exact year/quarter from the link alone; caller should set them
            # based on context. Return year=0, quarter=0 as a sentinel and let the CLI prompt.
            return DiscoveredRelease(year=0, quarter=0, url=href)
    return None
