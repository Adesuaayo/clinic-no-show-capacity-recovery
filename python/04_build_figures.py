"""
04_build_figures.py
Generates the figures used in the memo, the README and the dashboard.

Run from the project root:
    python python/04_build_figures.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TBL = ROOT / "outputs" / "tables"
FIG = ROOT / "outputs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

INK = "#1F3864"
ACCENT = "#C0504D"
MUTED = "#8C8C8C"
GRID = "#E6E6E6"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": GRID,
    "axes.labelcolor": "#404040",
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlecolor": INK,
    "xtick.color": "#595959",
    "ytick.color": "#595959",
    "figure.dpi": 130,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
})


def clean(ax, ygrid=True):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if ygrid:
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)


# ---------------------------------------------------------------- fig 1
# Lead time decay curve
d = pd.read_csv(TBL / "q1_lead_time_curve.csv")
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.plot(d.lead_time_days, d.no_show_rate_pct, color=INK, linewidth=2)
ax.scatter([0], d.loc[d.lead_time_days == 0, "no_show_rate_pct"], color=ACCENT, zorder=5, s=45)
ax.annotate("Same-day bookings: 4.7%",
            xy=(0, float(d.loc[d.lead_time_days == 0, "no_show_rate_pct"].iloc[0])),
            xytext=(8, 9), color=ACCENT,
            arrowprops=dict(arrowstyle="->", color=ACCENT, lw=1.2))
ax.axhline(20.19, color=MUTED, linestyle="--", linewidth=1)
ax.text(52, 21, "Overall 20.2%", color=MUTED, fontsize=9)
ax.set_xlabel("Days between booking and appointment")
ax.set_ylabel("No-show rate (%)")
ax.set_title("No-show rate rises sharply once an appointment is more than a day away")
clean(ax)
fig.savefig(FIG / "fig1_lead_time_curve.png")
plt.close(fig)

# ---------------------------------------------------------------- fig 2
# The SMS confound: naive vs stratified
naive = pd.read_csv(TBL / "q4a_sms_naive.csv")
strat = pd.read_csv(TBL / "stat_sms_stratified.csv")
_band_order = ["3-7 days", "8-14 days", "15-30 days", "31+ days"]
strat["_o"] = strat.lead_time_band.map({b: i for i, b in enumerate(_band_order)})
strat = strat.sort_values("_o").reset_index(drop=True)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2),
                               gridspec_kw={"width_ratios": [1, 1.6]})

ax1.bar(["No SMS", "SMS sent"], naive.no_show_rate_pct,
        color=[MUTED, ACCENT], width=0.55)
for i, v in enumerate(naive.no_show_rate_pct):
    ax1.text(i, v + 0.6, f"{v:.1f}%", ha="center", fontweight="bold", color=INK)
ax1.set_ylabel("No-show rate (%)")
ax1.set_ylim(0, 34)
ax1.set_title("Naive view:\nSMS looks harmful", fontsize=11)
clean(ax1)

x = range(len(strat))
w = 0.38
ax2.bar([i - w / 2 for i in x], strat.rate_no_sms_pct, w, label="No SMS", color=MUTED)
ax2.bar([i + w / 2 for i in x], strat.rate_sms_pct, w, label="SMS sent", color=INK)
ax2.set_xticks(list(x))
ax2.set_xticklabels(strat.lead_time_band)
ax2.set_ylabel("No-show rate (%)")
ax2.set_ylim(0, 48)
ax2.legend(frameon=False, loc="lower right", ncol=2, fontsize=9)
ax2.set_title("Within each lead-time band:\nSMS recipients attend more, every time", fontsize=11)
for i, (a, b) in enumerate(zip(strat.rate_no_sms_pct, strat.rate_sms_pct)):
    ax2.text(i, max(a, b) + 1.2, f"{b-a:+.1f}pp", ha="center", color=ACCENT,
             fontweight="bold", fontsize=9)
clean(ax2)
fig.suptitle("SMS reminders are not the problem. Booking lead time is.",
             fontsize=13, fontweight="bold", color=INK, y=1.03)
fig.savefig(FIG / "fig2_sms_confound.png")
plt.close(fig)

# ---------------------------------------------------------------- fig 3
# Risk decile capture
dec = pd.read_csv(TBL / "stat_risk_deciles.csv", index_col=0)
fig, ax = plt.subplots(figsize=(8, 4.2))
colors = [ACCENT if i < 2 else MUTED for i in range(len(dec))]
ax.bar(range(len(dec)), dec.actual_rate_pct, color=colors, width=0.65)
ax.set_xticks(range(len(dec)))
ax.set_xticklabels([s.replace("Decile ", "D") for s in dec.index], fontsize=9)
ax.axhline(20.19, color=INK, linestyle="--", linewidth=1)
ax.text(len(dec) - 3.4, 21.4, "Overall 20.2%", color=INK, fontsize=9)
ax.set_ylabel("Actual no-show rate (%)")
ax.set_xlabel("Predicted-risk decile, held-out test set (D10 = highest risk)")
ax.set_title("The top two risk deciles hold 37.6% of all no-shows")
for i, v in enumerate(dec.actual_rate_pct[:2]):
    ax.text(i, v + 0.9, f"{v:.1f}%", ha="center", fontweight="bold", color=ACCENT)
clean(ax)
fig.savefig(FIG / "fig3_risk_deciles.png")
plt.close(fig)

# ---------------------------------------------------------------- fig 4
# Patient history
hist = pd.read_csv(TBL / "q5_prior_history.csv")
order = ["Returning, no prior no-show", "First ever booking",
         "Returning, 1 prior no-show", "Returning, 2+ prior no-shows"]
hist = hist.set_index("patient_history").loc[order].reset_index()
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.barh(hist.patient_history, hist.no_show_rate_pct,
        color=[MUTED, MUTED, ACCENT, ACCENT], height=0.6)
for i, v in enumerate(hist.no_show_rate_pct):
    ax.text(v + 0.5, i, f"{v:.1f}%", va="center", fontweight="bold", color=INK, fontsize=9)
ax.invert_yaxis()
ax.set_xlabel("No-show rate (%)")
ax.set_xlim(0, 36)
ax.set_title("A patient's own history is the strongest single predictor")
clean(ax, ygrid=False)
ax.xaxis.grid(True, color=GRID, linewidth=0.8)
ax.set_axisbelow(True)
fig.savefig(FIG / "fig4_patient_history.png")
plt.close(fig)

print(f"Figures written to {FIG}")
for f in sorted(FIG.glob("*.png")):
    print("  ", f.name)
