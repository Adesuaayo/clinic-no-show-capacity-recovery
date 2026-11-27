-- ============================================================
-- 01_load_raw.sql
-- Load the source CSV exactly as delivered. No cleaning here.
-- This table is the audit trail: every later transformation
-- must be reproducible from this starting point.
-- ============================================================

CREATE SCHEMA IF NOT EXISTS raw;

DROP TABLE IF EXISTS raw.appointments;

CREATE TABLE raw.appointments AS
SELECT *
FROM read_csv_auto(
    'data/raw/KaggleV2-May-2016.csv',
    header = true,
    all_varchar = true          -- keep everything as text so nothing is
);                              -- silently coerced or lost on load

-- Source column names are misspelled in the original file
-- (Hipertension, Handcap). They are preserved here on purpose.
-- They get corrected in the staging layer, not before.
