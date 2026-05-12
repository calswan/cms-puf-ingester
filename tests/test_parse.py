"""Fixture-based parser unit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from cms_puf_ingester.parse import REGISTRY, parse_to_lazyframe

FIXTURES = Path(__file__).parent / "fixtures"


def test_plan_information_parses_known_columns() -> None:
    parser = REGISTRY["plan_information"]
    lf = parse_to_lazyframe(parser, FIXTURES / "plan_information.txt")
    df = lf.collect()
    assert df.height == 4
    assert list(df.columns) == list(parser.schema_columns)
    assert df["contract_id"].to_list() == ["H5521", "H5521", "H4513", "H1234"]
    assert df["offers_part_d"].to_list() == [1, 1, 1, 0]


def test_geographic_locator_parses() -> None:
    parser = REGISTRY["geographic_locator"]
    lf = parse_to_lazyframe(parser, FIXTURES / "geographic_locator.txt")
    df = lf.collect()
    assert df.height == 6
    assert set(df["state"].unique().to_list()) == {"VA", "MD", "NC"}


def test_geographic_locator_state_filter() -> None:
    """Mirrors the CLI's parse-time filter for the VA scope."""
    import polars as pl
    parser = REGISTRY["geographic_locator"]
    lf = parse_to_lazyframe(parser, FIXTURES / "geographic_locator.txt")
    lf = lf.filter(pl.col("state").is_in(["VA"]))
    df = lf.collect()
    assert df.height == 4
    assert (df["state"] == "VA").all()


def test_formulary_parses_and_coerces_types() -> None:
    parser = REGISTRY["basic_drugs_formulary"]
    lf = parse_to_lazyframe(parser, FIXTURES / "basic_drugs_formulary_file.txt")
    df = lf.collect()
    assert df.height == 4
    assert df["tier_level_value"].to_list() == [2, 3, 1, 4]
    assert df["quantity_limit_days"].to_list() == [None, 30, None, 30]


@pytest.mark.parametrize("canonical", list(REGISTRY.keys()))
def test_every_registry_entry_has_schema_columns(canonical: str) -> None:
    parser = REGISTRY[canonical]
    assert parser.schema_columns, f"{canonical} missing schema_columns"
    assert parser.table, f"{canonical} missing table"
