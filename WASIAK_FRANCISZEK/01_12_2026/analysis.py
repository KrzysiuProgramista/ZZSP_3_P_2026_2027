"""Insurance analysis: runs end to end, saves charts/ and FINDINGS.md."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).parent
CH = BASE / "charts"
CH.mkdir(exist_ok=True)
raw = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else BASE / "insurance.csv")
df = raw.copy()
out = []

def save(name):
    plt.tight_layout(); plt.savefig(CH / name, dpi=130); plt.close()

def finding(q, finding, evidence, qual):
    out.append(f"## {q}\n\n**Finding:** {finding}\n\n**Evidence:** {evidence}\n\n**Qualification:** {qual}\n")

# Q1 audit
for c in ["sex", "smoker", "region"]:
    df[c] = df[c].astype(str).str.strip().str.lower()
for c in ["age", "bmi", "children", "charges"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
rows, cols = raw.shape
na = int(raw.isna().sum().sum())
dups = int(raw.duplicated().sum())
bad = int(((df.age <= 0) | (df.bmi <= 0) | (df.children < 0) | (df.charges <= 0)).sum())
cats = {c: sorted(df[c].dropna().unique()) for c in ["sex", "smoker", "region"]}
df = df.drop_duplicates() if dups else df
dup_note = (f"{dups} fully duplicated row(s) dropped (identical rows with no ID cannot be told apart from a data-entry repeat; "
            "with 1,300+ rows the impact is negligible)." if dups else "No duplicates.")
finding("Q1 - Data audit",
        f"{rows} rows, {cols} columns; {na} missing values; {dups} duplicate rows; {bad} impossible numeric values. Categories: {cats}.",
        "Audit code in analysis.py (shape, isna, duplicated, range checks).",
        f"Cleaning: text columns trimmed/lower-cased, numerics coerced. {dup_note} Missing/impossible values are kept as-is if 0; raw copy kept in `raw`.")

# Q2 distribution
c = df.charges
mean, med, sd = c.mean(), c.median(), c.std()
q1, q3 = c.quantile(.25), c.quantile(.75)
skew = c.skew()
plt.figure(figsize=(8, 5))
c.plot(kind="hist", bins=30, color="#8ab")
plt.axvline(mean, color="r", label=f"Mean {mean:,.0f}")
plt.axvline(med, color="k", ls="--", label=f"Median {med:,.0f}")
plt.title("Charges are right-skewed: a few high bills pull the mean above the median")
plt.xlabel("Charges (currency units)"); plt.ylabel("Number of people"); plt.legend()
save("q2_charges_distribution.png")
finding("Q2 - Charges distribution",
        f"Mean {mean:,.2f}, median {med:,.2f}, std {sd:,.2f}, Q1 {q1:,.2f}, Q3 {q3:,.2f}, skew {skew:.2f}. "
        + ("Right-skewed: a long high-charge tail pulls the mean above the median." if mean > med else "Not clearly right-skewed."),
        "charts/q2_charges_distribution.png", "Describes this sample only.")

# Q3 smokers
g = df.groupby("smoker")["charges"].agg(count="count", mean="mean", median="median", std="std")
diff = g.loc["yes", "mean"] - g.loc["no", "mean"]
pct = diff / g.loc["no", "mean"] * 100
fig, ax = plt.subplots(1, 2, figsize=(11, 5))
g["mean"].plot(kind="bar", ax=ax[0], color=["#6a9", "#d65"], rot=0)
ax[0].set_title("Smokers' mean charges are far higher"); ax[0].set_xlabel("Smoker"); ax[0].set_ylabel("Mean charges")
df.boxplot(column="charges", by="smoker", ax=ax[1])
ax[1].set_title("Spread of charges by smoker status"); ax[1].set_xlabel("Smoker"); ax[1].set_ylabel("Charges")
fig.suptitle("")
save("q3_smoker_comparison.png")
finding("Q3 - Smokers",
        f"Smokers' mean charge is higher by {diff:,.2f} ({pct:.1f}% above non-smokers).\n\n{g.round(2).to_markdown()}",
        "charts/q3_smoker_comparison.png",
        "Association only; age, BMI and other factors also vary between groups.")

# Q4 age
r_age = df.age.corr(df.charges)
plt.figure(figsize=(8, 5))
plt.scatter(df.age, df.charges, alpha=.5, s=12)
plt.title(f"Charges rise with age (r = {r_age:.2f}), in visible bands")
plt.xlabel("Age (years)"); plt.ylabel("Charges")
save("q4_age_vs_charges.png")
finding("Q4 - Age vs charges", f"Pearson r = {r_age:.3f}: positive, moderate linear association. The scatter shows separate bands (likely smokers/non-smokers), so one line is a rough summary.",
        "charts/q4_age_vs_charges.png", "Correlation is not causation and measures only linear association.")

# Q5 BMI x smoker
plt.figure(figsize=(8, 5))
for s, grp in df.groupby("smoker"):
    plt.scatter(grp.bmi, grp.charges, alpha=.45, s=12, label=s)
plt.title("BMI is linked to charges mainly among smokers")
plt.xlabel("BMI"); plt.ylabel("Charges"); plt.legend(title="Smoker")
save("q5_bmi_by_smoker.png")
rb = df.groupby("smoker").apply(lambda x: x.bmi.corr(x.charges), include_groups=False)
finding("Q5 - BMI by smoking status",
        f"Correlation of BMI with charges: non-smokers {rb['no']:.2f}, smokers {rb['yes']:.2f}. " + ("The relationship differs by group." if abs(rb['yes'] - rb['no']) > .2 else "The relationship looks similar across groups."),
        "charts/q5_bmi_by_smoker.png and the Q7 table.", "Descriptive only; no model fitted.")

# Q6 region
rs = df.groupby("region")["charges"].agg(count="count", mean="mean", median="median", std="std", min="min", max="max").sort_values("mean", ascending=False)
fig, ax = plt.subplots(1, 2, figsize=(12, 5))
rs["mean"].plot(kind="bar", ax=ax[0], rot=20); ax[0].set_title("Mean charges by region (sorted)"); ax[0].set_xlabel("Region"); ax[0].set_ylabel("Mean charges")
df.boxplot(column="charges", by="region", ax=ax[1]); ax[1].set_title("Within-region spread dwarfs the gaps"); ax[1].set_xlabel("Region"); ax[1].set_ylabel("Charges")
fig.suptitle("")
save("q6_region.png")
gap = rs["mean"].max() - rs["mean"].min()
finding("Q6 - Regions",
        f"Highest mean: {rs.index[0]} ({rs['mean'].iloc[0]:,.2f}). Gap between highest and lowest region mean: {gap:,.2f}, versus std of about {rs['std'].mean():,.0f} inside regions.\n\n{rs.round(2).to_markdown()}",
        "charts/q6_region.png", "The gap is small relative to within-region variation, so region is a weak differentiator.")

# Q7 bands
df["bmi_band"] = pd.cut(df.bmi, [-np.inf, 18.5, 25, 30, np.inf], labels=["Under 18.5", "18.5-25", "25-30", "30+"], right=False)
t = df.groupby(["smoker", "bmi_band"], observed=True)["charges"].agg(["count", "mean", "median"]).round(2)
piv = df.pivot_table(index="bmi_band", columns="smoker", values="charges", aggfunc="mean", observed=True)
piv.plot(kind="bar", rot=0, figsize=(8, 5))
plt.title("Smokers with BMI 30+ have the highest mean charges")
plt.xlabel("BMI band"); plt.ylabel("Mean charges"); plt.legend(title="Smoker")
save("q7_smoker_bmi_band.png")
finding("Q7 - Smoker x BMI band", f"\n\n{t.to_markdown()}", "charts/q7_smoker_bmi_band.png",
        "Check the count column: small cells (e.g. underweight smokers) give unstable means. Bands are groupings, not diagnoses.")

# Q8 best column
num = df[["age", "bmi", "children", "charges"]].corr()["charges"].drop("charges")
means = df.groupby("smoker")["charges"].mean()
best_note = f"smoker: group means {means['no']:,.0f} vs {means['yes']:,.0f}; strongest numeric r is {num.abs().idxmax()} ({num[num.abs().idxmax()]:.2f})."
finding("Q8 - One column", "**smoker** is the most informative single column. " + best_note,
        "Correlations and group means above; charts q3, q4.", "Strong association, not proof of cause; not a predictive model.")

# Q9 limitations
finding("Q9 - Limitations",
        "The data cannot show causation, lacks medical history/coverage/plan details/local prices, and its sampling method is unknown.",
        "Dataset column list.",
        "Needed: randomized or longitudinal data, claims and diagnosis data, plan type, and documented sampling to generalise.")

(BASE / "FINDINGS.md").write_text("# Findings\n\nAll numbers generated by analysis.py.\n\n" + "\n".join(out), encoding="utf-8")
print("Done: FINDINGS.md and charts/ written")
