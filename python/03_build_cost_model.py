"""
03_build_cost_model.py
Builds excel/no_show_cost_model.xlsx.

Design rules followed:
  - Every input is a labelled cell in blue. Nothing is hardcoded inside a formula.
  - Three scenarios (Low / Base / High) driven by one selector cell.
  - Every analytical figure on the Data sheet is traceable to a query in
    outputs/tables/, named in the Source column.
  - Cost assumptions are illustrative and are labelled as such. They are the
    reader's to change, which is the entire point of shipping the model.

Run from the project root:
    python python/03_build_cost_model.py
"""

import json
import re
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
TBL = ROOT / "outputs" / "tables"
OUT = ROOT / "excel" / "no_show_cost_model.xlsx"
OUT.parent.mkdir(exist_ok=True)

# ---------------------------------------------------------------- inputs
key = json.loads((TBL / "stat_key_results.json").read_text())
head = pd.read_csv(TBL / "q0_headline.csv").iloc[0]

WINDOW_DAYS = (pd.to_datetime(head["last_appointment"]) - pd.to_datetime(head["first_appointment"])).days + 1
APPTS = int(head["appointments"])
NO_SHOWS = int(head["no_shows"])
NO_SHOW_RATE = float(head["no_show_rate_pct"]) / 100

strat = pd.read_csv(TBL / "stat_sms_stratified.csv")
SMS_EFFECT_PP = float(strat["diff_pp"].mean())          # average stratified difference
TOP20_CAPTURE = float(key["top20_capture_pct"]) / 100
TOP20_RATE = float(key["top20_rate_pct"]) / 100

# ---------------------------------------------------------------- styling
FONT = "Arial"
BLUE = Font(name=FONT, size=10, color="0000FF")
BLACK = Font(name=FONT, size=10)
GREEN = Font(name=FONT, size=10, color="008000")
BOLD = Font(name=FONT, size=10, bold=True)
TITLE = Font(name=FONT, size=13, bold=True, color="1F3864")
SUB = Font(name=FONT, size=9, italic=True, color="595959")
HDR = Font(name=FONT, size=10, bold=True, color="FFFFFF")

HDR_FILL = PatternFill("solid", fgColor="1F3864")
YEL = PatternFill("solid", fgColor="FFFF00")
GREY = PatternFill("solid", fgColor="F2F2F2")

THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

CUR = 'R$ #,##0;(R$ #,##0);-'
CUR2 = 'R$ #,##0.00;(R$ #,##0.00);-'
NUM = '#,##0;(#,##0);-'
PCT = '0.0%'
PCT2 = '0.00%'

wb = Workbook()


def header_row(ws, row, labels, widths=None):
    for i, lab in enumerate(labels, start=1):
        c = ws.cell(row=row, column=i, value=lab)
        c.font = HDR
        c.fill = HDR_FILL
        c.border = BOX
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w


def title_block(ws, title, subtitle):
    ws["A1"] = title
    ws["A1"].font = TITLE
    ws["A2"] = subtitle
    ws["A2"].font = SUB


# =====================================================================
# README
# =====================================================================
ws = wb.active
ws.title = "README"
ws.column_dimensions["A"].width = 22
ws.column_dimensions["B"].width = 105

title_block(ws, "Clinic No-Show Revenue Recovery Model",
            "Companion model to the appointment no-show analysis. All figures recalculate.")

rows = [
    ("", ""),
    ("Purpose", "Convert an observed no-show rate into an annual cost, then test whether a "
                "targeted reminder intervention is worth funding."),
    ("How to use it", "Change the yellow cell on the Assumptions sheet to switch scenario "
                      "(Low / Base / High). Change any blue cell to test your own numbers. "
                      "Everything downstream updates."),
    ("", ""),
    ("Cell colour legend", ""),
    ("  Blue text", "Hardcoded input. You are meant to change these."),
    ("  Black text", "Formula. Do not overwrite."),
    ("  Green text", "Link to another sheet in this workbook."),
    ("  Yellow fill", "Key lever. Start here."),
    ("", ""),
    ("Data sheet", "Every analytical figure is an output of the SQL and Python pipeline in "
                   "this repository, with the source query named. Nothing on that sheet is invented."),
    ("Cost assumptions", "ILLUSTRATIVE. The dataset contains no financial fields whatsoever. "
                         "The cost figures are placeholders chosen to be plausible for a Brazilian "
                         "public outpatient system and are stated in Brazilian reais. Replace them "
                         "with your own cost base before quoting any number from this model."),
    ("", ""),
    ("Sheets", "Assumptions -> Data -> LossModel -> Intervention -> Sensitivity"),
]
r = 4
for a, b in rows:
    ws.cell(row=r, column=1, value=a).font = BOLD if a and not a.startswith("  ") else BLACK
    c = ws.cell(row=r, column=2, value=b)
    c.font = BLACK
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[r].height = 30 if len(b) > 90 else 15
    r += 1

# =====================================================================
# Data (analysis outputs)
# =====================================================================
ws = wb.create_sheet("Data")
title_block(ws, "Analysis Outputs",
            "Produced by sql/04_analysis.sql and python/02_statistics.py. Do not edit by hand.")
header_row(ws, 4, ["Metric", "Value", "Unit", "Source query"], [42, 16, 14, 40])

data_rows = [
    ("Appointments in observation window", APPTS, "count", "q0_headline"),
    ("Distinct patients", int(head["patients"]), "count", "q0_headline"),
    ("No-shows in window", NO_SHOWS, "count", "q0_headline"),
    ("Observed no-show rate", NO_SHOW_RATE, "rate", "q0_headline"),
    ("Observation window length", WINDOW_DAYS, "days", "q0_headline"),
    ("Share of no-shows in top 20% risk", TOP20_CAPTURE, "rate", "stat_risk_deciles"),
    ("No-show rate within top 20% risk", TOP20_RATE, "rate", "stat_risk_deciles"),
    ("SMS effect, stratified average", SMS_EFFECT_PP / 100, "pp (as rate)", "stat_sms_stratified"),
    ("SMS adjusted odds ratio", key["sms_adjusted_or"], "ratio", "stat_logit_odds_ratios"),
    ("Risk model test AUC", key["auc"], "ratio", "stat_key_results"),
]
r = 5
for name, val, unit, src in data_rows:
    ws.cell(row=r, column=1, value=name).font = BLACK
    c = ws.cell(row=r, column=2, value=val)
    c.font = BLACK
    c.number_format = PCT2 if unit == "rate" else (NUM if unit in ("count", "days") else "0.000")
    ws.cell(row=r, column=3, value=unit).font = BLACK
    ws.cell(row=r, column=4, value=src).font = BLACK
    for col in range(1, 5):
        ws.cell(row=r, column=col).border = BOX
    r += 1

ws.cell(row=r + 1, column=1, value="Note: the SMS effect is an observational association, not a "
                                   "measured causal effect. See the memo for the caveat in full.").font = SUB

DATA = {name: f"Data!$B${5+i}" for i, (name, *_rest) in enumerate(data_rows)}

# =====================================================================
# Assumptions
# =====================================================================
ws = wb.create_sheet("Assumptions")
title_block(ws, "Assumptions and Scenario Selector",
            "Blue cells are inputs. Change the yellow cell to switch scenario.")

ws["A4"] = "Scenario"
ws["A4"].font = BOLD
ws["B4"] = "Base"
ws["B4"].font = BLUE
ws["B4"].fill = YEL
ws["B4"].border = BOX
ws["C4"] = "<- type Low, Base or High"
ws["C4"].font = SUB

header_row(ws, 6, ["Assumption", "Low", "Base", "High", "Selected", "Unit", "Basis"],
           [40, 12, 12, 12, 14, 16, 52])

assump = [
    ("Cost per unfilled appointment slot", 35, 60, 95, CUR2, "R$ per slot",
     "ILLUSTRATIVE. Staff time plus facility overhead for a 20-minute outpatient slot."),
    ("Downstream cost of delayed care", 10, 25, 50, CUR2, "R$ per no-show",
     "ILLUSTRATIVE. Proxy for care escalation when a visit is missed."),
    ("Share of freed slots that can be refilled", 0.20, 0.35, 0.50, PCT, "% of slots",
     "ILLUSTRATIVE. A no-show only costs the full slot value if it cannot be backfilled."),
    ("Cost per SMS reminder", 0.05, 0.08, 0.15, CUR2, "R$ per message",
     "ILLUSTRATIVE. Bulk SMS gateway pricing."),
    ("Cost per outbound confirmation call", 2.00, 3.50, 6.00, CUR2, "R$ per call",
     "ILLUSTRATIVE. Roughly 2 minutes of clerk time plus telephony."),
    ("Calls answered / reached", 0.45, 0.60, 0.75, PCT, "% of attempts",
     "ILLUSTRATIVE. Contact rate for outbound calls to public clinic patients."),
    ("Absolute no-show reduction, SMS", 0.030, 0.050, 0.070, PCT, "percentage points",
     "From stratified analysis (average -5.7pp). Low case discounts it for confounding."),
    ("Additional reduction, call on top of SMS", 0.020, 0.040, 0.060, PCT, "percentage points",
     "ILLUSTRATIVE. External literature on live confirmation calls. Not measured here."),
    ("Targeted share of appointments", 0.20, 0.20, 0.20, PCT, "% of bookings",
     "Fixed at the top-risk quintile so the model matches the validated capture rate."),
]

r = 7
ASM = {}
for name, lo, base, hi, fmt, unit, basis in assump:
    ws.cell(row=r, column=1, value=name).font = BLACK
    for j, v in enumerate([lo, base, hi], start=2):
        c = ws.cell(row=r, column=j, value=v)
        c.font = BLUE
        c.number_format = fmt
    sel = ws.cell(row=r, column=5,
                  value=f'=INDEX(B{r}:D{r},MATCH($B$4,$B$6:$D$6,0))')
    sel.font = BOLD
    sel.number_format = fmt
    ws.cell(row=r, column=6, value=unit).font = BLACK
    bc = ws.cell(row=r, column=7, value=basis)
    bc.font = SUB
    bc.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[r].height = 28
    for col in range(1, 8):
        ws.cell(row=r, column=col).border = BOX
    ASM[name] = f"Assumptions!$E${r}"
    r += 1

# The MATCH above needs the header labels Low/Base/High in B6:D6, which header_row wrote.
ws.cell(row=r + 1, column=1,
        value="Every cost figure above is illustrative. The source dataset contains no "
              "financial data. Replace with your own cost base before use.").font = SUB

# =====================================================================
# LossModel
# =====================================================================
def build_sheet(ws, spec):
    """Two-pass writer: assign rows first, then resolve {placeholders} to cells.

    Hardcoding row numbers inside formula strings is the single commonest
    silent error in a spreadsheet build. Resolving them from a key map means
    inserting a line can never break a downstream reference.
    """
    rows, r = {}, 5
    for item in spec:
        if item[0] is None:
            r += 1
            continue
        rows[item[0]] = r
        r += 1

    r = 5
    for item in spec:
        if item[0] is None:
            r += 1
            continue
        key_, name, formula, fmt, unit, calc = item
        formula = re.sub(r"\{(\w+)\}", lambda m: f"B{rows[m.group(1)]}", formula)
        c1 = ws.cell(row=r, column=1, value=name)
        c1.font = BOLD if name.isupper() else BLACK
        c2 = ws.cell(row=r, column=2, value=formula)
        c2.font = BOLD if name.isupper() else BLACK
        c2.number_format = fmt
        if name.isupper():
            c1.fill = GREY
            c2.fill = GREY
        ws.cell(row=r, column=3, value=unit).font = BLACK
        ws.cell(row=r, column=4, value=calc).font = SUB
        for col in range(1, 5):
            ws.cell(row=r, column=col).border = BOX
        r += 1
    return {k: f"{ws.title}!$B${v}" for k, v in rows.items()}, r


ws = wb.create_sheet("LossModel")
title_block(ws, "Annual Cost of Non-Attendance",
            "Scales the observed window to a full year and prices the loss.")
header_row(ws, 4, ["Line", "Value", "Unit", "Calculation"], [46, 18, 16, 56])

loss_spec = [
    ("appts_window", "Appointments in observation window", f"={DATA['Appointments in observation window']}", NUM, "count", "From Data sheet"),
    ("window_days", "Observation window length", f"={DATA['Observation window length']}", NUM, "days", "From Data sheet"),
    ("ann_factor", "Annualisation factor", "=365/{window_days}", "0.00", "x", "365 / window length"),
    ("ann_volume", "Annualised appointment volume", "={appts_window}*{ann_factor}", NUM, "appointments/yr", "Window volume x factor"),
    (None, None, None, None, None, None),
    ("ns_rate", "Observed no-show rate", f"={DATA['Observed no-show rate']}", PCT2, "rate", "From Data sheet"),
    ("ann_noshows", "Annualised no-shows", "={ann_volume}*{ns_rate}", NUM, "no-shows/yr", "Volume x rate"),
    (None, None, None, None, None, None),
    ("slot_cost", "Cost per unfilled slot", f"={ASM['Cost per unfilled appointment slot']}", CUR2, "R$", "Selected scenario"),
    ("refill", "Share of slots refillable", f"={ASM['Share of freed slots that can be refilled']}", PCT, "rate", "Selected scenario"),
    ("slot_loss", "Effective slot loss per no-show", "={slot_cost}*(1-{refill})", CUR2, "R$", "Slot cost x (1 - refill rate)"),
    ("downstream", "Downstream cost of delayed care", f"={ASM['Downstream cost of delayed care']}", CUR2, "R$", "Selected scenario"),
    ("cost_each", "Total cost per no-show", "={slot_loss}+{downstream}", CUR2, "R$", "Slot loss + downstream cost"),
    (None, None, None, None, None, None),
    ("annual_cost", "ANNUAL COST OF NON-ATTENDANCE", "={ann_noshows}*{cost_each}", CUR, "R$/yr", "Annual no-shows x cost each"),
    ("hours_lost", "Annual clinical hours lost", "={ann_noshows}*20/60", NUM, "hours/yr", "20-minute slots, converted to hours"),
]
LOSS, _ = build_sheet(ws, loss_spec)

# =====================================================================
# Intervention
# =====================================================================
ws = wb.create_sheet("Intervention")
title_block(ws, "Targeted Reminder Intervention: Business Case",
            "Applies reminders only to the top-risk 20% identified by the booking-time model.")
header_row(ws, 4, ["Line", "Value", "Unit", "Calculation"], [46, 18, 18, 56])

iv_spec = [
    ("ann_volume", "Annualised appointment volume", f"={LOSS['ann_volume']}", NUM, "appointments/yr", "From LossModel"),
    ("target_share", "Targeted share (top risk quintile)", f"={ASM['Targeted share of appointments']}", PCT, "rate", "Assumptions"),
    ("target_appts", "Targeted appointments", "={ann_volume}*{target_share}", NUM, "appointments/yr", "Volume x targeted share"),
    (None, None, None, None, None, None),
    ("capture", "Share of all no-shows captured in target", f"={DATA['Share of no-shows in top 20% risk']}", PCT2, "rate", "Validated out of sample"),
    ("ns_in_target", "Annual no-shows inside target group", f"={LOSS['ann_noshows']}*{{capture}}", NUM, "no-shows/yr", "Annual no-shows x capture rate"),
    ("target_rate", "Baseline no-show rate in target group", f"={DATA['No-show rate within top 20% risk']}", PCT2, "rate", "Validated out of sample"),
    (None, None, None, None, None, None),
    ("sms_effect", "SMS effect (absolute reduction)", f"={ASM['Absolute no-show reduction, SMS']}", PCT, "pp", "Assumptions"),
    ("call_effect", "Call effect, incremental", f"={ASM['Additional reduction, call on top of SMS']}", PCT, "pp", "Assumptions"),
    ("reach", "Call reach rate", f"={ASM['Calls answered / reached']}", PCT, "rate", "Assumptions"),
    ("combined", "Effective combined reduction", "={sms_effect}+{call_effect}*{reach}", PCT2, "pp", "SMS effect + call effect x reach rate"),
    (None, None, None, None, None, None),
    ("prevented", "No-shows prevented per year", "={target_appts}*{combined}", NUM, "no-shows/yr", "Targeted appointments x reduction"),
    ("value_each", "Value per no-show prevented", f"={LOSS['cost_each']}", CUR2, "R$", "From LossModel"),
    ("gross", "GROSS ANNUAL BENEFIT", "={prevented}*{value_each}", CUR, "R$/yr", "Prevented x value each"),
    (None, None, None, None, None, None),
    ("sms_cost", "Cost per SMS", f"={ASM['Cost per SMS reminder']}", CUR2, "R$", "Assumptions"),
    ("call_cost", "Cost per call attempt", f"={ASM['Cost per outbound confirmation call']}", CUR2, "R$", "Assumptions"),
    ("ann_sms", "Annual SMS cost", "={target_appts}*{sms_cost}", CUR, "R$/yr", "One SMS per targeted appointment"),
    ("ann_call", "Annual call cost", "={target_appts}*{call_cost}", CUR, "R$/yr", "One call attempt per targeted appointment"),
    ("prog_cost", "TOTAL ANNUAL PROGRAMME COST", "={ann_sms}+{ann_call}", CUR, "R$/yr", "SMS + call cost"),
    (None, None, None, None, None, None),
    ("net", "NET ANNUAL BENEFIT", "={gross}-{prog_cost}", CUR, "R$/yr", "Gross benefit less programme cost"),
    ("roi", "Return per R$1 spent", "=IFERROR({gross}/{prog_cost},0)", "0.0x", "x", "Gross benefit / programme cost"),
    ("sys_reduction", "Reduction in system-wide no-show rate", "=IFERROR({prevented}/{ann_volume},0)", PCT2, "pp", "Prevented / total volume"),
]
IV, last_r = build_sheet(ws, iv_spec)

ws.cell(row=last_r + 1, column=1,
        value="Break-even test: the programme pays for itself as long as the combined "
              "reduction exceeds the level at which net annual benefit reaches zero. "
              "See the Sensitivity sheet.").font = SUB

# =====================================================================
# Options comparison
# =====================================================================
ws = wb.create_sheet("Options")
title_block(ws, "Intervention Options Compared",
            "Three ways to spend the reminder budget. Same evidence, different targeting.")

tier1 = pd.read_csv(TBL / "q7_risk_concentration.csv")
t1 = tier1[tier1["risk_tier"] == "Tier 1 high"].iloc[0]
ws["A3"] = (f"Tier 1 = repeat no-show history AND booked 8+ days ahead: "
            f"{t1['pct_of_appointments']}% of appointments, {t1['pct_of_no_shows']}% of no-shows, "
            f"{t1['no_show_rate_pct']}% no-show rate. Source: q7_risk_concentration.")
ws["A3"].font = SUB

header_row(ws, 5, ["Line", "A: SMS only (top 20%)", "B: SMS + calls (top 20%)",
                   "C: SMS top 20% + calls Tier 1 only", "Unit"], [40, 22, 24, 30, 16])

ws.cell(row=6, column=1, value="Tier 1 share of appointments").font = BLACK
c = ws.cell(row=6, column=2, value=t1["pct_of_appointments"] / 100)
c.font = BLUE
c.number_format = PCT
ws.cell(row=6, column=5, value="rate").font = BLACK
T1SHARE = "$B$6"

opt_rows = [
    ("Appointments receiving SMS",
     f"={IV['target_appts']}", f"={IV['target_appts']}", f"={IV['target_appts']}", NUM, "per year"),
    ("Appointments receiving a call",
     "0", f"={IV['target_appts']}", f"={IV['ann_volume']}*{T1SHARE}", NUM, "per year"),
    ("No-shows prevented by SMS",
     f"=B8*{IV['sms_effect']}", f"=C8*{IV['sms_effect']}", f"=D8*{IV['sms_effect']}", NUM, "per year"),
    ("No-shows prevented by calls",
     "0", f"=C9*{IV['call_effect']}*{IV['reach']}", f"=D9*{IV['call_effect']}*{IV['reach']}", NUM, "per year"),
    ("Total no-shows prevented", "=B10+B11", "=C10+C11", "=D10+D11", NUM, "per year"),
    ("Gross benefit", f"=B12*{IV['value_each']}", f"=C12*{IV['value_each']}", f"=D12*{IV['value_each']}", CUR, "R$/yr"),
    ("SMS cost", f"=B8*{IV['sms_cost']}", f"=C8*{IV['sms_cost']}", f"=D8*{IV['sms_cost']}", CUR, "R$/yr"),
    ("Call cost", f"=B9*{IV['call_cost']}", f"=C9*{IV['call_cost']}", f"=D9*{IV['call_cost']}", CUR, "R$/yr"),
    ("Total cost", "=B14+B15", "=C14+C15", "=D14+D15", CUR, "R$/yr"),
    ("NET ANNUAL BENEFIT", "=B13-B16", "=C13-C16", "=D13-D16", CUR, "R$/yr"),
    ("Return per R$1 spent", "=IFERROR(B13/B16,0)", "=IFERROR(C13/C16,0)", "=IFERROR(D13/D16,0)", "0.0x", "x"),
]

r = 8
for name, a, b, c_, fmt, unit in opt_rows:
    c1 = ws.cell(row=r, column=1, value=name)
    c1.font = BOLD if name.isupper() else BLACK
    for j, f in enumerate([a, b, c_], start=2):
        cc = ws.cell(row=r, column=j, value=f)
        cc.number_format = fmt
        cc.font = BOLD if name.isupper() else BLACK
        if name.isupper():
            cc.fill = GREY
    if name.isupper():
        c1.fill = GREY
    ws.cell(row=r, column=5, value=unit).font = BLACK
    for col in range(1, 6):
        ws.cell(row=r, column=col).border = BOX
    r += 1

ws.cell(row=r + 1, column=1,
        value="Option C targets the expensive intervention (a human phone call) only at the "
              "small group where the no-show rate is high enough to justify it, and uses the "
              "cheap intervention (SMS) broadly. This is the recommendation in the memo.").font = SUB
ws.cell(row=r + 1, column=1).alignment = Alignment(wrap_text=True, vertical="top")

# =====================================================================
# Sensitivity
# =====================================================================
ws = wb.create_sheet("Sensitivity")
title_block(ws, "Sensitivity: Net Annual Benefit",
            "Rows = combined no-show reduction. Columns = cost per no-show. "
            "Both axes are the two assumptions the result is most exposed to.")

ws["A4"] = "Targeted appointments/yr"
ws["A4"].font = BOLD
ws["B4"] = f"={IV['target_appts']}"
ws["B4"].font = GREEN
ws["B4"].number_format = NUM

ws["A5"] = "Programme cost/yr"
ws["A5"].font = BOLD
ws["B5"] = f"={IV['prog_cost']}"
ws["B5"].font = GREEN
ws["B5"].number_format = CUR

reductions = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10]
costs = [20, 35, 50, 65, 80, 100, 130]

ws.cell(row=7, column=1, value="Reduction \\ Cost per no-show").font = HDR
ws.cell(row=7, column=1).fill = HDR_FILL
ws.cell(row=7, column=1).border = BOX
ws.column_dimensions["A"].width = 28
for j, cst in enumerate(costs, start=2):
    c = ws.cell(row=7, column=j, value=cst)
    c.font = HDR
    c.fill = HDR_FILL
    c.number_format = CUR
    c.border = BOX
    ws.column_dimensions[get_column_letter(j)].width = 14

for i, red in enumerate(reductions, start=8):
    rc = ws.cell(row=i, column=1, value=red)
    rc.font = BLUE
    rc.number_format = PCT
    rc.border = BOX
    for j in range(2, len(costs) + 2):
        col = get_column_letter(j)
        c = ws.cell(row=i, column=j, value=f"=$B$4*$A{i}*{col}$7-$B$5")
        c.number_format = CUR
        c.font = BLACK
        c.border = BOX

ws.cell(row=len(reductions) + 10, column=1,
        value="Negative cells are combinations where the programme loses money. "
              "The base case sits inside this grid, so a reader can see immediately "
              "how much the conclusion depends on assumptions rather than on data.").font = SUB

wb.save(OUT)
print(f"Written: {OUT}")
