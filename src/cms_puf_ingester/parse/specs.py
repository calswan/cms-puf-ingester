"""Per-PUF PufParser definitions.

NOTE on column names: these reflect the historical CMS Plan Finder PUF data dictionary. CMS
occasionally renames or adds columns between quarters. parse_to_lazyframe logs unknown columns
at WARN and fills missing ones with NULL, so a drift won't break the load — it just shows up
in the warning stream. Update the maps below when CMS changes things.
"""

from __future__ import annotations

import polars as pl

from .base import PufParser

# -------------------------------------------------------------------------------------------
# plan_information.txt
# -------------------------------------------------------------------------------------------
PLAN_INFORMATION = PufParser(
    canonical_name="plan_information",
    table="plan_information",
    column_map={
        "CONTRACT_ID":                "contract_id",
        "PLAN_ID":                    "plan_id",
        "SEGMENT_ID":                 "segment_id",
        "FORMULARY_ID":               "formulary_id",
        "PLAN_NAME":                  "plan_name",
        "MARKETING_NAME":             "organization_marketing_name",
        "PLAN_TYPE":                  "plan_type",
        "SNP":                        "snp_indicator",
        "SNP_TYPE":                   "snp_type",
        "OFFERS_PART_D":              "offers_part_d",
    },
    dtype_overrides={
        "offers_part_d": pl.Int64,
    },
    schema_columns=(
        "contract_id", "plan_id", "segment_id", "formulary_id", "plan_name",
        "organization_marketing_name", "plan_type", "snp_indicator", "snp_type",
        "offers_part_d",
    ),
)

# -------------------------------------------------------------------------------------------
# geographic_locator.txt
# -------------------------------------------------------------------------------------------
GEOGRAPHIC_LOCATOR = PufParser(
    canonical_name="geographic_locator",
    table="geographic_locator",
    column_map={
        "CONTRACT_ID":  "contract_id",
        "PLAN_ID":      "plan_id",
        "SEGMENT_ID":   "segment_id",
        "STATE":        "state",
        "COUNTY_CODE":  "county_code",
        "COUNTY_NAME":  "county_name",
        "REGION_CODE":  "region_code",
    },
    schema_columns=(
        "contract_id", "plan_id", "segment_id", "state",
        "county_code", "county_name", "region_code",
    ),
)

# -------------------------------------------------------------------------------------------
# basic_drugs_formulary_file.txt
# -------------------------------------------------------------------------------------------
BASIC_DRUGS_FORMULARY = PufParser(
    canonical_name="basic_drugs_formulary",
    table="formulary",
    column_map={
        "FORMULARY_ID":             "formulary_id",
        "FORMULARY_VERSION":        "formulary_version",
        "CONTRACT_YEAR":            "contract_year",
        "RXCUI":                    "rxcui",
        "NDC":                      "ndc",
        "TIER_LEVEL_VALUE":         "tier_level_value",
        "PRIOR_AUTHORIZATION_YN":   "prior_authorization_yn",
        "STEP_THERAPY_YN":          "step_therapy_yn",
        "QUANTITY_LIMIT_YN":        "quantity_limit_yn",
        "QUANTITY_LIMIT_AMOUNT":    "quantity_limit_amount",
        "QUANTITY_LIMIT_DAYS":      "quantity_limit_days",
    },
    dtype_overrides={
        "tier_level_value":      pl.Int64,
        "quantity_limit_amount": pl.Float64,
        "quantity_limit_days":   pl.Int64,
    },
    schema_columns=(
        "formulary_id", "formulary_version", "contract_year", "rxcui", "ndc",
        "tier_level_value", "prior_authorization_yn", "step_therapy_yn",
        "quantity_limit_yn", "quantity_limit_amount", "quantity_limit_days",
    ),
)

# -------------------------------------------------------------------------------------------
# excluded_drugs_formulary_file.txt
# -------------------------------------------------------------------------------------------
EXCLUDED_DRUGS = PufParser(
    canonical_name="excluded_drugs_formulary",
    table="excluded_drugs",
    column_map={
        "FORMULARY_ID": "formulary_id",
        "RXCUI":        "rxcui",
        "NDC":          "ndc",
    },
    schema_columns=("formulary_id", "rxcui", "ndc"),
)

# -------------------------------------------------------------------------------------------
# beneficiary_cost.txt
# -------------------------------------------------------------------------------------------
BENEFICIARY_COST = PufParser(
    canonical_name="beneficiary_cost",
    table="beneficiary_cost",
    column_map={
        "CONTRACT_ID":            "contract_id",
        "PLAN_ID":                "plan_id",
        "SEGMENT_ID":             "segment_id",
        "COVERAGE_LEVEL":         "coverage_level",
        "TIER":                   "tier",
        "DAYS_SUPPLY":            "days_supply",
        "COST_TYPE_PREF":         "cost_type_pref",
        "COST_AMT_PREF":          "cost_amt_pref",
        "COST_TYPE_NONPREF":      "cost_type_nonpref",
        "COST_AMT_NONPREF":       "cost_amt_nonpref",
        "COST_TYPE_MAIL_PREF":    "cost_type_mail_pref",
        "COST_AMT_MAIL_PREF":     "cost_amt_mail_pref",
    },
    dtype_overrides={
        "tier":               pl.Int64,
        "days_supply":        pl.Int64,
        "cost_amt_pref":      pl.Float64,
        "cost_amt_nonpref":   pl.Float64,
        "cost_amt_mail_pref": pl.Float64,
    },
    schema_columns=(
        "contract_id", "plan_id", "segment_id", "coverage_level", "tier", "days_supply",
        "cost_type_pref", "cost_amt_pref", "cost_type_nonpref", "cost_amt_nonpref",
        "cost_type_mail_pref", "cost_amt_mail_pref",
    ),
)

# -------------------------------------------------------------------------------------------
# pharmacy_network.txt / pharmacy.txt
# -------------------------------------------------------------------------------------------
PHARMACY_NETWORK = PufParser(
    canonical_name="pharmacy_network",
    table="pharmacy_network",
    column_map={
        "CONTRACT_ID":       "contract_id",
        "PHARMACY_NUMBER":   "pharmacy_number",
        "STATE":             "state",
        "PREFERRED_STATUS":  "preferred_status",
        "MAIL_ORDER_YN":     "mail_order_yn",
        "RETAIL_YN":         "retail_yn",
        "LTC_YN":            "ltc_yn",
    },
    schema_columns=(
        "contract_id", "pharmacy_number", "state", "preferred_status",
        "mail_order_yn", "retail_yn", "ltc_yn",
    ),
)

# -------------------------------------------------------------------------------------------
# ndc_to_rxcui.txt
# -------------------------------------------------------------------------------------------
NDC_TO_RXCUI = PufParser(
    canonical_name="ndc_to_rxcui",
    table="ndc_to_rxcui",
    column_map={
        "NDC":   "ndc",
        "RXCUI": "rxcui",
    },
    schema_columns=("ndc", "rxcui"),
)

# -------------------------------------------------------------------------------------------
# plan_premium.txt
# -------------------------------------------------------------------------------------------
PLAN_PREMIUM = PufParser(
    canonical_name="plan_premium",
    table="plan_premium",
    column_map={
        "CONTRACT_ID":     "contract_id",
        "PLAN_ID":         "plan_id",
        "SEGMENT_ID":      "segment_id",
        "REGION_CODE":     "region_code",
        "PREMIUM_AMOUNT":  "premium_amount",
    },
    dtype_overrides={"premium_amount": pl.Float64},
    schema_columns=(
        "contract_id", "plan_id", "segment_id", "region_code", "premium_amount",
    ),
)


# --- Registry (parse order matters for VA cascade) -----------------------------------------
REGISTRY: dict[str, PufParser] = {
    p.canonical_name: p for p in (
        GEOGRAPHIC_LOCATOR,
        PLAN_INFORMATION,
        PHARMACY_NETWORK,
        BENEFICIARY_COST,
        BASIC_DRUGS_FORMULARY,
        EXCLUDED_DRUGS,
        NDC_TO_RXCUI,
        PLAN_PREMIUM,
    )
}
