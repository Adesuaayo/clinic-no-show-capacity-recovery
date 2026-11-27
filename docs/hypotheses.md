# Hypotheses and tests

Cutting clinic no-shows and recovering capacity

## What this document is

Eleven variables were tested for association with non-attendance. Three of
those tests carry the recommendation, in the sense that if any one of them
failed to reject, the recommended contact rule would change or collapse. Those
three are stated here in full, with the tests that were run and what they
returned.

The other eight are reported in `outputs/tables/stat_chi_square.csv` and in the
regression output. They are described, not relied upon.

These three were selected because of what rests on them, not because they were
registered in advance of the analysis. That distinction matters and is why it
is stated here rather than implied otherwise.

## The three

**H₀1:** There is no association between lead time, the gap between booking and
appointment, and the probability of not attending.

**H₀2:** After adjusting for lead time, receipt of an SMS reminder is not
associated with the probability of not attending.

**H₀3:** There is no difference in no-show rate between patients with a prior
recorded no-show in the period and those without.

## Why these three

**H₀1** is the foundation. The entire targeting model is built on information
known at the moment of booking, and lead time is the strongest such signal. If
lead time carried no association, the risk model would have almost nothing to
rank on and option C would have no basis.

**H₀2** tests the finding the raw data appears to show, which is that reminders
make attendance worse. If that reading survived adjustment, the clinic's
existing reminder programme would be the thing to stop, and the recommendation
would invert.

**H₀3** decides how the contact list can be built. If prior behaviour carried
no signal, the list would have to be constructed from patient attributes alone,
which are weaker and raise fairness questions that attributes like welfare
enrolment do not escape.

## Results

### H₀1, lead time

| Test | Result |
|---|---|
| Chi-square, `lead_time_band` x attendance | χ² = 9,619.5, df = 5, p < 0.001 |
| Cramér's V | 0.295 |
| Logistic regression, `log_lead_time` | OR 1.236, 95% CI 1.207 to 1.266, p < 0.001 |

**Rejected.** No-show rate rises from 4.6 percent on same-day bookings to 33.0
percent beyond 30 days, monotonically across the six bands.

Cramér's V of 0.295 is the largest effect size of any variable tested, roughly
double the next. That matters more than the p-value: at n = 110,516 almost
anything reaches significance, and nine of the eleven variables tested did. The
effect size is what separates a signal worth acting on from one that is merely
detectable.

### H₀2, SMS reminders after adjusting for lead time

| Test | Result |
|---|---|
| Chi-square, unadjusted | χ² = 1,769.3, df = 1, p < 0.001, **in the wrong direction** |
| Unadjusted difference | +10.88 pp, recipients worse |
| Stratified, 3-7 days | -2.81 pp, 95% CI -4.02 to -1.60, p < 0.001 |
| Stratified, 8-14 days | -5.65 pp, 95% CI -7.32 to -3.97, p < 0.001 |
| Stratified, 15-30 days | -7.07 pp, 95% CI -8.51 to -5.63, p < 0.001 |
| Stratified, 31+ days | -7.31 pp, 95% CI -9.19 to -5.43, p < 0.001 |
| Logistic regression, adjusted | OR 0.778, 95% CI 0.750 to 0.806, p < 0.001 |

**Rejected, and the direction reverses.** Unadjusted, reminder recipients miss
10.88 percentage points more often. Within every lead-time band they miss
less, by 2.8 to 7.3 points, and the confidence interval excludes zero in all
four.

The mechanism is visible in the assignment: no booking made under three days
ahead ever received a reminder, and short-notice bookings are the ones patients
keep. The reminder group is structurally the harder group.

**What this does not establish.** Assignment was not randomised. The adjusted
odds ratio is an association after controlling for the observed confounder, not
a measured treatment effect, and nothing here rules out a confounder that was
not measured. The recommendation therefore rests on the targeting, which this
data does support, and treats the reminder effect as an assumption to be tested
by a randomised trial.

### H₀3, prior non-attendance

| Test | Result |
|---|---|
| Chi-square, `has_prior_no_show` | χ² = 527.8, df = 1, p < 0.001 |
| Cramér's V | 0.069 |
| Logistic regression, adjusted | OR 2.188, 95% CI 2.065 to 2.320, p < 0.001 |

| Patient history | Appointments | No-show rate |
|---|---|---|
| Returning, clean record | 30,727 | 15.25% |
| First ever booking | 62,296 | 20.83% |
| Returning, one prior miss | 12,863 | 25.05% |
| Returning, two or more prior misses | 4,630 | 30.86% |

**Rejected.** A prior no-show roughly doubles the adjusted odds of missing
again, and it is the largest coefficient in the model.

History is computed with a window ordered by booking timestamp and framed to
exclude the current row, so no appointment is scored using information that did
not exist when it was booked. Ordering by appointment date instead would leak,
because a patient can book appointment B before attending appointment A.

## Three things worth saying plainly

**Significance is cheap here.** Nine of eleven variables reached p < 0.05.
Cramér's V tells the more useful story: 0.295 for lead time, 0.127 for the
unadjusted SMS field, and below 0.09 for everything else. Only one variable has
an effect size worth building a policy on.

**One variable disagrees with itself.** Alcoholism shows no unadjusted
association at all (χ² = 0.0, p = 0.97) but an adjusted odds ratio of 1.539
(1.378 to 1.719, p < 0.001). The unadjusted comparison is masked by something
the model controls for. It is reported because it is in the model, and it is
not relied on for any recommendation.

**The model explains little and ranks well.** McFadden pseudo R² is 0.0264,
while test-set AUC is 0.732. Those are not in conflict: the model separates
higher-risk bookings from lower-risk ones well enough to target, while most of
what actually determines attendance, such as transport, work and illness, is
absent from the data entirely. A model reporting 0.95 on this dataset would be
leaking, not working.

## Multiple comparisons

Eleven chi-square tests were run. The three relied upon here return p values
below 1e-100, so no correction procedure would change the conclusion for any of
them. Correction would matter for the weaker associations near the 0.05
boundary, and those are not used in the recommendation.
