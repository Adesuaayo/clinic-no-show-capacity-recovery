-- ============================================================
-- 02_staging.sql
-- Cast types, fix source misspellings, derive analysis fields.
-- Rows that fail validation are NOT silently dropped: they are
-- routed to stg.appointment_rejects with a stated reason so the
-- exclusion count can be audited.
-- ============================================================

CREATE SCHEMA IF NOT EXISTS stg;

-- ------------------------------------------------------------
-- Typed and renamed, one row per appointment
-- ------------------------------------------------------------
DROP TABLE IF EXISTS stg.appointments_typed;

CREATE TABLE stg.appointments_typed AS
SELECT
    CAST(AppointmentID AS BIGINT)                       AS appointment_id,
    CAST(CAST(PatientId AS DOUBLE) AS BIGINT)           AS patient_id,
    Gender                                              AS gender,

    -- ScheduledDay carries a real timestamp; AppointmentDay is
    -- midnight-truncated. Keep both grains explicitly.
    CAST(ScheduledDay   AS TIMESTAMP)                   AS scheduled_at,
    CAST(CAST(ScheduledDay AS TIMESTAMP) AS DATE)       AS scheduled_date,
    CAST(CAST(AppointmentDay AS TIMESTAMP) AS DATE)     AS appointment_date,

    CAST(Age AS INTEGER)                                AS age,
    Neighbourhood                                       AS neighbourhood,

    CAST(Scholarship  AS INTEGER)                       AS welfare_enrolled,
    CAST(Hipertension AS INTEGER)                       AS hypertension,   -- source misspelling corrected
    CAST(Diabetes     AS INTEGER)                       AS diabetes,
    CAST(Alcoholism   AS INTEGER)                       AS alcoholism,
    CAST(Handcap      AS INTEGER)                       AS handicap_level, -- source misspelling corrected
    CAST(SMS_received AS INTEGER)                       AS sms_received,

    CASE WHEN "No-show" = 'Yes' THEN 1 ELSE 0 END       AS is_no_show,

    DATE_DIFF('day',
        CAST(CAST(ScheduledDay AS TIMESTAMP) AS DATE),
        CAST(CAST(AppointmentDay AS TIMESTAMP) AS DATE)
    )                                                   AS lead_time_days
FROM raw.appointments;

-- ------------------------------------------------------------
-- Rejects: booked after the appointment happened, or impossible age
-- ------------------------------------------------------------
DROP TABLE IF EXISTS stg.appointment_rejects;

CREATE TABLE stg.appointment_rejects AS
SELECT *,
       CASE
           WHEN lead_time_days < 0 THEN 'negative_lead_time'
           WHEN age < 0            THEN 'negative_age'
           WHEN age > 110          THEN 'implausible_age'
       END AS reject_reason
FROM stg.appointments_typed
WHERE lead_time_days < 0
   OR age < 0
   OR age > 110;

-- ------------------------------------------------------------
-- Clean staging model with patient history via window functions
-- ------------------------------------------------------------
DROP TABLE IF EXISTS stg.appointments;

CREATE TABLE stg.appointments AS
WITH valid AS (
    SELECT t.*
    FROM stg.appointments_typed t
    LEFT JOIN stg.appointment_rejects r USING (appointment_id)
    WHERE r.appointment_id IS NULL
),
with_history AS (
    SELECT
        *,
        -- Appointments this patient booked BEFORE this one.
        -- Ordered by booking time, not appointment date, so the
        -- feature only uses information available at booking.
        COUNT(*) OVER (
            PARTITION BY patient_id
            ORDER BY scheduled_at, appointment_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
        ) AS prior_appointments,

        SUM(is_no_show) OVER (
            PARTITION BY patient_id
            ORDER BY scheduled_at, appointment_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
        ) AS prior_no_shows,

        ROW_NUMBER() OVER (
            PARTITION BY patient_id
            ORDER BY scheduled_at, appointment_id
        ) AS patient_visit_seq
    FROM valid
)
SELECT
    appointment_id,
    patient_id,
    gender,
    scheduled_at,
    scheduled_date,
    appointment_date,
    age,
    neighbourhood,
    welfare_enrolled,
    hypertension,
    diabetes,
    alcoholism,
    handicap_level,
    sms_received,
    is_no_show,
    lead_time_days,

    COALESCE(prior_appointments, 0)                     AS prior_appointments,
    COALESCE(prior_no_shows, 0)                         AS prior_no_shows,
    patient_visit_seq,
    CASE WHEN patient_visit_seq > 1 THEN 1 ELSE 0 END   AS is_repeat_patient,
    CASE WHEN COALESCE(prior_no_shows,0) > 0 THEN 1 ELSE 0 END AS has_prior_no_show,

    -- Derived calendar and banding fields
    DAYNAME(appointment_date)                           AS appointment_dow_name,
    ISODOW(appointment_date)                            AS appointment_dow,
    DATE_TRUNC('week', appointment_date)                AS appointment_week,
    DATE_TRUNC('month', appointment_date)               AS appointment_month,

    CASE
        WHEN age <  1  THEN '00 Infant'
        WHEN age < 13  THEN '01-12 Child'
        WHEN age < 18  THEN '13-17 Teen'
        WHEN age < 30  THEN '18-29'
        WHEN age < 45  THEN '30-44'
        WHEN age < 60  THEN '45-59'
        WHEN age < 75  THEN '60-74'
        ELSE                '75+'
    END                                                 AS age_band,

    CASE
        WHEN lead_time_days = 0                         THEN '0 Same day'
        WHEN lead_time_days BETWEEN 1 AND 2             THEN '1-2 days'
        WHEN lead_time_days BETWEEN 3 AND 7             THEN '3-7 days'
        WHEN lead_time_days BETWEEN 8 AND 14            THEN '8-14 days'
        WHEN lead_time_days BETWEEN 15 AND 30           THEN '15-30 days'
        ELSE                                                 '31+ days'
    END                                                 AS lead_time_band,

    CASE WHEN handicap_level > 0 THEN 1 ELSE 0 END      AS has_handicap,
    (hypertension + diabetes + alcoholism)              AS chronic_condition_count
FROM with_history;
