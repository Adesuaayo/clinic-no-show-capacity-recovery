-- ============================================================
-- 04_analysis.sql
-- One named query per business question. Each is exported to
-- outputs/tables/ by python/03_run_analysis.py.
-- ============================================================

-- Q0: headline ---------------------------------------------------
-- name: q0_headline
SELECT
    COUNT(*)                                        AS appointments,
    COUNT(DISTINCT patient_id)                      AS patients,
    SUM(is_no_show)                                 AS no_shows,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct,
    MIN(date_key)                                   AS first_appointment,
    MAX(date_key)                                   AS last_appointment
FROM marts.fct_appointments;

-- Q1a: no-show rate by lead time band ----------------------------
-- name: q1_by_lead_time_band
SELECT
    lead_time_band,
    COUNT(*)                                        AS appointments,
    SUM(is_no_show)                                 AS no_shows,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct,
    ROUND(SUM(is_no_show) * 100.0
          / SUM(SUM(is_no_show)) OVER (), 2)        AS pct_of_all_no_shows
FROM marts.fct_appointments
GROUP BY lead_time_band
ORDER BY MIN(lead_time_days);

-- Q1b: the decay curve, day by day -------------------------------
-- name: q1_lead_time_curve
SELECT
    lead_time_days,
    COUNT(*)                                        AS appointments,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct
FROM marts.fct_appointments
WHERE lead_time_days <= 60
GROUP BY lead_time_days
HAVING COUNT(*) >= 100
ORDER BY lead_time_days;

-- Q2: day of week ------------------------------------------------
-- name: q2_by_day_of_week
SELECT
    appointment_dow,
    appointment_dow_name,
    COUNT(*)                                        AS appointments,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct,
    ROUND(AVG(lead_time_days), 1)                   AS avg_lead_time_days
FROM marts.fct_appointments
GROUP BY appointment_dow, appointment_dow_name
ORDER BY appointment_dow;

-- Q3: age band ---------------------------------------------------
-- name: q3_by_age_band
SELECT
    age_band,
    COUNT(*)                                        AS appointments,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct
FROM marts.fct_appointments
GROUP BY age_band
ORDER BY age_band;

-- Q4: THE SMS CONFOUND -------------------------------------------
-- Naive view: SMS recipients no-show MORE. This is the trap.
-- name: q4a_sms_naive
SELECT
    sms_received,
    COUNT(*)                                        AS appointments,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct,
    ROUND(AVG(lead_time_days), 1)                   AS avg_lead_time_days
FROM marts.fct_appointments
GROUP BY sms_received
ORDER BY sms_received;

-- Why: SMS is essentially never sent on short-notice bookings.
-- name: q4b_sms_assignment
SELECT
    lead_time_band,
    COUNT(*)                                        AS appointments,
    SUM(sms_received)                               AS sms_sent,
    ROUND(AVG(sms_received) * 100, 2)               AS pct_receiving_sms
FROM marts.fct_appointments
GROUP BY lead_time_band
ORDER BY MIN(lead_time_days);

-- Stratified view: compare like with like.
-- name: q4c_sms_stratified
SELECT
    lead_time_band,
    SUM(CASE WHEN sms_received = 0 THEN 1 ELSE 0 END)   AS n_no_sms,
    SUM(CASE WHEN sms_received = 1 THEN 1 ELSE 0 END)   AS n_sms,
    ROUND(AVG(CASE WHEN sms_received = 0 THEN is_no_show END) * 100, 2) AS rate_no_sms_pct,
    ROUND(AVG(CASE WHEN sms_received = 1 THEN is_no_show END) * 100, 2) AS rate_sms_pct,
    ROUND((AVG(CASE WHEN sms_received = 1 THEN is_no_show END)
         - AVG(CASE WHEN sms_received = 0 THEN is_no_show END)) * 100, 2) AS diff_pp
FROM marts.fct_appointments
GROUP BY lead_time_band
HAVING SUM(CASE WHEN sms_received = 1 THEN 1 ELSE 0 END) >= 100
   AND SUM(CASE WHEN sms_received = 0 THEN 1 ELSE 0 END) >= 100
ORDER BY MIN(lead_time_days);

-- Q5: prior behaviour is the strongest single signal -------------
-- name: q5_prior_history
SELECT
    CASE
        WHEN prior_appointments = 0 THEN 'First ever booking'
        WHEN prior_no_shows = 0     THEN 'Returning, no prior no-show'
        WHEN prior_no_shows = 1     THEN 'Returning, 1 prior no-show'
        ELSE                             'Returning, 2+ prior no-shows'
    END                                             AS patient_history,
    COUNT(*)                                        AS appointments,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct
FROM marts.fct_appointments
GROUP BY 1
ORDER BY 3;

-- Q6: clinic (neighbourhood) league table ------------------------
-- name: q6_clinic_league_table
SELECT
    clinic_key,
    COUNT(*)                                        AS appointments,
    SUM(is_no_show)                                 AS no_shows,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct,
    ROUND(AVG(lead_time_days), 1)                   AS avg_lead_time_days,
    RANK() OVER (ORDER BY AVG(is_no_show) DESC)     AS rank_by_rate,
    RANK() OVER (ORDER BY SUM(is_no_show) DESC)     AS rank_by_volume_lost
FROM marts.fct_appointments
GROUP BY clinic_key
HAVING COUNT(*) >= 200
ORDER BY no_shows DESC;

-- Q7: concentration. What share of no-shows comes from the
-- riskiest slice, defined only on information known at booking?
-- name: q7_risk_concentration
WITH scored AS (
    SELECT
        appointment_id,
        is_no_show,
        CASE
            WHEN has_prior_no_show = 1 AND lead_time_days >= 8  THEN 'Tier 1 high'
            WHEN has_prior_no_show = 1                          THEN 'Tier 2'
            WHEN lead_time_days >= 15                           THEN 'Tier 2'
            WHEN lead_time_days >= 3                            THEN 'Tier 3'
            ELSE                                                     'Tier 4 low'
        END AS risk_tier
    FROM marts.fct_appointments
)
SELECT
    risk_tier,
    COUNT(*)                                        AS appointments,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct_of_appointments,
    SUM(is_no_show)                                 AS no_shows,
    ROUND(SUM(is_no_show) * 100.0
          / SUM(SUM(is_no_show)) OVER (), 1)        AS pct_of_no_shows,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct
FROM scored
GROUP BY risk_tier
ORDER BY risk_tier;

-- Q8: weekly trend for the dashboard -----------------------------
-- name: q8_weekly_trend
SELECT
    DATE_TRUNC('week', date_key)                    AS week_start,
    COUNT(*)                                        AS appointments,
    SUM(is_no_show)                                 AS no_shows,
    ROUND(AVG(is_no_show) * 100, 2)                 AS no_show_rate_pct
FROM marts.fct_appointments
GROUP BY 1
ORDER BY 1;
