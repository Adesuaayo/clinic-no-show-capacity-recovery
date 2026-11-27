# Data quality report

Source file: `data/raw/KaggleV2-May-2016.csv`
MD5: `cc55525de6e2b615aeba50095e8aaa95`
Rows on load: 110,527 (plus header)
Date accessed: see `docs/data_sources.md`

Every check below is executed by `sql/02_staging.sql` and re-verified by the row
reconciliation assertion in `python/01_build_warehouse.py`. If that assertion fails,
the build stops.

---

## 1. Structural checks

| Check | Result | Action |
|---|---|---|
| Duplicate `AppointmentID` | 0 | None needed |
| Null values, any column | 0 | None needed |
| Row count matches source | 110,527 | None needed |
| Distinct patients | 62,299 | Confirms the file is appointment-grain, not patient-grain |

The file is clean at a structural level. That is unusual and it is worth saying out
loud, because it means every remaining issue is a semantic one.

## 2. Field-level issues found

### 2.1 Column names are misspelled in the source
`Hipertension` and `Handcap` are misspelled in the original file. They are preserved
exactly in the `raw` schema and corrected to `hypertension` and `handicap_level` in
`stg`. The raw layer is never edited, so the correction is auditable.

### 2.2 `AppointmentDay` has no time component
`ScheduledDay` is a full timestamp. `AppointmentDay` is always midnight. This means
**appointment time of day cannot be analysed**, and any claim about morning versus
afternoon attendance would be fabricated. Lead time is therefore computed on dates,
not timestamps.

### 2.3 `PatientId` is stored in scientific notation
Read as a float, large patient IDs lose precision and can collide. The load casts
through `DOUBLE` to `BIGINT` explicitly rather than letting the CSV reader infer.
After casting, 62,299 distinct patients, consistent with the published description of
the dataset.

### 2.4 `Handcap` is not a flag
Values run 0 to 4, so it is an ordinal count of disabilities, not a yes/no field.
Many published analyses of this dataset treat it as boolean. This project keeps the
ordinal value and derives a separate `has_handicap` flag, and uses the flag in models
because categories 2 to 4 have small counts.

### 2.5 `Scholarship` is a welfare programme flag
It refers to Bolsa Familia enrolment, not education. Renamed to `welfare_enrolled`
to stop the obvious misreading.

### 2.6 `No-show` reads backwards
`Yes` means the patient did **not** attend. Converted to an explicit `is_no_show`
integer so no downstream reader has to remember which way round it runs.

## 3. Rows excluded

| Reason | Rows | Rationale |
|---|---|---|
| `negative_lead_time` | 5 | Appointment date precedes booking date. Impossible; data entry error. |
| `negative_age` | 1 | Age of -1. |
| `implausible_age` | 5 | Age above 110. Retained as a separate reason so the threshold is visible and arguable. |
| **Total excluded** | **11** | 0.01% of the file |

Excluded rows are written to `stg.appointment_rejects` with their reason, not deleted.
Row reconciliation is asserted at build time:

```
raw 110,527 = rejected 11 + clean 110,516
```

## 4. Coverage and representativeness limits

- **Observation window is 41 days** (2016-04-29 to 2016-06-08). Any annual figure in
  this project is the window scaled by 365/41. Seasonality is invisible in a
  six-week window, so the annualisation could be materially wrong in either
  direction. This is the largest single weakness in the cost model.
- **Scheduling dates run from 2015-11-10**, so some appointments were booked long
  before the window opened. Lead time is measured correctly, but the long-lead
  appointments in the window are a non-random slice of all long-lead bookings.
- **Saturday has 39 appointments and Sunday has none.** Saturday is reported for
  completeness but no conclusion is drawn from it.
- **No clinic identifier exists.** Neighbourhood is the patient's catchment area, not
  the site they attended. Every "clinic" figure in this project is really a catchment
  figure and is labelled that way.
- **No financial fields exist.** Not one. Every currency figure in this project is an
  assumption supplied by the analyst and marked as such.
- **No appointment type or specialty.** A dermatology follow-up and an oncology
  appointment are indistinguishable here, though they clearly differ in both no-show
  behaviour and cost.

## 5. Leakage controls

`prior_appointments` and `prior_no_shows` are computed with a window function ordered
by **booking timestamp**, framed `ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING`.
The current row is excluded, so a patient's history never contains the outcome being
predicted.

Ordering by appointment date instead of booking time would have leaked, because a
patient can book appointment B before attending appointment A. That would let the
model see an outcome that had not happened yet at the moment of scoring.

The risk model in `python/02_statistics.py` is fitted on a 70% train split and every
reported metric comes from the untouched 30% test split. No resampling is applied, so
there is no possibility of synthetic test rows.
