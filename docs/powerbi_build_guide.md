# Power BI build guide

The pipeline exports four Power BI-ready CSVs to `data/processed/`. This document is
the build spec: model, measures, and the three report pages.

Build it yourself rather than downloading a finished `.pbix`. The point of the
portfolio piece is that you can do it.

---

## 1. Load

Get Data > Text/CSV, four times:

| File | Table name | Rows |
|---|---|---|
| `fct_appointments.csv` | `fct_appointments` | 110,516 |
| `dim_patient.csv` | `dim_patient` | 62,296 |
| `dim_clinic.csv` | `dim_clinic` | 81 |
| `dim_date.csv` | `dim_date` | 41 |

In Power Query, before you click Close and Apply:

1. Set `date_key` and `scheduled_date` to **Date** type, not Date/Time.
2. Set `patient_id` and `appointment_id` to **Text**. They are identifiers, not numbers.
   If you leave them numeric, Power BI will helpfully offer to sum them.
3. Set `is_no_show`, `sms_received`, and the condition flags to **Whole Number**.
4. Rename the query steps to something readable. Interviewers open Power Query.

## 2. Model

Mark `dim_date` as a date table on `date_key` (Table tools > Mark as date table).

Relationships, all one-to-many, single direction, from dimension to fact:

```
dim_date[date_key]      1 --- *  fct_appointments[date_key]
dim_patient[patient_id] 1 --- *  fct_appointments[patient_id]
dim_clinic[clinic_key]  1 --- *  fct_appointments[clinic_key]
```

Hide every raw key column from report view. Hide the entire `fct_appointments` numeric
columns you have measures for, so users cannot drag a raw column onto a chart and get
an implicit sum that means nothing.

Create a dedicated measure table: Enter Data > table named `_Measures` with one dummy
column, then delete the column after the first measure lands there. Sort it to the top
with a leading underscore.

## 3. Measures

Paste these into the `_Measures` table.

### Core

```dax
Appointments = COUNTROWS( fct_appointments )

No Shows = SUM( fct_appointments[is_no_show] )

Attended = [Appointments] - [No Shows]

No Show Rate =
DIVIDE( [No Shows], [Appointments] )

Avg Lead Time =
AVERAGE( fct_appointments[lead_time_days] )
```

### Benchmarking

```dax
No Show Rate All Clinics =
CALCULATE( [No Show Rate], REMOVEFILTERS( dim_clinic ) )

Rate vs Benchmark =
[No Show Rate] - [No Show Rate All Clinics]

Share of All No Shows =
DIVIDE(
    [No Shows],
    CALCULATE( [No Shows], ALLSELECTED() )
)
```


### The SMS comparison, done correctly

This is the measure that carries the whole insight. It compares reminder against no
reminder **within the current lead-time filter context**, so the visual cannot show the
misleading unadjusted number.

```dax
Rate With SMS =
CALCULATE( [No Show Rate], fct_appointments[sms_received] = 1 )

Rate Without SMS =
CALCULATE( [No Show Rate], fct_appointments[sms_received] = 0 )

SMS Difference pp =
VAR WithSMS    = [Rate With SMS]
VAR WithoutSMS = [Rate Without SMS]
RETURN
IF(
    NOT ISBLANK( WithSMS ) && NOT ISBLANK( WithoutSMS ),
    WithSMS - WithoutSMS
)
```

Place `SMS Difference pp` in a matrix with `lead_time_band` on rows. Every row goes
negative. That single matrix is the finding.

### Cost and recovery, driven by what-if parameters

Create three what-if parameters (Modeling > New parameter > Numeric range):

| Parameter | Min | Max | Increment | Default |
|---|---|---|---|---|
| `Cost Per No Show` | 10 | 150 | 5 | 65 |
| `Reminder Effect pp` | 0 | 10 | 0.5 | 5 |
| `Call Cost` | 0.5 | 10 | 0.5 | 3.5 |

```dax
Annualisation Factor =
VAR DaysInWindow =
    DATEDIFF(
        MIN( dim_date[date_key] ),
        MAX( dim_date[date_key] ),
        DAY
    ) + 1
RETURN DIVIDE( 365, DaysInWindow )

Annual No Shows = [No Shows] * [Annualisation Factor]

Annual Cost of No Shows =
[Annual No Shows] * 'Cost Per No Show'[Cost Per No Show Value]

Clinical Hours Lost =
DIVIDE( [Annual No Shows] * 20, 60 )

Recoverable Appointments =
VAR Targeted = [Appointments] * [Annualisation Factor] * 0.20
RETURN Targeted * DIVIDE( 'Reminder Effect pp'[Reminder Effect pp Value], 100 )

Recovery Value =
[Recoverable Appointments] * 'Cost Per No Show'[Cost Per No Show Value]
```

### Formatting

Set the format string on the measure itself, never on the visual:

- `No Show Rate`, `Rate vs Benchmark`, `SMS Difference pp` → Percentage, 1 decimal
- `Annual Cost of No Shows`, `Recovery Value` → Currency, 0 decimals
- `Appointments`, `No Shows` → Whole number, thousands separator

---

## 4. Report pages

### Page 1: Executive summary

Answers "how big is this and is it getting worse".

```
+-----------------------------------------------------------+
| No-show rate | Missed appts | Annual cost | Hours lost     |  4 cards
+-----------------------------------------------------------+
| Weekly no-show rate                        | Rate by       |
| (line chart, dim_date[week_start])         | lead-time     |
|                                            | band (bar)    |
+-----------------------------------------------------------+
| Top 10 catchment areas by missed appointments (bar)        |
+-----------------------------------------------------------+
```

Slicers in a left rail: date range, lead-time band, age band.

Put a text box under the cards stating the observation window and that annual figures
are scaled from it. A reader who does not know that will misread every number on the page.

### Page 2: Drivers

Answers "why is this happening".

- Line chart: `No Show Rate` by `lead_time_days`, x-axis capped at 60.
- Matrix: rows `lead_time_band`, values `Rate Without SMS`, `Rate With SMS`,
  `SMS Difference pp`. Conditional formatting on the difference column: red for
  positive, green for negative.
- Bar chart: `No Show Rate` by patient history. Build the history bucket as a
  calculated column on the fact table:

```dax
Patient History =
SWITCH(
    TRUE(),
    fct_appointments[prior_appointments] = 0, "First ever booking",
    fct_appointments[prior_no_shows] = 0,     "Returning, clean record",
    fct_appointments[prior_no_shows] = 1,     "One previous miss",
    "Two or more misses"
)
```

- A text box carrying the caveat in words: assignment was not randomised, this is an
  association. Do not make the reader hunt for it in a footnote.

### Page 3: Intervention simulator

Answers "what should we do and what is it worth".

- The three what-if slicers down the left.
- Cards: `Recoverable Appointments`, `Recovery Value`, and a programme cost measure
  you write to match the option chosen.
- A matrix of the risk tiers (`q7_risk_concentration` logic) showing appointments,
  share of no-shows, and rate, so the reader can see why targeting the top tier works.

---

## 5. Publishing

Free path: File > Publish to Power BI service (free account is enough), then in the
service use **Publish to web (public)** and take the embed link. This is public, so
never do it with real patient data. Public open data only.

Put the link at the very top of your README. A dashboard nobody can open is a
screenshot with extra steps.

Add a two-minute screen recording walking through the three pages. Say the finding out
loud in the first ten seconds.

---

## 6. Common mistakes this spec avoids

| Mistake | Why it fails |
|---|---|
| Using implicit measures (dragging `is_no_show` and letting Power BI sum it) | Breaks the moment a filter changes, and interviewers spot it immediately |
| No date table | Time intelligence silently returns wrong results on days with no rows |
| Bidirectional relationships "to be safe" | Creates ambiguous filter paths and unpredictable totals |
| Formatting on the visual rather than the measure | Same measure shows differently on different pages |
| Showing the unadjusted SMS comparison without the stratified one | Presents a false conclusion confidently, which is worse than presenting nothing |
