# Business brief

Cutting clinic no-shows and recovering capacity

## The decision

The clinic has a fixed quarterly budget for contacting patients before their
appointment. Which appointments get contacted, through which channel, and how
much usable capacity does that recover?

One appointment in five is booked, staffed and then not used. The question is
not whether to send reminders. It is who to spend a finite reminder budget on,
and what the clinic can afford to pay per appointment contacted before the
programme stops paying for itself.

Three options are on the table:

- **A.** Reminders only, to the appointments most likely to be missed
- **B.** Reminders plus a staffed phone call to everyone targeted
- **C.** Reminders to the targeted group, plus phone calls restricted to the
  highest-risk tier

## The decision maker

Director of Outpatient Operations. She owns the appointment book, the reminder
budget and the clinic's utilisation target.

She does not control clinical staffing levels or referral inflow, so any
recommendation resting on either is outside what she can act on. That
constraint is why the analysis ends in a contact rule rather than in a capacity
plan.

## The deadline

Before the next quarter's operating budget is set. The recommendation has to
name a spend figure and say what it buys.

## The cost of being wrong

**Contact everyone.** Roughly four in five of those appointments would have
been attended anyway, so most of the budget buys nothing. Option B is this
failure priced out: it returns 1.3 times its cost, barely clearing break-even.

**Contact no one.** Every missed appointment is a clinician paid to sit idle
and a patient further down the waiting list who could have had the slot. At
20.2 percent across 110,516 appointments in 41 days, that is roughly 66,000
clinical hours a year on the stated assumption of twenty minutes per
appointment.

**Contact the wrong people.** Both costs at once, plus the credibility damage
of a programme that reports no measurable change and gets cut before it can be
evaluated properly.

The asymmetry matters. Under-contacting wastes capacity the clinic has already
paid for; over-contacting wastes a much smaller marginal amount per message.
That asymmetry is why the recommended cut-off sits where it does.

## Sub-questions

1. What is the baseline no-show rate, and is it stable across the period?
2. How does lead time, the gap between booking and appointment, relate to
   attendance?
3. Does the SMS reminder field predict attendance once lead time is held
   constant?
4. Which patient characteristics carry attendance risk that lead time does not
   already explain?
5. How concentrated is the problem? What share of missed appointments comes
   from what share of bookings?
6. Are repeat non-attenders identifiable before the appointment rather than
   after?
7. What is a recovered slot worth, and what can the clinic afford to spend per
   appointment contacted?

## The constraint that shapes every answer

The SMS reminder was not assigned at random. It went to appointments booked
further in advance, and lead time is itself the strongest driver of
non-attendance. No short-notice booking in this dataset ever received one.

This data can therefore rank appointments by the risk of not being attended. It
cannot measure how much a reminder reduces that risk.

That is a limit, not a dead end. Rather than claim a reminder effect, the
analysis reports the **break-even effectiveness**: the minimum reduction in
no-shows a programme would have to achieve for the spend to pay for itself at a
given budget. That figure is then set against published trial evidence, which
is cited rather than asserted.

A recommendation that says "this pays for itself if reminders work at least
this well, and here is what the literature reports they achieve" is defensible.
One that says "reminders cut no-shows by X percent in our data" is not, and
would not survive the first competent question.

## Success metrics

The analysis is finished when it can produce:

1. A contact rule the clinic can apply to a new appointment at the moment it is
   booked, with a defined cut-off
2. Expected missed appointments prevented a year at the chosen budget
3. Cost per prevented appointment, and net annual benefit
4. The break-even reminder effectiveness, with the published comparison
5. A sensitivity view showing where the case stops paying

## Scope

**In scope.** The appointment book: who is likely not to attend, when, and what
contacting them is worth.

**Out of scope.** Clinical outcomes of missed appointments. Staffing levels.
Referral volume. Anything requiring patient contact details, which are not in
the data and would not be publishable if they were.

## Limitations accepted at the outset

1. **No money in the data.** No appointment cost, revenue, staff cost or clinic
   capacity. Every financial figure is a declared assumption held in one place
   and exposed as a slider on the dashboard.
2. **SMS assignment is not random**, as set out above.
3. **No appointment time.** The appointment date carries no time component, so
   time of day, session and slot cannot be analysed. Everything lands at day
   level.
4. **One city, 41 days.** Vitoria, Espirito Santo, Brazil, 29 April to 8 June
   2016. Annual figures scale that window by 365/41 and therefore assume no
   seasonality. This is the single weakest assumption in the case.
5. **No appointment type.** A dermatology follow-up and an oncology appointment
   are indistinguishable, so the cost of a missed slot is treated as uniform
   when it certainly is not.
