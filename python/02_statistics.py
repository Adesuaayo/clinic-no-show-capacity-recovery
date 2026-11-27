"""
02_statistics.py
Statistical layer for the no-show analysis.

Three jobs:
  1. Test which booking-time attributes are associated with no-show.
  2. Resolve the SMS confound properly (Simpson's paradox), and report an
     ADJUSTED association, clearly labelled as observational not causal.
  3. Fit and validate a booking-time risk score, and measure how many
     no-shows are captured in the top 20 percent of predicted risk.
     That capture rate is the input to the intervention business case.

Run from the project root:
    python python/02_statistics.py
"""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
(OUT / "tables").mkdir(parents=True, exist_ok=True)

pd.set_option("display.width", 160)
results = {}


def line(title):
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


con = duckdb.connect(str(ROOT / "data" / "noshow.duckdb"), read_only=True)
df = con.sql("SELECT * FROM marts.fct_appointments").df()
con.close()
print(f"Loaded {len(df):,} appointments")


# ---------------------------------------------------------------------
# 1. Chi-square association tests
# ---------------------------------------------------------------------
line("1. CHI-SQUARE TESTS OF ASSOCIATION WITH NO-SHOW")

cat_vars = [
    "lead_time_band", "age_band", "gender", "sms_received",
    "welfare_enrolled", "hypertension", "diabetes", "alcoholism",
    "has_handicap", "has_prior_no_show", "appointment_dow_name",
]

rows = []
for v in cat_vars:
    ct = pd.crosstab(df[v], df["is_no_show"])
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    n = ct.values.sum()
    cramers_v = np.sqrt(chi2 / (n * (min(ct.shape) - 1)))
    rows.append({
        "variable": v, "chi2": round(chi2, 1), "dof": dof,
        "p_value": p, "cramers_v": round(cramers_v, 4),
        "significant_at_0.05": p < 0.05,
    })

chi_df = pd.DataFrame(rows).sort_values("cramers_v", ascending=False)
chi_df["p_value"] = chi_df["p_value"].apply(lambda p: f"{p:.3e}" if p < 1e-4 else round(p, 5))
print(chi_df.to_string(index=False))
chi_df.to_csv(OUT / "tables" / "stat_chi_square.csv", index=False)
print("\nNote: with n=110k almost everything is 'significant'. Cramer's V is the")
print("column that matters. It measures how LARGE the association is, not")
print("whether it is detectable. Anything under about 0.05 is noise in practice.")


# ---------------------------------------------------------------------
# 2. The SMS confound
# ---------------------------------------------------------------------
line("2. THE SMS CONFOUND")

naive = df.groupby("sms_received")["is_no_show"].agg(["mean", "size"])
print("Naive comparison:")
print(f"  No SMS : {naive.loc[0,'mean']*100:.2f}% no-show  (n={naive.loc[0,'size']:,})")
print(f"  SMS    : {naive.loc[1,'mean']*100:.2f}% no-show  (n={naive.loc[1,'size']:,})")
print(f"  Naive difference: {(naive.loc[1,'mean']-naive.loc[0,'mean'])*100:+.2f} pp")
print("\nThis is the finding almost every published version of this project stops at.")

print("\nWhy it is wrong. SMS assignment is a function of lead time:")
assign = df.groupby("lead_time_band").agg(
    appointments=("appointment_id", "size"),
    pct_sms=("sms_received", lambda s: round(s.mean() * 100, 1)),
    mean_lead=("lead_time_days", "mean"),
).sort_values("mean_lead")
print(assign.to_string())
print("\nNobody booking at short notice receives an SMS, and short-notice")
print("bookings are the ones people actually attend. The SMS group is")
print("structurally the harder group.")

# Mantel-Haenszel style stratified estimate
print("\nStratified comparison, within lead-time bands:")
strat_rows = []
for band, g in df[df["lead_time_days"] >= 3].groupby("lead_time_band"):
    a = g[g.sms_received == 1]["is_no_show"]
    b = g[g.sms_received == 0]["is_no_show"]
    if len(a) < 100 or len(b) < 100:
        continue
    diff = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    z = diff / se
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    strat_rows.append({
        "lead_time_band": band, "n_sms": len(a), "n_no_sms": len(b),
        "rate_sms_pct": round(a.mean() * 100, 2),
        "rate_no_sms_pct": round(b.mean() * 100, 2),
        "diff_pp": round(diff * 100, 2),
        "ci_low_pp": round((diff - 1.96 * se) * 100, 2),
        "ci_high_pp": round((diff + 1.96 * se) * 100, 2),
        "p_value": f"{p:.3e}" if p < 1e-4 else round(p, 5),
    })
strat = pd.DataFrame(strat_rows)
print(strat.to_string(index=False))
strat.to_csv(OUT / "tables" / "stat_sms_stratified.csv", index=False)
print("\nThe sign flips in every single stratum. This is Simpson's paradox.")
results["sms_naive_diff_pp"] = round((naive.loc[1, "mean"] - naive.loc[0, "mean"]) * 100, 2)
results["sms_stratified_diff_pp"] = round(strat["diff_pp"].mean(), 2)


# ---------------------------------------------------------------------
# 3. Logistic regression with odds ratios
# ---------------------------------------------------------------------
line("3. LOGISTIC REGRESSION (ADJUSTED ODDS RATIOS)")

model_df = df[df["lead_time_days"] >= 3].copy()  # restrict to the population where SMS is actually assignable
print(f"Restricted to appointments booked 3+ days ahead (n={len(model_df):,}),")
print("because SMS is never sent below that threshold. Comparing inside the")
print("population that could have received the treatment is the whole point.")

model_df["log_lead_time"] = np.log1p(model_df["lead_time_days"])
model_df["age_scaled"] = model_df["age"] / 10

X = pd.DataFrame({
    "sms_received": model_df["sms_received"],
    "log_lead_time": model_df["log_lead_time"],
    "age_scaled": model_df["age_scaled"],
    "has_prior_no_show": model_df["has_prior_no_show"],
    "prior_appointments": np.minimum(model_df["prior_appointments"], 10),
    "welfare_enrolled": model_df["welfare_enrolled"],
    "hypertension": model_df["hypertension"],
    "diabetes": model_df["diabetes"],
    "alcoholism": model_df["alcoholism"],
    "has_handicap": model_df["has_handicap"],
    "is_female": (model_df["gender"] == "F").astype(int),
})
X = sm.add_constant(X)
y = model_df["is_no_show"]

logit = sm.Logit(y, X).fit(disp=False)

or_df = pd.DataFrame({
    "coef": logit.params,
    "odds_ratio": np.exp(logit.params),
    "ci_low": np.exp(logit.conf_int()[0]),
    "ci_high": np.exp(logit.conf_int()[1]),
    "p_value": logit.pvalues,
}).round(4)
or_df["p_value"] = or_df["p_value"].apply(lambda p: f"{p:.3e}" if p < 1e-4 else round(p, 5))
print()
print(or_df.to_string())
or_df.to_csv(OUT / "tables" / "stat_logit_odds_ratios.csv")

sms_or = np.exp(logit.params["sms_received"])
sms_lo = np.exp(logit.conf_int().loc["sms_received", 0])
sms_hi = np.exp(logit.conf_int().loc["sms_received", 1])
print(f"\nAdjusted odds ratio for SMS: {sms_or:.3f} (95% CI {sms_lo:.3f} to {sms_hi:.3f})")
print(f"Pseudo R-squared: {logit.prsquared:.4f}")
print("\nInterpretation and its limits: after adjusting for lead time, age,")
print("prior no-show history and comorbidities, receiving an SMS is associated")
print("with roughly {:.0f}% lower odds of not attending. Assignment was NOT".format((1 - sms_or) * 100))
print("randomised, so this is an association. It is strong enough to justify")
print("running a randomised test, not strong enough to justify claiming a")
print("causal effect in a board paper.")
results["sms_adjusted_or"] = round(float(sms_or), 3)
results["sms_adjusted_or_ci"] = [round(float(sms_lo), 3), round(float(sms_hi), 3)]
results["logit_pseudo_r2"] = round(float(logit.prsquared), 4)


# ---------------------------------------------------------------------
# 4. Booking-time risk score, validated out of sample
# ---------------------------------------------------------------------
line("4. BOOKING-TIME RISK SCORE (OUT-OF-SAMPLE VALIDATION)")

feat = pd.DataFrame({
    "log_lead_time": np.log1p(df["lead_time_days"]),
    "same_day": (df["lead_time_days"] == 0).astype(int),
    "age_scaled": df["age"] / 10,
    "has_prior_no_show": df["has_prior_no_show"],
    "prior_no_shows": np.minimum(df["prior_no_shows"], 5),
    "prior_appointments": np.minimum(df["prior_appointments"], 10),
    "welfare_enrolled": df["welfare_enrolled"],
    "sms_received": df["sms_received"],
    "is_female": (df["gender"] == "F").astype(int),
    "chronic_condition_count": df["chronic_condition_count"],
    "dow": df["appointment_dow"],
})
target = df["is_no_show"]

X_tr, X_te, y_tr, y_te = train_test_split(
    feat, target, test_size=0.30, random_state=42, stratify=target
)
clf = LogisticRegression(max_iter=1000, C=1.0)
clf.fit(X_tr, y_tr)

p_te = clf.predict_proba(X_te)[:, 1]
auc = roc_auc_score(y_te, p_te)
print(f"Test-set ROC AUC: {auc:.4f}")
print("This is a deliberately modest number and it is reported honestly.")
print("No-show is mostly driven by things this dataset does not observe")
print("(transport, work, illness, whether the patient was reachable).")
print("A model that claimed 0.95 here would be leaking.")

# Decile lift
dec = pd.DataFrame({"p": p_te, "y": y_te.values})
dec["decile"] = pd.qcut(dec["p"], 10, labels=False, duplicates="drop")
lift = dec.groupby("decile").agg(
    appointments=("y", "size"),
    no_shows=("y", "sum"),
    actual_rate_pct=("y", lambda s: round(s.mean() * 100, 2)),
    mean_predicted_pct=("p", lambda s: round(s.mean() * 100, 2)),
).sort_index(ascending=False)
lift["pct_of_all_no_shows"] = (lift["no_shows"] / lift["no_shows"].sum() * 100).round(1)
lift["cumulative_pct_captured"] = lift["pct_of_all_no_shows"].cumsum().round(1)
lift.index = [f"Decile {10-i}" for i in range(len(lift))]
print("\nRisk deciles on held-out data (Decile 10 = highest predicted risk):")
print(lift.to_string())
lift.to_csv(OUT / "tables" / "stat_risk_deciles.csv")

top20_capture = float(lift["pct_of_all_no_shows"].iloc[:2].sum())
top20_rate = float(dec[dec.decile >= 8]["y"].mean() * 100)
base_rate = float(y_te.mean() * 100)
print(f"\nTop 20% of appointments by predicted risk contain {top20_capture:.1f}% of all no-shows.")
print(f"No-show rate in that top 20%: {top20_rate:.1f}% versus {base_rate:.1f}% baseline "
      f"(lift {top20_rate/base_rate:.2f}x).")
print("\nThat capture rate is the number the intervention business case runs on.")

results["auc"] = round(float(auc), 4)
results["top20_capture_pct"] = round(top20_capture, 1)
results["top20_rate_pct"] = round(top20_rate, 1)
results["base_rate_pct"] = round(base_rate, 2)
results["lift"] = round(top20_rate / base_rate, 2)

coef = pd.DataFrame({
    "feature": feat.columns,
    "coefficient": clf.coef_[0].round(4),
    "odds_ratio": np.exp(clf.coef_[0]).round(4),
}).sort_values("coefficient", key=abs, ascending=False)
print("\nFeature weights:")
print(coef.to_string(index=False))
coef.to_csv(OUT / "tables" / "stat_risk_model_coefficients.csv", index=False)

with open(OUT / "tables" / "stat_key_results.json", "w") as f:
    json.dump(results, f, indent=2)
print(f"\nKey results written to {OUT/'tables'/'stat_key_results.json'}")
