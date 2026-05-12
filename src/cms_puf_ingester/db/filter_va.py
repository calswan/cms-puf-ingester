"""VA cascade: filter loaded staging rows down to plans that touch any VA county.

Strategy:
  1. After raw load, geographic_locator already only contains state='VA' rows (filtered at the
     parse step). The DISTINCT (contract_id, plan_id, segment_id) keys there define the VA
     plan set.
  2. Cascade-delete other tables to rows that reference a key in that set:
        - plan_information       by (contract_id, plan_id, segment_id)
        - beneficiary_cost       by (contract_id, plan_id, segment_id)
        - plan_premium           by (contract_id, plan_id, segment_id)
        - pharmacy_network       by contract_id OR state='VA'
  3. formulary / excluded_drugs are referenced by formulary_id, not by plan key. Use the set
     of formulary_ids appearing in the VA plan_information rows.
  4. ndc_to_rxcui is plan-agnostic — leave untouched.

Note: "VA-only" here means "plan appears in at least one VA county". Multi-state Regional PPOs
are kept; this is by design (medicare.gov treats them as available to VA residents).
"""

from __future__ import annotations

import sqlite3

from ..logging_setup import get_logger

log = get_logger(__name__)


def apply_va_cascade(conn: sqlite3.Connection, quarter: str, states: tuple[str, ...]) -> dict[str, int]:
    """Delete rows outside the state-scoped plan set. Returns rows deleted per table."""
    placeholders = ",".join("?" * len(states))
    deleted: dict[str, int] = {}

    # Build the VA plan key set in a temp table (faster than a correlated subquery on big tables).
    conn.execute("DROP TABLE IF EXISTS _scoped_plan_keys")
    conn.execute(
        f"""
        CREATE TEMP TABLE _scoped_plan_keys AS
        SELECT DISTINCT contract_id, plan_id, segment_id
        FROM geographic_locator
        WHERE quarter = ? AND state IN ({placeholders})
        """,
        (quarter, *states),
    )
    conn.execute(
        "CREATE INDEX _ix_scoped_plan_keys ON _scoped_plan_keys(contract_id, plan_id, segment_id)"
    )

    for table in ("plan_information", "beneficiary_cost", "plan_premium"):
        cur = conn.execute(
            f"""
            DELETE FROM {table}
            WHERE quarter = ?
              AND (contract_id, plan_id, segment_id) NOT IN
                  (SELECT contract_id, plan_id, segment_id FROM _scoped_plan_keys)
            """,
            (quarter,),
        )
        deleted[table] = cur.rowcount
        log.info("filter_va.delete", table=table, rows=cur.rowcount)

    cur = conn.execute(
        f"""
        DELETE FROM pharmacy_network
        WHERE quarter = ?
          AND contract_id NOT IN (SELECT DISTINCT contract_id FROM _scoped_plan_keys)
          AND state NOT IN ({placeholders})
        """,
        (quarter, *states),
    )
    deleted["pharmacy_network"] = cur.rowcount
    log.info("filter_va.delete", table="pharmacy_network", rows=cur.rowcount)

    # Cascade formulary by formulary_id seen in the scoped plans.
    conn.execute("DROP TABLE IF EXISTS _scoped_formulary_ids")
    conn.execute(
        """
        CREATE TEMP TABLE _scoped_formulary_ids AS
        SELECT DISTINCT pi.formulary_id
        FROM plan_information pi
        WHERE pi.quarter = ? AND pi.formulary_id IS NOT NULL
        """,
        (quarter,),
    )
    conn.execute(
        "CREATE INDEX _ix_scoped_formulary_ids ON _scoped_formulary_ids(formulary_id)"
    )
    for table in ("formulary", "excluded_drugs"):
        cur = conn.execute(
            f"""
            DELETE FROM {table}
            WHERE quarter = ?
              AND formulary_id NOT IN (SELECT formulary_id FROM _scoped_formulary_ids)
            """,
            (quarter,),
        )
        deleted[table] = cur.rowcount
        log.info("filter_va.delete", table=table, rows=cur.rowcount)

    conn.execute("DROP TABLE IF EXISTS _scoped_plan_keys")
    conn.execute("DROP TABLE IF EXISTS _scoped_formulary_ids")
    return deleted
