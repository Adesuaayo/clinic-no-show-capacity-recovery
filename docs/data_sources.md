# Data sources

## Primary dataset

**Medical Appointment No Shows**
Municipal health system of Vitoria, Espirito Santo, Brazil.
110,527 appointment records, scheduled 10 Nov 2015 to 8 Jun 2016, attended 29 Apr 2016
to 8 Jun 2016.

- Canonical home: Kaggle, "Medical Appointment No Shows" (`joniarroba/noshowappointments`),
  file `KaggleV2-May-2016.csv`.
- File used here: `data/raw/KaggleV2-May-2016.csv`
- Size: 10,739,535 bytes
- MD5: `cc55525de6e2b615aeba50095e8aaa95`
- Licence: CC BY-NC-SA 4.0 as published on Kaggle. Non-commercial use, attribution
  required, share-alike. This project is non-commercial portfolio work and attributes
  the source here and in the README.

### Fields as delivered

| Column | Meaning | Notes |
|---|---|---|
| `PatientId` | Patient identifier | Float in source, cast to integer |
| `AppointmentID` | Appointment identifier | Unique, no duplicates |
| `Gender` | F or M | |
| `ScheduledDay` | When the appointment was booked | Full timestamp |
| `AppointmentDay` | When the appointment was for | Date only, always midnight |
| `Age` | Patient age in years | Contains one -1 and five values above 110 |
| `Neighbourhood` | Patient catchment area | 81 distinct values. Not a clinic ID |
| `Scholarship` | Bolsa Familia welfare enrolment | Not education. Commonly misread |
| `Hipertension` | Hypertension flag | Misspelled in source |
| `Diabetes` | Diabetes flag | |
| `Alcoholism` | Alcoholism flag | |
| `Handcap` | Number of disabilities, 0 to 4 | Misspelled in source. Not a boolean |
| `SMS_received` | Reminder sent | Never 1 when lead time is under 3 days |
| `No-show` | Yes = did not attend | Reads backwards. Converted to `is_no_show` |

## Cost assumptions

There is no financial data in the source. Every currency figure in this project
originates in `excel/no_show_cost_model.xlsx`, sheet `Assumptions`, and is labelled
ILLUSTRATIVE in the workbook itself. They are plausible placeholders for a Brazilian
public outpatient system, not measured costs, and they exist so a reader can substitute
their own cost base.

Anyone reusing this work for a real decision must replace them first.

## Reproducing the data pull

The CSV is redistributed in several public GitHub repositories with identical size and
checksum. Verify the MD5 above after downloading from any mirror. If it does not match,
you have a different or modified file and the row counts in `docs/data_quality.md` will
not reconcile.
