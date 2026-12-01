"""Medical insurance charges: answers Q1-Q9, saves charts/ and writes FINDINGS.md."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

ROOT = Path(__file__).parent
CHARTS = ROOT / "charts"
COLORS = {"no": "#0072B2", "yes": "#D55E00"}
MONEY = StrMethodFormatter("{x:,.0f}")
NUMERIC = ["age", "bmi", "children", "charges"]
CATEGORIES = {
    "sex": {"female", "male"},
    "smoker": {"yes", "no"},
    "region": {"northeast", "northwest", "southeast", "southwest"},
}
# Plausibility limits: anything outside is treated as a data-entry error.
VALID_RANGE = {"age": (0, 120), "bmi": (10, 80), "children": (0, 20), "charges": (0.01, float("inf"))}

report = []


def add(text):
    print(text + "\n")
    report.append(text)


def table(df, decimals=2):
    """DataFrame -> Markdown table (avoids the extra 'tabulate' dependency)."""
    def fmt(v):
        if isinstance(v, float):
            return f"{v:,.0f}" if v.is_integer() else f"{v:,.{decimals}f}"
        return str(v)

    df = df.reset_index()
    rows = [[str(c) for c in df.columns], ["---"] * len(df.columns)]
    rows += [[fmt(v) for v in row] for row in df.itertuples(index=False, name=None)]
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def finding(question, result, evidence, qualification, charts=()):
    add(f"## {question}")
    add(f"**Finding:** {result}")
    add(f"**Evidence:**\n\n{evidence}")
    add(f"**Qualification:** {qualification}")
    for name, note in charts:
        add(f"![{name}](charts/{name})\n\n*{note}*")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(CHARTS / name, dpi=150)
    plt.close(fig)


def strength(r):
    r = abs(r)
    return "very weak" if r < 0.1 else "weak" if r < 0.3 else "moderate" if r < 0.5 else "strong"


def group_stats(df, by):
    return df.groupby(by, observed=True)["charges"].agg(["count", "mean", "median", "std", "min", "max"])


def mean_and_box(df, column, order, title_bar, title_box, name):
    """Mean bar chart (zero-based) next to a box plot of the same groups."""
    means = df.groupby(column)["charges"].mean()
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5))
    bars = left.bar(order, means[order], color="#0072B2")
    left.bar_label(bars, fmt="{:,.0f}")
    left.set(title=title_bar, xlabel=column.title(), ylabel="Mean charges (currency units)", ylim=(0, means.max() * 1.15))
    right.boxplot([df.loc[df[column] == g, "charges"] for g in order], tick_labels=order)
    right.set(title=title_box, xlabel=column.title(), ylabel="Charges (currency units)")
    right.set_ylim(bottom=0)
    for axis in (left, right):
        axis.yaxis.set_major_formatter(MONEY)
    save(fig, name)


# ---------- Q1: audit and cleaning ----------
def q1(raw):
    df = raw.copy()
    for col in CATEGORIES:
        df[col] = df[col].str.strip().str.lower()
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    changed_text = int(sum((raw[c] != df[c]).sum() for c in CATEGORIES))
    unreadable = int((df[NUMERIC].isna() & raw[NUMERIC].notna()).sum().sum())
    missing = df.isna().sum()
    duplicates = int(df.duplicated().sum())
    invalid = {c: int((df[c].notna() & ~df[c].isin(v)).sum()) for c, v in CATEGORIES.items()}
    impossible = {c: int((df[c].notna() & ~df[c].between(*r)).sum()) for c, r in VALID_RANGE.items()}
    impossible["children (not a whole number)"] = int((df["children"].dropna() % 1 != 0).sum())

    bad = pd.Series(False, index=df.index)
    for col, allowed in CATEGORIES.items():
        bad |= ~df[col].isin(allowed)
    for col, limits in VALID_RANGE.items():
        bad |= ~df[col].between(*limits)
    bad |= df["children"] % 1 != 0
    df = df[~bad].reset_index(drop=True)

    audit = pd.DataFrame(
        {
            "type": raw.dtypes.astype(str),
            "missing": missing,
            "unique values": raw.nunique(),
        }
    ).rename_axis("column")
    checks = pd.DataFrame(
        {
            "check": ["Missing values", "Full-row duplicates", "Invalid categories", "Impossible numeric values",
                      "Unreadable numbers", "Text needing standardisation"],
            "found": [int(missing.sum()), duplicates, sum(invalid.values()), sum(impossible.values()),
                      unreadable, changed_text],
            "decision": [
                "Rows with a missing value would be dropped (they fail the validity check).",
                "Keep and flag: there is no ID column, so two people with identical values cannot be ruled out.",
                "Rows with a category outside the allowed list are excluded.",
                "Rows outside: " + ", ".join(f"{c} {lo}..{hi}" for c, (lo, hi) in VALID_RANGE.items()) + "; excluded.",
                "Converted with `pd.to_numeric`; failures become missing and are excluded.",
                "Trimmed and lower-cased `sex`, `smoker`, `region`.",
            ],
        }
    ).set_index("check")

    dup_rows = df[df.duplicated(keep=False)]
    dup_text = table(dup_rows.rename_axis("row")) if len(dup_rows) else "No duplicated rows."
    dedup = df.drop_duplicates()
    effect = df["charges"].mean() - dedup["charges"].mean()

    finding(
        "Q1 — How much data, and is it complete?",
        f"The raw file has **{raw.shape[0]:,} rows and {raw.shape[1]} columns**. It has {int(missing.sum())} missing values, "
        f"{duplicates} full-row duplicate(s), {sum(invalid.values())} invalid categories and {sum(impossible.values())} "
        f"impossible numeric values. The analysis uses **{len(df):,} rows** ({len(raw) - len(df)} excluded).",
        f"Column audit:\n\n{table(audit)}\n\nNumeric summary:\n\n{table(df.describe().T.rename_axis('column'))}\n\n"
        f"Cleaning decisions:\n\n{table(checks)}\n\nDuplicated rows:\n\n{dup_text}",
        f"Dropping the duplicate(s) instead would change mean charges by only {abs(effect):,.2f}. "
        "Passing these checks does not prove that the recorded values are accurate. The raw data is never modified: "
        "cleaning is done on a copy in memory.",
    )
    return df


# ---------- Q2: distribution ----------
def q2(df):
    c = df["charges"]
    mean, median, std = c.mean(), c.median(), c.std()
    q25, q50, q75 = c.quantile([0.25, 0.5, 0.75])
    skew = c.skew()
    shape = "right-skewed" if skew > 0.5 else "left-skewed" if skew < -0.5 else "roughly symmetric"
    fence = q75 + 1.5 * (q75 - q25)
    high = df[c > fence]
    summary = pd.DataFrame(
        {"value": [mean, median, std, q25, q50, q75, c.min(), c.max(), skew]},
        index=pd.Index(["mean", "median", "standard deviation", "25th percentile", "50th percentile",
                        "75th percentile", "minimum", "maximum", "skewness"], name="statistic"),
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(c, bins=30, color="#999999", edgecolor="white")
    ax.axvline(mean, color="#D55E00", label=f"Mean {mean:,.0f}")
    ax.axvline(median, color="#0072B2", linestyle="--", label=f"Median {median:,.0f}")
    ax.set(title=f"Charges are {shape}: the mean is {mean - median:,.0f} above the median",
           xlabel="Charges (currency units)", ylabel="Number of individuals")
    ax.xaxis.set_major_formatter(MONEY)
    ax.legend()
    save(fig, "q2_charges_histogram.png")

    finding(
        "Q2 — What does the charges distribution look like?",
        f"Charges are **{shape}** (skewness {skew:.2f}). The mean is {mean:,.2f} and the median {median:,.2f}: "
        f"a tail of high charges pulls the mean {mean - median:,.2f} above the typical (middle) value. "
        f"{len(high)} records ({len(high) / len(df):.1%}) lie above the upper IQR fence of {fence:,.2f}; "
        f"{(high['smoker'] == 'yes').mean():.1%} of them are smokers.",
        table(summary),
        "The IQR rule only labels values as unusually high; it does not show they are errors, so they are kept.",
        [("q2_charges_histogram.png",
          "Shows how often each charge level occurs, with mean and median. It does not show why some charges are high.")],
    )
    return fence


# ---------- Q3: smokers ----------
def q3(df, fence):
    stats = group_stats(df, "smoker")
    yes, no = stats.loc["yes", "mean"], stats.loc["no", "mean"]
    diff, pct = yes - no, (yes - no) / no * 100
    trimmed = df[df["charges"] <= fence].groupby("smoker")["charges"].mean()
    word = "higher" if diff > 0 else "lower"

    mean_and_box(df, "smoker", ["no", "yes"], f"Mean charge is {abs(pct):.0f}% {word} for smokers",
                 f"Typical (median) charge is also {word} for smokers", "q3_smoker_charges.png")

    finding(
        "Q3 — Do smokers pay more? By how much?",
        f"The mean charge is {word} in the smoker group by **{abs(diff):,.2f}** (**{abs(pct):.1f}%** of the "
        f"non-smoker mean): {yes:,.2f} against {no:,.2f}. The median differs by "
        f"{stats.loc['yes', 'median'] - stats.loc['no', 'median']:,.2f}.",
        f"{table(stats)}\n\nChanging an assumption: without the {int((df['charges'] > fence).sum())} high outliers from Q2 "
        f"the mean difference becomes {trimmed['yes'] - trimmed['no']:,.2f}.",
        "This is an association in the observed dataset. Other variables may also contribute to the difference.",
        [("q3_smoker_charges.png",
          "Left: group means. Right: median, middle 50% and outliers per group. Neither shows that smoking alone "
          "caused the gap.")],
    )


# ---------- Q4: age ----------
def q4(df):
    r = df["age"].corr(df["charges"])
    by_smoker = {s: g["age"].corr(g["charges"]) for s, g in df.groupby("smoker")}
    bands = pd.cut(df["age"], [0, 30, 40, 50, 60, float("inf")], right=False,
                   labels=["under 30", "30-39", "40-49", "50-59", "60+"]).rename("age band")
    stats = df.groupby(bands, observed=True)["charges"].agg(["count", "mean", "median"])
    direction = "positive" if r > 0 else "negative"

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.scatter(df["age"], df["charges"], alpha=0.5, color="#0072B2", label="One individual")
    ax.set(title=f"Charges tend to {'rise' if r > 0 else 'fall'} with age, but spread widely (r = {r:.2f})",
           xlabel="Age (years)", ylabel="Charges (currency units)")
    ax.yaxis.set_major_formatter(MONEY)
    ax.legend()
    save(fig, "q4_age_charges_scatter.png")

    finding(
        "Q4 — How are age and charges related?",
        f"There is a **{strength(r)} {direction}** linear association (Pearson r = {r:.3f}). Age alone accounts for "
        f"about {r**2:.1%} of the variation in charges in a straight-line summary. The scatter plot shows several "
        "roughly parallel bands rather than one line, so a single straight line is an incomplete description.",
        f"{table(stats)}\n\nCorrelation computed separately: non-smokers r = {by_smoker['no']:.3f}, "
        f"smokers r = {by_smoker['yes']:.3f}. Smoking status is one thing that separates the levels.",
        "Correlation is not causation. Pearson r measures only linear association, and these are different people "
        "of different ages, not the same people followed over time.",
        [("q4_age_charges_scatter.png",
          "Each point is one record. It shows direction, bands and spread; it does not show what ageing does to one "
          "person's charges.")],
    )


# ---------- Q5: BMI by smoking status ----------
def q5(df):
    df = df.assign(bmi_band=pd.cut(df["bmi"], [-float("inf"), 18.5, 25, 30, float("inf")], right=False,
                                   labels=["Under 18.5", "18.5–25", "25–30", "30+"]))
    stats = df.groupby(["smoker", "bmi_band"], observed=True)["charges"].agg(["count", "mean", "median"])
    r = {s: g["bmi"].corr(g["charges"]) for s, g in df.groupby("smoker")}
    slope = {s: g["bmi"].cov(g["charges"]) / g["bmi"].var() for s, g in df.groupby("smoker")}
    differs = abs(r["yes"] - r["no"]) >= 0.2

    fig, ax = plt.subplots(figsize=(10, 5))
    for status, group in df.groupby("smoker"):
        ax.scatter(group["bmi"], group["charges"], alpha=0.45, color=COLORS[status],
                   marker="o" if status == "no" else "^", label=status)
    ax.set(title=f"BMI and charges: r = {r['yes']:.2f} for smokers, {r['no']:.2f} for non-smokers",
           xlabel="BMI (kg/m²)", ylabel="Charges (currency units)")
    ax.yaxis.set_major_formatter(MONEY)
    ax.legend(title="Smoker")
    save(fig, "q5_bmi_charges_by_smoker.png")

    finding(
        "Q5 — Does the BMI relationship differ by smoking status?",
        f"**{'Yes' if differs else 'Not clearly'}.** For smokers the association between BMI and charges is "
        f"{strength(r['yes'])} (r = {r['yes']:.3f}, about {slope['yes']:,.0f} per BMI point); for non-smokers it is "
        f"{strength(r['no'])} (r = {r['no']:.3f}, about {slope['no']:,.0f} per BMI point).",
        table(stats),
        "This is a descriptive split of observational data. Age and unmeasured factors may differ between the groups, "
        "and the slopes are straight-line summaries.",
        [("q5_bmi_charges_by_smoker.png",
          "Each point is one record, coloured and shaped by smoking status. It does not show that changing BMI would "
          "change charges.")],
    )

    return stats


# ---------- Q7: smoker x BMI band ----------
def q7(stats):
    means = stats["mean"].unstack("smoker")
    counts = stats["count"].unstack("smoker")
    positions = range(len(means))
    fig, ax = plt.subplots(figsize=(10, 5))
    for offset, status in ((-0.2, "no"), (0.2, "yes")):
        bars = ax.bar([p + offset for p in positions], means[status], 0.4, color=COLORS[status], label=status)
        ax.bar_label(bars, labels=[f"{m:,.0f}\nn={n:.0f}" for m, n in zip(means[status], counts[status])], fontsize=8)
    top = stats["mean"].idxmax()
    ax.set(title=f"Highest mean charge: smoker = {top[0]}, BMI band {top[1]}", xlabel="BMI band (kg/m²)",
           ylabel="Mean charges (currency units)", ylim=(0, stats["mean"].max() * 1.2))
    ax.set_xticks(list(positions), means.index.astype(str))
    ax.yaxis.set_major_formatter(MONEY)
    ax.legend(title="Smoker")
    save(fig, "q7_smoker_bmi_band_means.png")

    gap = (means["yes"] - means["no"]).rename("smoker minus non-smoker (mean)")
    low, smallest = stats["mean"].idxmin(), stats["count"].idxmin()
    finding(
        "Q7 — Charges by smoker status and BMI band",
        f"The highest mean is for smoker = {top[0]}, BMI {top[1]} ({stats.loc[top, 'mean']:,.2f}, "
        f"n = {stats.loc[top, 'count']:.0f}); the lowest is smoker = {low[0]}, BMI {low[1]} "
        f"({stats.loc[low, 'mean']:,.2f}, n = {stats.loc[low, 'count']:.0f}). The smoker mean exceeds the non-smoker "
        f"mean in {int((gap > 0).sum())} of {len(gap)} bands, and the gap ranges from {gap.min():,.2f} to {gap.max():,.2f}.",
        f"{table(stats)}\n\nGap per band:\n\n{table(gap.to_frame())}",
        f"The smallest cell (smoker = {smallest[0]}, BMI {smallest[1]}) has only {stats['count'].min():.0f} records, so "
        "its mean is unstable. Bands include the lower edge and exclude the upper one. BMI bands are groupings, not "
        "diagnoses.",
        [("q7_smoker_bmi_band_means.png",
          "Mean charge and record count (n) per combination. Means hide the spread inside each cell.")],
    )


# ---------- Q6: regions ----------
def q6(df):
    stats = group_stats(df, "region").sort_values("mean", ascending=False)
    top, bottom = stats.index[0], stats.index[-1]
    gap = stats.loc[top, "mean"] - stats.loc[bottom, "mean"]
    ratio = gap / df["charges"].std()

    mean_and_box(df, "region", list(stats.index), f"{top.title()} has the highest mean charge",
                 "Distributions overlap heavily across regions" if ratio < 0.5 else "Spread of charges by region",
                 "q6_region_charges.png")

    finding(
        "Q6 — Which region has the highest average charges?",
        f"**{top.title()}** has the highest mean ({stats.loc[top, 'mean']:,.2f}); {bottom} has the lowest "
        f"({stats.loc[bottom, 'mean']:,.2f}). The gap of {gap:,.2f} is only {ratio:.2f} of the overall standard "
        f"deviation ({df['charges'].std():,.2f}), "
        + ("so it is small compared with the variation inside each region." if ratio < 0.5 else
           "which is large compared with the variation inside regions."),
        f"{table(stats)}\n\nSmoker share per region: "
        + ", ".join(f"{k} {v:.1%}" for k, v in df.groupby("region")["smoker"].apply(lambda s: (s == "yes").mean()).items())
        + ".",
        f"No significance test was run. The ranking by median differs: highest median is "
        f"{stats['median'].idxmax()}. The mix of people (for example smokers) differs between regions.",
        [("q6_region_charges.png",
          "Left: means sorted from highest. Right: spread per region. It does not show that location itself changes "
          "charges.")],
    )


# ---------- Q8: one column ----------
def q8(df):
    rows = {}
    for col in df.columns.drop("charges"):
        if col in CATEGORIES:
            means = df.groupby(col)["charges"].transform("mean")
            share = ((means - df["charges"].mean()) ** 2).sum() / ((df["charges"] - df["charges"].mean()) ** 2).sum()
            rows[col] = ("categorical (eta squared)", share)
        else:
            rows[col] = ("numeric (r squared)", df[col].corr(df["charges"]) ** 2)
    ranking = pd.DataFrame.from_dict(rows, orient="index", columns=["measure", "share of variation"])
    ranking = ranking.sort_values("share of variation", ascending=False).rename_axis("column")
    best, second = ranking.index[0], ranking.index[1]
    correlations = df[NUMERIC].corr()["charges"].sort_values(ascending=False).to_frame("Pearson r with charges").drop("charges").rename_axis("column")

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(ranking.index[::-1], ranking["share of variation"][::-1] * 100, color="#0072B2")
    ax.bar_label(bars, fmt="{:.1f}%", padding=3)
    ax.set(title=f"'{best}' is the most informative single column",
           xlabel="Share of variation in charges accounted for (%)", ylabel="Column",
           xlim=(0, ranking["share of variation"].max() * 115))
    save(fig, "q8_column_strength.png")

    extra = ""
    if best == "smoker":
        s = group_stats(df, "smoker")
        q = df.groupby("smoker")["charges"].quantile([0.25, 0.75])
        extra = (f"\n\nConsistency: smoker median {s.loc['yes', 'median']:,.2f} against {s.loc['no', 'median']:,.2f}; "
                 f"the smokers' 25th percentile ({q['yes', 0.25]:,.2f}) compared with the non-smokers' 75th percentile "
                 f"({q['no', 0.75]:,.2f}) shows how far the middle halves are apart. See also "
                 "`charts/q3_smoker_charges.png` and the Q7 table.")

    finding(
        "Q8 — If you could use only one column, which would you choose?",
        f"**`{best}`**. It accounts for {ranking.iloc[0, 1]:.1%} of the variation in charges, compared with "
        f"{ranking.iloc[1, 1]:.1%} for the next column, `{second}`.",
        f"{table(ranking, 4)}\n\nNumeric correlations:\n\n{table(correlations, 3)}{extra}",
        "r squared captures only straight-line association, while eta squared captures any difference between group "
        "means, so the comparison is a guide. This is not a predictive model tested on new data, and a strong "
        "association is not a causal explanation.",
        [("q8_column_strength.png",
          "Compares each column used on its own. It does not show combined effects or overlap between columns.")],
    )


# ---------- Q9: limitations ----------
def q9(df):
    limits = pd.DataFrame(
        [
            ("Causation: did smoking or BMI cause a charge?", "Observational data cannot establish it.",
             "Longitudinal data or a quasi-experimental design that controls for confounders."),
            ("Missing medical history and diagnoses", "They may drive both charges and other variables.",
             "Linked claims and diagnosis records."),
            ("Coverage details (plan, deductible, claims)", "The meaning of `charges` is unclear without them.",
             "Policy and claim-level data with a definition of `charges`."),
            ("Location-specific prices", "Four broad regions cannot separate price from health differences.",
             "Provider price lists and finer location data."),
            ("Health behaviours and smoking intensity", "`smoker` is only yes/no.",
             "Quantity, duration, quit date, exercise, alcohol."),
            ("Time and currency", "No dates or currency are recorded, so trends cannot be studied.",
             "Dated records with documented currency."),
            ("Generalisation to other people or insurers",
             f"The sampling method is unknown; ages run only from {df['age'].min()} to {df['age'].max()}.",
             "Documented, representative sampling and a comparison with population data."),
        ],
        columns=["limitation", "why it matters", "data or design needed"],
    ).set_index("limitation")
    finding(
        "Q9 — What can this dataset NOT tell you?",
        "It describes associations among a few recorded variables. It cannot prove causes, explain individual charges "
        "or be assumed to represent every person or insurer.",
        table(limits),
        "These limits apply to every finding above.",
    )


def self_check(df, text):
    """Recompute key results without groupby/corr and confirm the report states them."""
    charges, smoker = df["charges"].to_numpy(), (df["smoker"] == "yes").to_numpy()
    yes, no = charges[smoker].sum() / smoker.sum(), charges[~smoker].sum() / (~smoker).sum()
    r_age = np.corrcoef(df["age"], charges)[0, 1]
    # For a yes/no column, eta squared equals the squared correlation with a 0/1 flag.
    share = np.corrcoef(smoker, charges)[0, 1] ** 2
    for expected in (f"{len(df):,} rows", f"{np.median(charges):,.2f}", f"{yes - no:,.2f}",
                     f"{(yes - no) / no:.1%}", f"r = {r_age:.3f}", f"{share:.1%}"):
        assert expected in text, f"self-check failed: {expected} not in report"
    assert all(f"## Q{n} " in text for n in range(1, 10)), "self-check failed: a question is missing"


def main():
    CHARTS.mkdir(exist_ok=True)
    raw = pd.read_csv(ROOT / "insurance.csv")
    add("# Findings: medical insurance charges\n\n*Generated by `analysis.py` — do not edit by hand.* "
        "Money values are in the dataset's own (unstated) currency units.")
    df = q1(raw)
    fence = q2(df)
    q3(df, fence)
    q4(df)
    bmi_stats = q5(df)
    q6(df)
    q7(bmi_stats)
    q8(df)
    q9(df)

    self_check(df, "\n".join(report))
    (ROOT / "FINDINGS.md").write_text("\n\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
