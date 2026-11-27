# Recovering clinic capacity lost to missed appointments

**To:** Director of Outpatient Operations
**From:** Data Analytics
**Re:** Attendance analysis and a proposed reminder programme


---

## Recommendation

Send an SMS reminder to every appointment booked three or more days ahead, and add a
confirmation call only for the small group with both a prior missed appointment and a
long booking lead time.

On the assumptions in the attached model this recovers roughly **10,800 appointments a
year** for about **R$160,000**, a net benefit near **R$540,000** and a return of **4.3x**.
Calling everyone in the top risk group instead returns **1.3x** and is not worth doing.
The recommendation is the targeting, not the reminder.

Before scaling, run the programme as a randomised trial for eight weeks. The evidence
below is observational and is not strong enough on its own to commit a recurring budget.

---

## What the analysis found

**One in five booked appointments is not attended.** Across 110,516 appointments over a
six-week window, 20.2% were missed. Scaled to a year that is roughly 199,000 missed
appointments and about 66,000 hours of clinical time that was staffed and not used.

**Booking lead time drives attendance more than any patient characteristic.**
Same-day bookings are missed 4.6% of the time. Appointments booked more than two weeks
ahead are missed 32.7% of the time, seven times the rate. Same-day bookings are 35% of
volume but only 8% of the loss. Appointments booked more than two weeks out are 25% of
volume and 41% of the loss.

**The SMS reminder data says something that is not true.** Patients who received a
reminder missed appointments at 27.6% against 16.7% for those who did not. Read at face
value this says reminders make attendance worse, and more than one published analysis of
this dataset has said exactly that.

It is wrong. Reminders are never sent on bookings made less than three days ahead, and
short-notice bookings are the ones patients keep. The reminder group is structurally
the harder group. Comparing within lead-time bands, reminder recipients attend more
often in every single band, by 2.8 to 7.3 percentage points. Adjusting for lead time,
age, prior attendance and comorbidities, the odds of missing an appointment are 22%
lower among reminder recipients (odds ratio 0.78, 95% CI 0.75 to 0.81).

**Caveat, stated plainly.** Reminders were not assigned at random, so this is an
association and not a measured effect. Something we cannot see may drive both. The
honest reading is that the reminder programme is probably helping and is certainly not
hurting, and that the only way to size the effect properly is a randomised test.

**Risk is visible at the moment of booking.** A model using only information available
when the appointment is made separates risk well enough to target. The riskiest 20% of
bookings contain 37.3% of all missed appointments and miss at 37.7% against a 20.2%
baseline. Test AUC is 0.73 on held-out data. That is a deliberately modest number:
most of what drives attendance, such as transport, work and illness, is not in this
dataset. A model claiming near-perfect accuracy here would be leaking, not working.

A patient's own history is the single strongest signal. Someone with two or more prior
missed appointments misses 30.9% of the time. Someone returning with a clean record
misses 15.2%.

---

## Why the targeting matters more than the intervention

| | Reminders only | Reminders + calls to all | Reminders + calls to Tier 1 |
|---|---|---|---|
| Appointments prevented | 9,800 | 14,600 | 10,800 |
| Programme cost | R$16,000 | R$704,000 | R$160,000 |
| Net benefit | R$614,000 | R$227,000 | R$543,000 |
| Return per R$1 | 40x | 1.3x | 4.3x |

Calls work. Calls at scale do not pay, because a staffed phone call costs roughly
forty times an SMS and most of the people called were going to attend anyway. Tier 1
is 4.2% of bookings and 9.8% of all missed appointments, and misses at 46.5%. That is
the only group where a human call clears its own cost comfortably.

Reminders alone show the highest return of the three, but they leave the hardest group
untouched. Option C buys most of the additional recovery for a quarter of the cost of
calling everyone.

---

## What I would do next

1. **Run the randomised test.** Eight weeks, reminders withheld from a 20% control arm
   within the 3-plus-day booking population. This is the only way to replace an
   association with a measured effect. Design it before it starts and pre-register the
   primary metric.
2. **Attack lead time directly.** The intervention above treats the symptom. A booking
   process that puts more appointments inside a one-week horizon would move the
   underlying rate, and on this evidence it would move it further than any reminder.
   Worth costing separately.
3. **Get three fields the analysis needs and does not have.** Appointment time of day,
   appointment specialty, and a real clinic identifier. Without them we cannot tell
   whether the catchment differences below are clinic problems or population problems.

---

## What would change my mind

- If the randomised test shows a reminder effect below about 1.5 percentage points,
  Option C stops paying for itself and only the SMS-only option survives.
- If the true cost of a missed appointment is below roughly R$25, no option in the
  table is worth funding and the correct answer is overbooking policy instead.
- If missed appointments cluster in specialties where slots are easily backfilled, the
  loss is much smaller than modelled and this is a scheduling question, not a patient
  behaviour question.

---

### Sources and limits

Analysis is built on the public medical appointment dataset from the municipal health
system of Vitoria, Espirito Santo, Brazil, covering 29 April to 8 June 2016. The
dataset contains no financial fields, so every currency figure originates in the
assumptions sheet of the attached workbook and is illustrative until replaced with a
real cost base. Annual figures scale a 41-day window by 365/41 and therefore assume no
seasonality, which is the weakest assumption in the model. Full method, exclusions and
limitations: `docs/data_quality.md`. All code: this repository.
