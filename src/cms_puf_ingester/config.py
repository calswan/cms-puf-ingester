"""Configuration: paths, CMS URLs, PUF file specs, and constants.

CMS publishes the quarterly Plan Finder PUFs as a ZIP. File names occasionally drift between
quarters (case changes, spaces vs underscores), so FILE_SPECS maps a stable canonical name to
a list of case-insensitive glob patterns. Parsers look up files by canonical name.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "cms_puf.db"

PARSER_VERSION = "0.1.0"

# --- CMS Plan Finder PUF source --------------------------------------------------------------
#
# As of 2026, CMS publishes the quarterly Part D Plan Finder PUF as a single ZIP. The URL
# pattern below is the *expected* shape; CMS_PUF_LANDING_URL is the human-facing index page
# used as a fallback when HEAD-probing the candidate ZIP URL fails.
#
# RISK: filename and URL pattern can shift between quarters. discover.py HEAD-probes each
# candidate before downloading; if all fail it scrapes the landing page for a .zip link.

CMS_PUF_LANDING_URL = (
    "https://www.cms.gov/medicare/prescription-drug-coverage/prescriptiondrugcovgenin/"
    "formularyfinder"
)

# Candidate URL templates, in order of preference. {year}=YYYY, {quarter}=1-4, {Q}=Q1-Q4.
CMS_PUF_URL_CANDIDATES: list[str] = [
    "https://www.cms.gov/files/zip/{year}-{Q}-quarterly-prescription-drug-plan-formulary-pharmacy-network-and-pricing-information-data.zip",
    "https://www.cms.gov/files/zip/{year}-quarter-{quarter}-prescription-drug-plan-data.zip",
    "https://www.cms.gov/files/zip/{year}-{Q}-part-d-quarterly-puf.zip",
]


# --- PUF file specs --------------------------------------------------------------------------
#
# Canonical name -> list of case-insensitive filename glob patterns (matched against the names
# inside the extracted directory). The first matching file wins. All files are pipe-delimited
# text with a header row, but parsers may override the delimiter.

@dataclass(frozen=True)
class FileSpec:
    canonical_name: str
    patterns: tuple[str, ...]
    delimiter: str = "|"
    encoding: str = "latin-1"  # CMS files have occasional non-UTF8 bytes


FILE_SPECS: dict[str, FileSpec] = {
    "plan_information": FileSpec(
        "plan_information",
        ("plan information.txt", "plan_information.txt", "planinformation*.txt"),
    ),
    "geographic_locator": FileSpec(
        "geographic_locator",
        ("geographic locator.txt", "geographic_locator.txt", "geo_locator*.txt"),
    ),
    "beneficiary_cost": FileSpec(
        "beneficiary_cost",
        ("beneficiary cost.txt", "beneficiary_cost.txt"),
    ),
    "pharmacy_network": FileSpec(
        "pharmacy_network",
        ("pharmacy network.txt", "pharmacy_network.txt", "pharmacy.txt"),
    ),
    "basic_drugs_formulary": FileSpec(
        "basic_drugs_formulary",
        ("basic drugs formulary file.txt", "basic_drugs_formulary_file.txt"),
    ),
    "excluded_drugs_formulary": FileSpec(
        "excluded_drugs_formulary",
        ("excluded drugs formulary file.txt", "excluded_drugs_formulary_file.txt"),
    ),
    "ndc_to_rxcui": FileSpec(
        "ndc_to_rxcui",
        ("ndc to rxcui.txt", "ndc_to_rxcui.txt", "ndc_rxcui*.txt"),
    ),
    "plan_premium": FileSpec(
        "plan_premium",
        ("plan premium.txt", "plan_premium.txt", "premium*.txt"),
    ),
}


# --- Quarter helpers -------------------------------------------------------------------------

def quarter_label(year: int, quarter: int) -> str:
    if not 1 <= quarter <= 4:
        raise ValueError(f"quarter must be 1..4, got {quarter}")
    return f"{year}Q{quarter}"


def parse_quarter_label(label: str) -> tuple[int, int]:
    """`'2026Q2'` -> `(2026, 2)`."""
    label = label.strip().upper()
    if len(label) != 6 or label[4] != "Q":
        raise ValueError(f"expected YYYYQn, got {label!r}")
    return int(label[:4]), int(label[5])


def current_quarter(today: date | None = None) -> tuple[int, int]:
    today = today or date.today()
    return today.year, (today.month - 1) // 3 + 1


def previous_quarter(year: int, quarter: int) -> tuple[int, int]:
    if quarter == 1:
        return year - 1, 4
    return year, quarter - 1


# --- VA scoping ------------------------------------------------------------------------------

DEFAULT_STATES: tuple[str, ...] = ("VA",)
