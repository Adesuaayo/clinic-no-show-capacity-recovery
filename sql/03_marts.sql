-- ============================================================
-- 03_marts.sql
-- Star schema for the BI layer.
-- Grain of the fact table: one row per appointment.
-- ============================================================

CREATE SCHEMA IF NOT EXISTS marts;

-- ------------------------------------------------------------
-- dim_date: a full calendar spine over the appointment window
-- (needed so Power BI time intelligence works on days with
--  zero appointments, e.g. Sundays)
-- ------------------------------------------------------------
DROP TABLE IF EXISTS marts.dim_date;

CREATE TABLE marts.dim_date AS
WITH bounds AS (
    SELECT MIN(appointment_date) AS d0, MAX(appointment_date) AS d1
    FROM stg.appointments
)
SELECT
    d                                   AS date_key,
    YEAR(d)                             AS year,
    MONTH(d)                            AS month_number,
    MONTHNAME(d)                        AS month_name,
    DATE_TRUNC('month', d)              AS month_start,
    DATE_TRUNC('week', d)               AS week_start,
    WEEKOFYEAR(d)                       AS week_of_year,
    ISODOW(d)                           AS day_of_week,
    DAYNAME(d)                          AS day_name,
    CASE WHEN ISODOW(d) IN (6,7) THEN 1 ELSE 0 END AS is_weekend
FROM bounds,
     UNNEST(GENERATE_SERIES(d0, d1, INTERVAL 1 DAY)) AS t(d);

-- ------------------------------------------------------------
-- dim_patient: one row per patient
-- ------------------------------------------------------------
DROP TABLE IF EXISTS marts.dim_patient;

CREATE TABLE marts.dim_patient AS
SELECT
    patient_id,
    ANY_VALUE(gender)                       AS gender,
    MAX(age)                                AS age_latest,
    MAX(welfare_enrolled)                   AS welfare_enrolled,
    MAX(hypertension)                       AS hypertension,
    MAX(diabetes)                           AS diabetes,
    MAX(alcoholism)                         AS alcoholism,
    MAX(has_handicap)                       AS has_handicap,
    COUNT(*)                                AS total_appointments,
    SUM(is_no_show)                         AS total_no_shows,
    ROUND(SUM(is_no_show) * 1.0 / COUNT(*), 4) AS no_show_rate
FROM stg.appointments
GROUP BY patient_id;

-- ------------------------------------------------------------
-- dim_clinic: the dataset has no clinic ID, so neighbourhood is
-- used as the catchment/site proxy. This is a stated limitation,
-- not a hidden assumption.
-- ------------------------------------------------------------
DROP TABLE IF EXISTS marts.dim_clinic;

CREATE TABLE marts.dim_clinic AS
SELECT
    neighbourhood                                   AS clinic_key,
    COUNT(*)                                        AS appointment_volume,
    ROUND(AVG(is_no_show), 4)                       AS no_show_rate,
    COUNT(DISTINCT patient_id)                      AS distinct_patients
FROM stg.appointments
GROUP BY neighbourhood;

-- ------------------------------------------------------------
-- fct_appointments: the analysis fact table
-- ------------------------------------------------------------
DROP TABLE IF EXISTS marts.fct_appointments;

CREATE TABLE marts.fct_appointments AS
SELECT
    appointment_id,
    patient_id,
    neighbourhood            AS clinic_key,
    appointment_date         AS date_key,
    scheduled_date,
    scheduled_at,

    -- measures
    1                        AS appointment_count,
    is_no_show,
    lead_time_days,

    -- attributes kept on the fact for slicing convenience
    lead_time_band,
    age,
    age_band,
    gender,
    sms_received,
    welfare_enrolled,
    hypertension,
    diabetes,
    alcoholism,
    handicap_level,
    has_handicap,
    chronic_condition_count,
    prior_appointments,
    prior_no_shows,
    has_prior_no_show,
    is_repeat_patient,
    appointment_dow,
    appointment_dow_name
FROM stg.appointments;
