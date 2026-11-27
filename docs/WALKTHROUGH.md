# Build this project yourself: a complete beginner walkthrough

This assumes you have never used a terminal, never installed Python, never used Git, and
have never opened DuckDB or Power BI. Every command is given in full. Where something
can go wrong, I say what the error looks like and what to do.

Work through it in order. Do not skip to the interesting parts. The unglamorous steps
(folder structure, raw layer, data quality report) are the ones that make the project
look professional, and they are the ones almost every portfolio project skips.

**Time:** about 30 to 40 hours of real work. Spread over three weeks at two hours a day
is realistic. Do not try to finish it in a weekend.

**The finished version is in this repository.** Use it as an answer key, not as a
shortcut. Look at it when you are stuck for more than 30 minutes, understand what it
does, then close it and write your own version. Code you copied without understanding
will destroy you in an interview, because the first question is always "walk me through
this."

---

# Part 0. What you are building

By the end you will have a public GitHub repository containing:

1. A SQL warehouse built from a raw CSV in four layers
2. A data quality report documenting every exclusion
3. A statistical analysis that overturns the obvious conclusion
4. A risk model validated on held-out data
5. An Excel cost model with live formulas and scenarios
6. A published interactive dashboard anyone can open in a browser
7. A two-page decision memo written for a non-technical manager
8. A README that opens with the finding

That combination is what separates a portfolio from a folder of notebooks.

**The story you are telling:** a clinic loses one in five booked appointments. The data
seems to say reminders make it worse. That is wrong, and here is why, and here is what
to do instead, and here is what it is worth.

---

# Part 1. Set up your machine

## 1.1 Install Python

Python is the language most of this runs in.

**Windows**

1. Go to python.org, click Downloads, get the latest Python 3 installer.
2. Run it. **Tick the box that says "Add python.exe to PATH"** on the first screen.
   If you miss this, nothing later will work and the error will be confusing.
3. Click "Install Now".

**Mac**

1. Go to python.org, Downloads, get the macOS installer, run it.
2. Alternatively, if you have Homebrew: `brew install python`

**Check it worked.** Open a terminal:

- Windows: press the Windows key, type `cmd`, press Enter
- Mac: press Cmd+Space, type `terminal`, press Enter

Type this and press Enter:

```
python --version
```

You should see something like `Python 3.12.4`. If Windows says "python is not
recognized", you missed the PATH tick box. Reinstall and tick it.

If `python` does not work but `python3` does, use `python3` everywhere below instead.

## 1.2 Install the Python packages

In the same terminal:

```
pip install duckdb pandas numpy scipy statsmodels scikit-learn openpyxl matplotlib jupyter
```

This downloads about 200MB. It takes a few minutes.

What each one does, so the names stop being noise:

| Package | What it is for |
|---|---|
| `duckdb` | The database. Runs SQL against files, no server to install |
| `pandas` | Spreadsheet-like tables in Python |
| `numpy` | Fast maths on arrays. Pandas sits on top of it |
| `scipy` | Statistical tests (chi-square, t-tests) |
| `statsmodels` | Regression with proper confidence intervals and p-values |
| `scikit-learn` | Machine learning, and the train/test split |
| `openpyxl` | Reads and writes Excel files |
| `matplotlib` | Charts |
| `jupyter` | Notebooks, for exploring interactively |

If `pip` is not recognised, try `python -m pip install ...` instead.

## 1.3 Install VS Code

This is where you will write code.

1. Go to code.visualstudio.com, download, install.
2. Open it. On the left rail click the Extensions icon (four squares).
3. Install these three: **Python** (by Microsoft), **Jupyter** (by Microsoft),
   **SQLTools** (optional, gives you SQL syntax colouring).

## 1.4 Install Git and make a GitHub account

Git tracks changes to your files. GitHub hosts them publicly, which is where employers
will look.

1. Go to git-scm.com, download, install. Accept every default.
2. Go to github.com and create an account if you do not have one. Use a professional
   username. Your GitHub URL goes on your CV.

Configure Git once, in the terminal, using the email on your GitHub account:

```
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

## 1.5 Install Power BI Desktop

**Windows:** free from the Microsoft Store, search "Power BI Desktop". Or download from
Microsoft's site.

**Mac or Linux:** Power BI Desktop does not run natively. You have three options:

- Use **Tableau Public** instead (free, runs on Mac). The build guide translates: the
  charts are the same, only the measure syntax differs.
- Use Power BI in a Windows virtual machine.
- Use **Looker Studio** (free, browser-based, works anywhere).

Pick one and commit. Do not half-learn two tools.

You also need a free Power BI account (a work or school style email; personal Gmail is
sometimes rejected, in which case use Tableau Public instead).

---

# Part 2. Get the data

## 2.1 Make the project folder

In the terminal:

**Windows**
```
cd %USERPROFILE%\Documents
mkdir clinic-no-show-analysis
cd clinic-no-show-analysis
```

**Mac or Linux**
```
cd ~/Documents
mkdir clinic-no-show-analysis
cd ~/Documents/clinic-no-show-analysis
```

`cd` means "change directory". `mkdir` means "make directory". You are now standing
inside your project folder, and every command below assumes you are still there.

## 2.2 Create the folder structure

```
mkdir data data\raw data\processed sql python docs excel dashboard outputs outputs\tables outputs\figures notebooks
```

On Mac or Linux use forward slashes:

```
mkdir -p data/raw data/processed sql python docs excel dashboard outputs/tables outputs/figures notebooks
```

Why this structure matters: it tells a reviewer, before they read a single line of code,
that you separate raw data from processed data and code from output. Analysts who dump
everything in one folder look like students.

## 2.3 Download the dataset

Go to Kaggle, search "Medical Appointment No Shows". Create a free Kaggle account if
needed. Download the dataset. You will get a file called something like
`KaggleV2-May-2016.csv` or `noshowappointments-kagglev2-may-2016.csv`.

Move it into `data/raw/` and rename it `KaggleV2-May-2016.csv`.

**Verify you have the right file.** In the terminal:

```
python -c "import hashlib;print(hashlib.md5(open('data/raw/KaggleV2-May-2016.csv','rb').read()).hexdigest())"
```

You should get `cc55525de6e2b615aeba50095e8aaa95`. If you get something different, you
have a modified copy and your row counts will not match this guide. Redownload.

## 2.4 Look at it before you touch it

```
python -c "import pandas as pd; d=pd.read_csv('data/raw/KaggleV2-May-2016.csv'); print(d.shape); print(d.head()); print(d.dtypes)"
```

You should see `(110527, 14)`.

Spend five minutes actually reading the columns. Notice:

- `No-show` says "Yes" when the patient did **not** attend. It reads backwards.
- `Hipertension` and `Handcap` are misspelled in the source file.
- `Scholarship` is a welfare programme (Bolsa Familia), not education.
- `AppointmentDay` is always midnight, so there is no appointment time.
- `Handcap` goes 0 to 4, so it is a count, not a yes/no flag.

Every one of those is a trap that trips up published versions of this analysis. You have
already avoided five of them by reading the data before coding.

---

# Part 3. Build the SQL layer

## 3.1 Understand what DuckDB is, in one paragraph

A normal database (Postgres, MySQL) is a program running in the background that you
connect to. DuckDB is a database that lives inside a single file and runs inside your
Python process. No server, no passwords, no setup. It speaks standard SQL, so everything
you write here transfers to Postgres or BigQuery with almost no changes. That is why it
is the right choice for a portfolio project: all the SQL credibility, none of the setup
pain.

## 3.2 Why four layers, not one query

You could clean and analyse in one big query. Do not. Professional pipelines separate:

| Layer | Job | Rule |
|---|---|---|
| `raw` | Hold the source exactly as delivered | Never edited. It is your audit trail |
| `stg` (staging) | Fix types, rename, derive fields, reject bad rows | One row in, one row out |
| `marts` | Shape for consumption: facts and dimensions | This is what the dashboard reads |
| analysis | Answer specific business questions | Reads marts, writes nothing |

When someone asks "why is this number different from last month", layered pipelines let
you answer. One giant query does not.

## 3.3 Write `sql/01_load_raw.sql`

Create the file in VS Code. Type this yourself:

```sql
CREATE SCHEMA IF NOT EXISTS raw;

DROP TABLE IF EXISTS raw.appointments;

CREATE TABLE raw.appointments AS
SELECT *
FROM read_csv_auto(
    'data/raw/KaggleV2-May-2016.csv',
    header = true,
    all_varchar = true
);
```

`all_varchar = true` loads every column as text. This is deliberate. If you let the CSV
reader guess types, it will read `PatientId` as a float and silently lose precision on
large IDs, and you will never notice. Load as text, cast explicitly, know exactly what
happened.

## 3.4 Write `sql/02_staging.sql`

This is the longest file and the most important one. Build it in three pieces.

**Piece 1: typing and renaming.**

```sql
CREATE SCHEMA IF NOT EXISTS stg;

DROP TABLE IF EXISTS stg.appointments_typed;

CREATE TABLE stg.appointments_typed AS
SELECT
    CAST(AppointmentID AS BIGINT)                       AS appointment_id,
    CAST(CAST(PatientId AS DOUBLE) AS BIGINT)           AS patient_id,
    Gender                                              AS gender,
    CAST(ScheduledDay   AS TIMESTAMP)                   AS scheduled_at,
    CAST(CAST(ScheduledDay AS TIMESTAMP) AS DATE)       AS scheduled_date,
    CAST(CAST(AppointmentDay AS TIMESTAMP) AS DATE)     AS appointment_date,
    CAST(Age AS INTEGER)                                AS age,
    Neighbourhood                                       AS neighbourhood,
    CAST(Scholarship  AS INTEGER)                       AS welfare_enrolled,
    CAST(Hipertension AS INTEGER)                       AS hypertension,
    CAST(Diabetes     AS INTEGER)                       AS diabetes,
    CAST(Alcoholism   AS INTEGER)                       AS alcoholism,
    CAST(Handcap      AS INTEGER)                       AS handicap_level,
    CAST(SMS_received AS INTEGER)                       AS sms_received,
    CASE WHEN "No-show" = 'Yes' THEN 1 ELSE 0 END       AS is_no_show,
    DATE_DIFF('day',
        CAST(CAST(ScheduledDay AS TIMESTAMP) AS DATE),
        CAST(CAST(AppointmentDay AS TIMESTAMP) AS DATE)
    )                                                   AS lead_time_days
FROM raw.appointments;
```

Note what you just did: corrected two misspellings, renamed `Scholarship` to something
that cannot be misread, and converted the backwards `No-show` field into a normal
`is_no_show` flag. Anyone reading your marts layer downstream is now protected from
three separate mistakes.

**Piece 2: rejects, not deletions.**

```sql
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
```

**This is the step that will get you noticed.** Almost every portfolio project silently
drops bad rows. Routing them to a table with a stated reason means you can reconcile
row counts and defend every exclusion. It takes ten extra minutes and it is the single
clearest signal of professional habits in the whole project.

**Piece 3: the clean table with patient history.**

This is the hardest SQL in the project, so read the explanation before the code.

You want to know, for each appointment, how many appointments this patient had booked
*before* this one and how many of those they missed. That is a **window function**: a
calculation that looks at other rows in the same group without collapsing them.

```sql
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
SELECT * FROM with_history;
```

Read the window clause piece by piece:

- `PARTITION BY patient_id` means "restart the count for each patient"
- `ORDER BY scheduled_at` means "in the order they booked"
- `ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING` means "count everything from the
  first row up to the row immediately before this one, and **exclude this row**"

That last clause is the whole ballgame. **If you include the current row, you have
leaked the answer into the question.** The model would see whether this appointment was
missed while trying to predict whether this appointment was missed, and your accuracy
would jump to something impressive and meaningless.

There is a subtler trap. If you order by `appointment_date` instead of `scheduled_at`,
you also leak, because a patient can book appointment B before attending appointment A.
Ordering by booking time means the feature only ever uses information that existed at
the moment of booking, which is when a real system would need to score it.

Write a comment in your SQL explaining this. When an interviewer reads your code and
finds that comment, you have just answered their hardest question before they asked it.

Now add the banding fields to the final SELECT. Full version is in
`sql/02_staging.sql` in this repo: age bands, lead time bands, day of week, and a
`has_prior_no_show` flag.

## 3.5 Write `sql/03_marts.sql`

A **star schema** is one central fact table (one row per event, here one row per
appointment) surrounded by dimension tables (one row per thing: per patient, per date,
per clinic). BI tools are built for this shape. Feeding Power BI one flat table works
but performs badly and makes filtering awkward.

Build four tables: `fct_appointments`, `dim_patient`, `dim_clinic`, `dim_date`.

The date dimension needs a full calendar spine, meaning one row per day even for days
with no appointments. Without it, time intelligence in Power BI silently gives wrong
answers on gaps.

```sql
CREATE TABLE marts.dim_date AS
WITH bounds AS (
    SELECT MIN(appointment_date) AS d0, MAX(appointment_date) AS d1
    FROM stg.appointments
)
SELECT
    d                       AS date_key,
    YEAR(d)                 AS year,
    MONTHNAME(d)            AS month_name,
    DATE_TRUNC('week', d)   AS week_start,
    ISODOW(d)               AS day_of_week,
    DAYNAME(d)              AS day_name,
    CASE WHEN ISODOW(d) IN (6,7) THEN 1 ELSE 0 END AS is_weekend
FROM bounds,
     UNNEST(GENERATE_SERIES(d0, d1, INTERVAL 1 DAY)) AS t(d);
```

## 3.6 Write the runner

Create `python/01_build_warehouse.py`:

```python
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "noshow.duckdb"
SQL_DIR = ROOT / "sql"

if DB_PATH.exists():
    DB_PATH.unlink()

con = duckdb.connect(str(DB_PATH))

for f in ["01_load_raw.sql", "02_staging.sql", "03_marts.sql"]:
    con.execute((SQL_DIR / f).read_text())
    print(f"ran {f}")

raw_n = con.sql("SELECT COUNT(*) FROM raw.appointments").fetchone()[0]
rej_n = con.sql("SELECT COUNT(*) FROM stg.appointment_rejects").fetchone()[0]
cln_n = con.sql("SELECT COUNT(*) FROM stg.appointments").fetchone()[0]
print(f"raw {raw_n:,} = rejected {rej_n:,} + clean {cln_n:,}")
assert raw_n == rej_n + cln_n, "Row counts do not reconcile"

con.close()
```

Run it:

```
python python/01_build_warehouse.py
```

You should see:

```
raw 110,527 = rejected 11 + clean 110,516
```

That `assert` line is doing real work. If a future change to your staging logic
accidentally drops rows, the build stops instead of quietly producing wrong numbers.
Say that sentence in an interview.

**If you get an error** that the CSV cannot be found: DuckDB resolves the path relative
to where you ran the command from, not where the SQL file lives. Make sure you ran
`python python/01_build_warehouse.py` from the project root, not from inside `python/`.

---

# Part 4. Write the data quality report

Do this now, before any analysis. It is boring and it is the highest-value hour in the
project.

Create `docs/data_quality.md`. Include:

1. Source file name, size, MD5 checksum, date accessed
2. Structural checks: duplicate IDs, nulls, row count (write the queries, report the results)
3. Every field-level oddity you found in Part 2.4, and what you did about it
4. A table of excluded rows: reason, count, rationale
5. The row reconciliation equation
6. Coverage limits: what this data cannot tell you

That last section is what makes it credible. Write these down honestly:

- 41-day window, so annual figures assume no seasonality
- No financial fields at all, so every currency figure will be your assumption
- No clinic identifier, only patient catchment area
- No appointment time of day
- No specialty

A reviewer who reads that section knows they are dealing with someone who will not
oversell a result. That is the single most valuable trait in a junior analyst.

Use `docs/data_quality.md` in this repo as the model for structure and tone.

---

# Part 5. Exploratory analysis in SQL

Create `sql/04_analysis.sql`. Write one query per business question. Give each a
comment marker like `-- name: q1_by_lead_time_band` so a script can find and export it.

Start with the headline:

```sql
SELECT
    COUNT(*)                        AS appointments,
    COUNT(DISTINCT patient_id)      AS patients,
    SUM(is_no_show)                 AS no_shows,
    ROUND(AVG(is_no_show) * 100, 2) AS no_show_rate_pct
FROM marts.fct_appointments;
```

You will get 20.19%.

Now lead time, and note the second window function:

```sql
SELECT
    lead_time_band,
    COUNT(*)                        AS appointments,
    SUM(is_no_show)                 AS no_shows,
    ROUND(AVG(is_no_show) * 100, 2) AS no_show_rate_pct,
    ROUND(SUM(is_no_show) * 100.0
          / SUM(SUM(is_no_show)) OVER (), 2) AS pct_of_all_no_shows
FROM marts.fct_appointments
GROUP BY lead_time_band
ORDER BY MIN(lead_time_days);
```

`SUM(SUM(is_no_show)) OVER ()` looks strange. The inner `SUM` aggregates within each
group; the outer windowed `SUM` totals across all groups. It gives you "this group's
share of the whole" in one pass, without a subquery. Learn this pattern. It appears in
almost every real reporting query.

You should get: same-day 4.65%, rising to 33.0% at 31+ days.

Write the remaining queries: day of week, age band, clinic league table with `RANK()`,
weekly trend, and the risk tier concentration query. All are in `sql/04_analysis.sql`
in this repo.

**Stop and look at what you have.** You have found that lead time is the dominant
driver. That is already a real finding. Most people would write it up and stop. Keep
going, because the interesting part is next.

---

# Part 6. The confound: the heart of the project

## 6.1 Find the trap

Run this:

```sql
SELECT
    sms_received,
    COUNT(*)                        AS appointments,
    ROUND(AVG(is_no_show) * 100, 2) AS no_show_rate_pct
FROM marts.fct_appointments
GROUP BY sms_received;
```

Result: no SMS 16.69%, SMS 27.58%.

Read literally: patients who got a reminder missed appointments **11 percentage points
more often**. Reminders appear to make attendance worse.

Search this dataset on GitHub and you will find dozens of notebooks reporting exactly
that, some of them recommending the reminder programme be reviewed.

## 6.2 Ask why before you believe it

The question to ask about any surprising comparison is: **were these two groups
comparable in the first place?**

```sql
SELECT
    lead_time_band,
    COUNT(*)                          AS appointments,
    ROUND(AVG(sms_received) * 100, 2) AS pct_receiving_sms
FROM marts.fct_appointments
GROUP BY lead_time_band
ORDER BY MIN(lead_time_days);
```

Result: 0% of same-day bookings get an SMS. 0% of 1-2 day bookings get one. Then 57% to
62% of everything longer.

There it is. **Reminders are only ever sent on bookings made three or more days ahead**,
and you already know that short-notice bookings are the ones patients keep. The
"no SMS" group is stuffed with easy same-day appointments. The comparison was never
fair.

This is **Simpson's paradox**: a pattern that appears in aggregate data and reverses
when you split it into the groups that matter.

## 6.3 Compare like with like

```sql
SELECT
    lead_time_band,
    ROUND(AVG(CASE WHEN sms_received = 0 THEN is_no_show END) * 100, 2) AS rate_no_sms_pct,
    ROUND(AVG(CASE WHEN sms_received = 1 THEN is_no_show END) * 100, 2) AS rate_sms_pct
FROM marts.fct_appointments
GROUP BY lead_time_band
HAVING SUM(sms_received) >= 100
ORDER BY MIN(lead_time_days);
```

The sign flips in every band. Reminder recipients attend more, by 2.8 to 7.3 percentage
points.

Sit with that for a minute. The aggregate number and the stratified number point in
opposite directions, and the stratified one is right. Acting on the first would mean
cancelling a programme that works.

**This is your headline finding.** Not "I built a model." A specific, checkable claim
that most analyses of this data get wrong, with the reason clearly explained.

---

# Part 7. Statistics

Create `python/02_statistics.py`.

## 7.1 Chi-square, and why the p-value is not the point

```python
from scipy import stats
import pandas as pd, numpy as np, duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data" / "noshow.duckdb"), read_only=True)
df = con.sql("SELECT * FROM marts.fct_appointments").df()
con.close()

for v in ["lead_time_band", "age_band", "gender", "sms_received"]:
    ct = pd.crosstab(df[v], df["is_no_show"])
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    n = ct.values.sum()
    cramers_v = np.sqrt(chi2 / (n * (min(ct.shape) - 1)))
    print(f"{v:<20} p={p:.2e}  Cramers V={cramers_v:.4f}")
```

With 110,000 rows, everything comes back "statistically significant". That is a property
of the sample size, not of the finding. **Cramer's V** measures how *large* the
association is, which is what actually matters. Anything under about 0.05 is noise you
could not act on.

Reporting effect sizes alongside p-values, and saying out loud that large n inflates
significance, is a genuine seniority signal. Most junior analysts report p-values only.

## 7.2 Logistic regression with odds ratios

Logistic regression models a yes/no outcome. It gives you the effect of each variable
**holding the others constant**, which is exactly what you need to adjust for the
confound.

```python
import statsmodels.api as sm

model_df = df[df["lead_time_days"] >= 3].copy()
model_df["log_lead_time"] = np.log1p(model_df["lead_time_days"])

X = pd.DataFrame({
    "sms_received":      model_df["sms_received"],
    "log_lead_time":     model_df["log_lead_time"],
    "age_scaled":        model_df["age"] / 10,
    "has_prior_no_show": model_df["has_prior_no_show"],
    "welfare_enrolled":  model_df["welfare_enrolled"],
    "alcoholism":        model_df["alcoholism"],
})
X = sm.add_constant(X)
y = model_df["is_no_show"]

logit = sm.Logit(y, X).fit(disp=False)

or_df = pd.DataFrame({
    "odds_ratio": np.exp(logit.params),
    "ci_low":     np.exp(logit.conf_int()[0]),
    "ci_high":    np.exp(logit.conf_int()[1]),
    "p_value":    logit.pvalues,
})
print(or_df.round(4))
```

Two deliberate choices to explain in your write-up:

**Why restrict to lead time of 3+ days.** Below that, nobody receives a reminder. There
is no comparison to make. Restricting to the population that could have received the
treatment is the correct comparison group.

**Why report odds ratios with confidence intervals rather than raw coefficients.** A
coefficient of -0.25 means nothing to a manager. An odds ratio of 0.78 with a CI of 0.75
to 0.81 means "roughly 22% lower odds, and we are confident the true value sits in a
narrow band". Always convert to the reader's units.

You will get an odds ratio around 0.778.

## 7.3 The caveat you must write

Reminders were **not** randomly assigned. Something unobserved might drive both. Write
this explicitly:

> This is an association, not a measured causal effect. It is strong enough to justify
> running a randomised test, and not strong enough to claim a causal effect in a board
> paper.

Writing that sentence costs you nothing and buys you enormous credibility. An
interviewer who sees you distinguish correlation from causation *in your own favourite
finding* will trust everything else you said.

## 7.4 The risk model, validated honestly

```python
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

feat = pd.DataFrame({
    "log_lead_time":      np.log1p(df["lead_time_days"]),
    "same_day":           (df["lead_time_days"] == 0).astype(int),
    "age_scaled":         df["age"] / 10,
    "prior_no_shows":     np.minimum(df["prior_no_shows"], 5),
    "prior_appointments": np.minimum(df["prior_appointments"], 10),
    "welfare_enrolled":   df["welfare_enrolled"],
    "sms_received":       df["sms_received"],
})
y = df["is_no_show"]

X_tr, X_te, y_tr, y_te = train_test_split(
    feat, y, test_size=0.30, random_state=42, stratify=y)

clf = LogisticRegression(max_iter=1000).fit(X_tr, y_tr)
p_te = clf.predict_proba(X_te)[:, 1]
print("Test AUC:", round(roc_auc_score(y_te, p_te), 4))
```

You will get about **0.732**.

**Do not be disappointed by that number and do not try to inflate it.** Most of what
drives attendance (transport, work, childcare, illness, whether the phone number was
current) is not in this dataset. 0.73 is what the available information supports. A
model reporting 0.95 here would be leaking, and an experienced interviewer would find
the leak in two questions.

Now the part that turns a model score into a business input, the decile lift table:

```python
dec = pd.DataFrame({"p": p_te, "y": y_te.values})
dec["decile"] = pd.qcut(dec["p"], 10, labels=False)
lift = dec.groupby("decile").agg(
    appointments=("y", "size"),
    no_shows=("y", "sum"),
    rate=("y", "mean"),
).sort_index(ascending=False)
lift["pct_of_all_no_shows"] = lift.no_shows / lift.no_shows.sum() * 100
print(lift.round(3))
```

Top two deciles hold **37.6%** of all no-shows and miss at **37.9%** against a 20.2%
baseline. That capture rate is the number the entire business case runs on. AUC is for
you; capture rate is for the manager.

---

# Part 8. The Excel cost model

The dataset has no money in it. Everything financial will be your assumption, and the
professional move is to make that fact loudly visible rather than hide it.

## 8.1 Build it in Excel by hand first

Open Excel. Five sheets:

**README** — a legend. Blue text means input, black means formula, yellow fill means key
lever. State plainly that cost figures are illustrative.

**Data** — your analysis outputs. One row per metric, with a column naming the query
that produced it. Nothing on this sheet is typed from memory.

**Assumptions** — the inputs. Lay it out as: assumption name, Low, Base, High, Selected,
Unit, Basis. Put a scenario selector cell at the top containing the word "Base". The
Selected column is:

```
=INDEX(B7:D7, MATCH($B$4, $B$6:$D$6, 0))
```

`MATCH` finds which column heading matches your scenario word; `INDEX` returns the value
from that position. Now one cell drives the whole workbook.

**LossModel** — annualise the window and price the loss:

```
Annualisation factor    = 365 / 41
Annual volume           = 110,516 * factor
Annual no-shows         = volume * 20.19%
Effective slot loss     = slot cost * (1 - refill rate)
Cost per no-show        = slot loss + downstream cost
ANNUAL COST             = annual no-shows * cost per no-show
```

**Intervention** — the business case, and **Options** comparing three targeting choices.

Rules that separate a model from a spreadsheet:

- Never write `=B5*1.05`. Write `=B5*(1+$B$6)` and put 1.05 in a labelled cell.
- Colour every hardcoded input blue. If a black cell has a number typed in it, that is a
  bug.
- Percentages stored as fractions (0.15 displays as 15%, not 1500%).
- Every assumption has a Basis column saying where it came from, even if the honest
  answer is "illustrative, chosen by the analyst".

## 8.2 What you will find

Run three options:

| | Reminders only | Reminders + calls to all | Reminders + calls to Tier 1 |
|---|---|---|---|
| Prevented | 9,800 | 14,600 | 10,800 |
| Cost | R$16,000 | R$704,000 | R$160,000 |
| Net | R$614,000 | R$227,000 | R$543,000 |
| Return | 40x | 1.3x | 4.3x |

Calling everyone barely pays for itself. A staffed call costs about forty times an SMS,
and most people you call were going to attend anyway.

**Notice what happened.** The analysis did not just confirm the intervention. It changed
the recommendation from "call the high-risk group" to "call only the top tier". That is
what analysis is for, and it is what you should lead with when you present this.

## 8.3 Build the sensitivity grid

A two-way table: reduction effect down the rows, cost per no-show across the columns,
net benefit in the cells. It shows a reader exactly how much your conclusion depends on
assumptions rather than data. Showing where you lose money is more persuasive than
showing only where you win.

---

# Part 9. The dashboard

## 9.1 Export for Power BI

```python
for tbl in ["fct_appointments", "dim_patient", "dim_clinic", "dim_date"]:
    con.sql(f"SELECT * FROM marts.{tbl}").df().to_csv(f"data/processed/{tbl}.csv", index=False)
```

## 9.2 Build it

Follow `docs/powerbi_build_guide.md` in this repo. It has the full model spec, every DAX
measure, and the three page layouts. The short version:

**Load** the four CSVs. In Power Query set `patient_id` and `appointment_id` to **Text**
(they are identifiers, not quantities, and Power BI will otherwise offer to sum them).

**Model:** mark `dim_date` as a date table. Three one-to-many relationships from
dimensions to the fact. Never bidirectional.

**Measures**, in a dedicated `_Measures` table. Never drag a raw column onto a chart and
let Power BI sum it implicitly. Write:

```dax
Appointments = COUNTROWS( fct_appointments )
No Shows     = SUM( fct_appointments[is_no_show] )
No Show Rate = DIVIDE( [No Shows], [Appointments] )
```

The measure that carries the whole insight:

```dax
Rate With SMS    = CALCULATE( [No Show Rate], fct_appointments[sms_received] = 1 )
Rate Without SMS = CALCULATE( [No Show Rate], fct_appointments[sms_received] = 0 )
SMS Difference pp = [Rate With SMS] - [Rate Without SMS]
```

Put `SMS Difference pp` in a matrix with `lead_time_band` on rows. Every row goes
negative. That one visual is the finding.

**Three pages:** Executive summary (how big is this), Drivers (why is it happening),
Intervention simulator (what should we do). Add what-if parameters for cost per no-show
and reminder effect so the viewer can move the assumptions themselves.

## 9.3 Publish it

File > Publish, then in the Power BI service use **Publish to web (public)**. Copy the
link into the top of your README.

Public open data only, never real patient data.

**A dashboard nobody can open is a screenshot with extra steps.** The single most common
portfolio failure is a README linking to a `.pbix` file that only opens if the reader
installs Power BI. Publish it or it does not count.

If you are on Mac, publish to Tableau Public instead, which is free and public by
default.

---

# Part 10. The memo

This is the deliverable. The dashboard is evidence; the memo is the work.

Two pages, written for someone who will never open your code. Structure:

1. **Recommendation first.** What to do, what it costs, what it returns. Three sentences.
2. **What the analysis found.** Four or five findings, each one bolded lead sentence
   followed by the numbers.
3. **The comparison table.** Three options, four rows.
4. **What I would do next.** Concrete, numbered.
5. **What would change my mind.** Three conditions under which your recommendation fails.
6. **Sources and limits.**

Section 5 is unusual and it is the one that gets remembered. Writing down the conditions
that would falsify your own recommendation demonstrates you are reasoning rather than
advocating. Almost nobody at junior level does this.

## Writing rules

- **No jargon.** Not "the model achieved 0.73 AUC" but "the riskiest 20% of bookings
  contain 38% of missed appointments".
- **Every number gets a unit and a comparison.** Not "37.9%" but "37.9% against a 20.2%
  baseline".
- **Own the caveats in the body,** not in a footnote. "Reminders were not randomly
  assigned, so this is an association, not a measured effect."
- **Never use a word you would not say out loud** to the person you are writing to.

Read `docs/memo.md` in this repo for the full worked example.

---

# Part 11. Publish to GitHub

## 11.1 Add a .gitignore

Create a file named `.gitignore` in the project root:

```
data/noshow.duckdb
__pycache__/
.ipynb_checkpoints/
*.pyc
.DS_Store
```

The database file is regenerable from the CSV, so there is no reason to store it.

## 11.2 Initialise and commit

```
git init
git add .
git commit -m "Add raw load and staging layer"
```

**Do not make one giant commit called "final".** Commit as you go, in meaningful chunks,
with messages that describe the change:

```
git commit -m "Route invalid rows to rejects table with reason"
git commit -m "Add patient history via leakage-safe window functions"
git commit -m "Resolve SMS confound with stratified analysis"
git commit -m "Add cost model with three targeting options"
```

Recruiters do look at commit history. A history like that reads like someone who works
on a team. A single commit reads like someone who downloaded a project.

## 11.3 Push

On github.com, click New repository. Name it `clinic-no-show-analysis`. Do **not** tick
"Add a README" (you already have one). Create it, then run the commands GitHub shows,
which look like:

```
git remote add origin https://github.com/YourUsername/clinic-no-show-analysis.git
git branch -M main
git push -u origin main
```

## 11.4 Turn on GitHub Pages

Repository Settings > Pages > Source: "Deploy from a branch" > Branch: `main`,
folder `/ (root)` > Save.

After a minute your dashboard is live at:

```
https://YourUsername.github.io/clinic-no-show-analysis/dashboard/
```

Put that link at the very top of the README.

## 11.5 Write the README last

Open with the finding, not the tech stack. Compare:

> ❌ This project uses Python, SQL, XGBoost and Streamlit to analyse a healthcare
> dataset from Kaggle.

> ✅ One in five booked clinic appointments is never used. The data appears to show
> that SMS reminders make attendance worse. It does not, and here is why.

The first tells a recruiter you can follow a tutorial. The second makes them read the
next line.

Include: the finding, dashboard link, memo link, headline numbers table, the pipeline
diagram, reproduction steps, and a limitations section. Use this repo's README as the
template.

---

# Part 12. Record the walkthrough

Four minutes. Free tools: Loom, OBS Studio, or Windows Game Bar (Win+G).

Structure:

- **0:00 to 0:20** The finding. "One in five appointments is missed. The obvious read of
  the reminder data is wrong, and I will show you why."
- **0:20 to 1:30** The confound. Show the naive comparison, then the assignment table,
  then the stratified one.
- **1:30 to 2:30** The dashboard. Move a slicer. Show something change.
- **2:30 to 3:30** The recommendation and what it is worth. Move a what-if parameter.
- **3:30 to 4:00** Limitations, and what you would do with two more weeks.

Do not narrate your code. Nobody wants to watch you scroll a notebook.

**Why this matters more than you think.** You are applying to employers who cannot meet
you and who quietly wonder how you will handle a client call. Four minutes of you
explaining a finding clearly, out loud, answers that question before they ask it. Almost
no candidate does this, which is exactly why it works.

Embed it in the README and pin it on LinkedIn.

---

# Part 13. Three-week schedule

| Week | Days | Work |
|---|---|---|
| 1 | 1 to 2 | Install everything. Get the data. Verify the checksum. Explore the columns |
| 1 | 3 to 5 | Raw and staging SQL. Rejects table. Runner with the reconciliation assert |
| 1 | 6 to 7 | Marts layer. Data quality report written in full |
| 2 | 8 to 10 | Analysis queries. Find the lead time driver. Find the confound |
| 2 | 11 to 12 | Statistics: chi-square, logistic regression, odds ratios |
| 2 | 13 to 14 | Risk model, train/test split, decile lift table |
| 3 | 15 to 16 | Excel cost model, three options, sensitivity grid |
| 3 | 17 to 19 | Power BI: model, measures, three pages, publish |
| 3 | 20 | Write the memo |
| 3 | 21 | README, GitHub, Pages, recording |

If you fall behind, cut scope in this order: the sensitivity grid, then the third
dashboard page, then the risk model. **Never cut the data quality report, the confound
analysis, or the memo.** Those three are the entire differentiator.

---

# Part 14. Interview preparation

You will be asked about this project. Prepare answers now.

**"Walk me through this project."**
Sixty seconds. Problem, finding, recommendation, value. Not the tech stack. Practise it
until it is smooth.

**"Why is your model accuracy only 0.73?"**
This is a test. The wrong answer is defensive. The right answer: "Because the dataset
does not contain what actually drives attendance, such as transport, work and illness.
0.73 is what the available information supports. What matters operationally is that the
top two deciles capture 38% of all no-shows, which is enough to target an intervention.
A model claiming 0.95 on this data would be leaking."

**"How did you avoid data leakage?"**
The window function frame. Explain `ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING`
and why you ordered by booking time and not appointment date.

**"Tell me about a time your analysis changed your own mind."**
The calling option. You expected calls to the high-risk group to be the answer. The cost
model said 1.3x. You changed the recommendation to targeted calls at 4.3x.

**"What would you do differently?"**
Randomise the reminder assignment from the start. The whole SMS analysis is
observational and that is its ceiling.

**Live SQL test.** Practise separately on DataLemur or StrataScratch. Nobody passes a
SQL screen from portfolio work alone. Aim for medium and hard window function problems
without hints.

---

# Part 15. Common ways this goes wrong

| Mistake | Fix |
|---|---|
| Cleaning the raw file before loading it | Load exactly as delivered. Clean in staging. The raw layer is your audit trail |
| Dropping bad rows silently | Route to a rejects table with a reason. Reconcile counts |
| Including the current row in patient history | Frame the window `AND 1 PRECEDING` |
| Ordering history by appointment date | Order by booking time, or you leak |
| Reporting accuracy on an imbalanced target | Report AUC and the decile capture rate |
| Applying SMOTE before the train/test split | Do not resample at all here. It is not needed |
| Reporting p-values without effect sizes | Add Cramer's V or an odds ratio. With n=110k everything is "significant" |
| Presenting the naive SMS comparison | Present both, and explain the reversal |
| Making the notebook the deliverable | The memo is the deliverable |
| A README that opens with the tech stack | Open with the finding |
| A dashboard link that requires Power BI to open | Publish to web |
| One commit called "final" | Commit in meaningful chunks as you go |
| Claiming causation from observational data | Say "association" and say what test would settle it |
| Hiding that cost figures are invented | Label them ILLUSTRATIVE loudly, in the workbook and the memo |

---

# Part 16. When you are done

Before you call it finished, check every one of these:

- [ ] `git clone` into a fresh folder, run the pipeline, and it works
- [ ] The row reconciliation assert passes
- [ ] Dashboard link opens in an incognito window with no login
- [ ] Memo PDF is two pages and readable by someone with no analytics background
- [ ] Excel workbook opens with zero formula errors and the scenario switch works
- [ ] README opens with the finding, and every link in it works
- [ ] Data quality report lists every exclusion and every limitation
- [ ] At least eight meaningful commits
- [ ] Four-minute recording embedded
- [ ] You can explain the window function frame from memory
- [ ] You can state the recommendation and its value in one sentence

When all twelve are ticked, pin the repository on your GitHub profile and post the
finding on LinkedIn as a single chart with three sentences of explanation.

Then start Project 2.
