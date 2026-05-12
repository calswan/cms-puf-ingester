-- CMS PUF SQLite schema. Every table carries `quarter` so multiple quarters coexist.
-- Bulk-load PRAGMAs (set at connection open in migrations.py):
--   journal_mode=WAL, synchronous=NORMAL, cache_size=-200000

CREATE TABLE IF NOT EXISTS ingest_metadata (
    quarter         TEXT PRIMARY KEY,
    source_url      TEXT,
    downloaded_at   TEXT,
    file_sha256     TEXT,
    row_counts_json TEXT,
    parser_version  TEXT,
    completed_at    TEXT
);

CREATE TABLE IF NOT EXISTS plan_information (
    quarter                     TEXT NOT NULL,
    contract_id                 TEXT NOT NULL,
    plan_id                     TEXT NOT NULL,
    segment_id                  TEXT NOT NULL,
    formulary_id                TEXT,
    plan_name                   TEXT,
    organization_marketing_name TEXT,
    plan_type                   TEXT,
    snp_indicator               TEXT,
    snp_type                    TEXT,
    offers_part_d               INTEGER,
    plan_id_composite           TEXT GENERATED ALWAYS AS
        (contract_id || '-' || plan_id || '-' || segment_id) VIRTUAL,
    PRIMARY KEY (quarter, contract_id, plan_id, segment_id)
);
CREATE INDEX IF NOT EXISTS ix_plan_info_composite ON plan_information(quarter, plan_id_composite);
CREATE INDEX IF NOT EXISTS ix_plan_info_type      ON plan_information(quarter, plan_type);
CREATE INDEX IF NOT EXISTS ix_plan_info_formulary ON plan_information(quarter, formulary_id);

CREATE TABLE IF NOT EXISTS geographic_locator (
    quarter      TEXT NOT NULL,
    contract_id  TEXT NOT NULL,
    plan_id      TEXT NOT NULL,
    segment_id   TEXT NOT NULL,
    state        TEXT NOT NULL,
    county_code  TEXT NOT NULL,
    county_name  TEXT,
    region_code  TEXT,
    PRIMARY KEY (quarter, contract_id, plan_id, segment_id, county_code)
);
CREATE INDEX IF NOT EXISTS ix_geo_state ON geographic_locator(quarter, state);

CREATE TABLE IF NOT EXISTS formulary (
    quarter                  TEXT NOT NULL,
    formulary_id             TEXT NOT NULL,
    formulary_version        TEXT,
    contract_year            TEXT,
    rxcui                    TEXT NOT NULL,
    ndc                      TEXT,
    tier_level_value         INTEGER,
    prior_authorization_yn   TEXT,
    step_therapy_yn          TEXT,
    quantity_limit_yn        TEXT,
    quantity_limit_amount    REAL,
    quantity_limit_days      INTEGER,
    PRIMARY KEY (quarter, formulary_id, rxcui)
);
CREATE INDEX IF NOT EXISTS ix_formulary_rxcui ON formulary(quarter, rxcui);
CREATE INDEX IF NOT EXISTS ix_formulary_tier  ON formulary(quarter, formulary_id, tier_level_value);

CREATE TABLE IF NOT EXISTS excluded_drugs (
    quarter      TEXT NOT NULL,
    formulary_id TEXT NOT NULL,
    rxcui        TEXT NOT NULL,
    ndc          TEXT,
    PRIMARY KEY (quarter, formulary_id, rxcui)
);

CREATE TABLE IF NOT EXISTS beneficiary_cost (
    quarter             TEXT NOT NULL,
    contract_id         TEXT NOT NULL,
    plan_id             TEXT NOT NULL,
    segment_id          TEXT NOT NULL,
    coverage_level      TEXT NOT NULL,     -- e.g. 'PRE_ICL', 'POST_ICL', 'CATASTROPHIC'
    tier                INTEGER NOT NULL,
    days_supply         INTEGER NOT NULL,  -- 30, 60, 90
    cost_type_pref      TEXT,              -- 'COPAY' or 'COINSURANCE'
    cost_amt_pref       REAL,
    cost_type_nonpref   TEXT,
    cost_amt_nonpref    REAL,
    cost_type_mail_pref TEXT,
    cost_amt_mail_pref  REAL,
    PRIMARY KEY (quarter, contract_id, plan_id, segment_id, coverage_level, tier, days_supply)
);
CREATE INDEX IF NOT EXISTS ix_bencost_plan ON beneficiary_cost(quarter, contract_id, plan_id, segment_id);

CREATE TABLE IF NOT EXISTS pharmacy_network (
    quarter           TEXT NOT NULL,
    contract_id       TEXT NOT NULL,
    pharmacy_number   TEXT NOT NULL,
    state             TEXT,
    preferred_status  TEXT,    -- 'P' / 'S' / 'M' etc.
    mail_order_yn     TEXT,
    retail_yn         TEXT,
    ltc_yn            TEXT,
    PRIMARY KEY (quarter, contract_id, pharmacy_number)
);
CREATE INDEX IF NOT EXISTS ix_pharmacy_state ON pharmacy_network(quarter, state);

CREATE TABLE IF NOT EXISTS ndc_to_rxcui (
    quarter TEXT NOT NULL,
    ndc     TEXT NOT NULL,
    rxcui   TEXT NOT NULL,
    PRIMARY KEY (quarter, ndc)
);
CREATE INDEX IF NOT EXISTS ix_ndc_rxcui ON ndc_to_rxcui(quarter, rxcui);

CREATE TABLE IF NOT EXISTS plan_premium (
    quarter         TEXT NOT NULL,
    contract_id     TEXT NOT NULL,
    plan_id         TEXT NOT NULL,
    segment_id      TEXT NOT NULL,
    region_code     TEXT NOT NULL,
    premium_amount  REAL,
    PRIMARY KEY (quarter, contract_id, plan_id, segment_id, region_code)
);
