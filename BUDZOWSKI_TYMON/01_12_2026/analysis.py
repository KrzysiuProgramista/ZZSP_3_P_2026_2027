"""Final Pandas analysis project: medical insurance charges (Q1-Q9).

Run from this folder:  python analysis.py

One run loads insurance.csv, audits and cleans it, answers Q1-Q9, saves every
chart to charts/ and writes FINDINGS.md. Every number in FINDINGS.md comes from
the code below; nothing is typed in by hand.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # save figures without opening a window

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE / "insurance.csv"
CHARTS_DIR = HERE / "charts"
FINDINGS_FILE = HERE / "FINDINGS.md"

# Expected schema (from the project briefing, slide 4).
EXPECTED_COLUMNS = ["age", "sex", "bmi", "children", "smoker", "region", "charges"]
NUMERIC_COLUMNS = ["age", "bmi", "children", "charges"]
VALID_CATEGORIES = {
    "sex": {"female", "male"},
    "smoker": {"yes", "no"},
    "region": {"northeast", "northwest", "southeast", "southwest"},
}

# Chart colours. Colour follows the entity: blue = non-smoker / single series,
# orange = smoker, ink for reference lines and text.
BLUE = "#2a78d6"
ORANGE = "#eb6834"
GREY = "#a3a29c"
INK = "#0b0b0b"
MUTED = "#52514e"
GRID = "#e4e3df"
SMOKER_COLOURS = {"no": BLUE, "yes": ORANGE}
SMOKER_NAMES = {"no": "Non-smoker", "yes": "Smoker"}

plt.rcParams.update(
    {
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.labelcolor": MUTED,
        "axes.edgecolor": "#c9c8c2",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "legend.frameon": False,
    }
)
DOLLARS_K = FuncFormatter(lambda v, _: f"${v / 1000:,.0f}k")


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def money(x):
    """Charges are assumed to be US dollars (the dataset describes US patients)."""
    return f"${x:,.0f}"


def pct(x, digits=1):
    return f"{x:.{digits}f}%"


def save(fig, name):
    CHARTS_DIR.mkdir(exist_ok=True)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return f"charts/{name}"


def md_table(frame, formats=None):
    """Render a DataFrame as a Markdown table without extra dependencies."""
    formats = formats or {}
    frame = frame.reset_index()
    header = "| " + " | ".join(str(c) for c in frame.columns) + " |"
    rule = "|" + "|".join("---" for _ in frame.columns) + "|"
    rows = []
    for _, row in frame.iterrows():
        cells = []
        for col in frame.columns:
            value = row[col]
            if col in formats:
                cells.append(formats[col](value))
            elif isinstance(value, float):
                cells.append(f"{value:,.2f}")
            else:
                cells.append(str(value))
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join([header, rule, *rows])


def strength(r):
    size = round(abs(r), 2)  # classify the value the reader sees (2 d.p.)
    if size < 0.1:
        word = "negligible"
    elif size < 0.3:
        word = "weak"
    elif size < 0.5:
        word = "moderate"
    else:
        word = "strong"
    direction = "positive" if r > 0 else "negative"
    return f"{word} {direction}"


def spearman(x, y):
    """Spearman rank correlation = Pearson correlation of the ranks (no SciPy needed)."""
    return x.rank().corr(y.rank())


def eta_squared(frame, column, target="charges"):
    """Share of the variance in `target` explained by the group means of `column`."""
    grand_mean = frame[target].mean()
    groups = frame.groupby(column, observed=True)[target].agg(["count", "mean"])
    ss_between = (groups["count"] * (groups["mean"] - grand_mean) ** 2).sum()
    ss_total = ((frame[target] - grand_mean) ** 2).sum()
    return ss_between / ss_total


def money_stats_formats(columns):
    return {c: money for c in columns}


report = []  # Markdown sections, joined into FINDINGS.md at the end

# Start clean: remove charts from earlier runs so charts/ only holds what this run makes.
for old_chart in CHARTS_DIR.glob("q*.png"):
    old_chart.unlink()


def section(text):
    report.append(text.strip("\n"))


# --------------------------------------------------------------------------- #
# Q1 - Data audit and cleaning
# --------------------------------------------------------------------------- #
raw = pd.read_csv(DATA_FILE)  # raw copy: never modified
print("=== Q1: data audit ===")
print("Shape:", raw.shape)
print(raw.head())
raw.info()
print(raw.describe())
print("Missing values per column:\n", raw.isna().sum())
print("Full-row duplicates:", raw.duplicated().sum())
print("Unique values per column:\n", raw.nunique())

n_rows_raw, n_cols_raw = raw.shape
missing_columns = [c for c in EXPECTED_COLUMNS if c not in raw.columns]
extra_columns = [c for c in raw.columns if c not in EXPECTED_COLUMNS]
if missing_columns:
    raise SystemExit(f"insurance.csv is missing expected columns: {missing_columns}")

df = raw.copy()  # working copy: all cleaning happens here
df.columns = df.columns.str.strip().str.lower()

# Data types: numeric columns must parse as numbers.
unparseable = {}
for col in NUMERIC_COLUMNS:
    converted = pd.to_numeric(df[col], errors="coerce")
    unparseable[col] = int((converted.isna() & df[col].notna()).sum())
    df[col] = converted

# Categories: standardise spacing and letter case, then check against the valid set.
restyled = {}
for col in VALID_CATEGORIES:
    before = df[col]
    df[col] = df[col].astype("string").str.strip().str.lower()
    restyled[col] = int((before.astype("string") != df[col]).fillna(False).sum())

missing = df.isna().sum()
invalid_category = pd.Series(False, index=df.index)
invalid_category_counts = {}
for col, allowed in VALID_CATEGORIES.items():
    bad = df[col].notna() & ~df[col].isin(allowed)
    invalid_category_counts[col] = int(bad.sum())
    invalid_category |= bad

# Impossible / implausible numeric values.
impossible_rules = {
    "age": (df["age"] < 0) | (df["age"] > 120) | (df["age"] % 1 != 0),
    "children": (df["children"] < 0) | (df["children"] > 20) | (df["children"] % 1 != 0),
    "bmi": (df["bmi"] < 10) | (df["bmi"] > 100),
    "charges": df["charges"] <= 0,
}
impossible = pd.Series(False, index=df.index)
impossible_counts = {}
for col, mask in impossible_rules.items():
    mask = mask.fillna(False)
    impossible_counts[col] = int(mask.sum())
    impossible |= mask

# Rows that cannot be analysed: missing values, invalid categories, impossible values.
unusable = df.isna().any(axis=1) | invalid_category | impossible
n_unusable = int(unusable.sum())

duplicate_mask = df.duplicated(keep="first")
n_duplicates = int(duplicate_mask.sum())
duplicate_rows = df[df.duplicated(keep=False)]

mean_before_cleaning = df["charges"].mean()
clean = df[~unusable & ~duplicate_mask].copy()
clean["age"] = clean["age"].astype(int)
clean["children"] = clean["children"].astype(int)
n_rows_clean = len(clean)
mean_after_cleaning = clean["charges"].mean()

print("Rows dropped as unusable:", n_unusable, "| duplicates dropped:", n_duplicates)
print("Clean shape:", clean.shape)

# Decisions are written from the counts, so they stay correct if the file changes.
def decision(count, none_text, some_text):
    return none_text if count == 0 else some_text


audit_rows = [
    {
        "Issue": "Missing values",
        "Found": ", ".join(f"{c}: {int(n)}" for c, n in missing.items()),
        "Decision": decision(
            int(missing.sum()),
            "None missing, so nothing to fill or drop.",
            "Drop affected rows: charges is the outcome and cannot be invented; "
            "filling explanatory columns would add made-up values.",
        ),
    },
    {
        "Issue": "Full-row duplicates",
        "Found": str(n_duplicates),
        "Decision": decision(
            n_duplicates,
            "None, so keep every row.",
            "Drop the repeat, keep the first. There is no ID column, but identical "
            "values in all 7 columns (charges to 4 decimals) are very unlikely to be "
            "two different people, so the repeat is treated as a data-entry duplicate.",
        ),
    },
    {
        "Issue": "Numbers stored as text",
        "Found": ", ".join(f"{c}: {n}" for c, n in unparseable.items()),
        "Decision": decision(
            sum(unparseable.values()),
            "All numeric columns parse as numbers; no conversion needed.",
            "Unparseable values become missing and the row is dropped.",
        ),
    },
    {
        "Issue": "Inconsistent category spelling (case / spaces)",
        "Found": ", ".join(f"{c}: {n}" for c, n in restyled.items()),
        "Decision": decision(
            sum(restyled.values()),
            "Already consistent; strip + lower-case applied anyway as a safeguard.",
            "Standardised to lower case without surrounding spaces.",
        ),
    },
    {
        "Issue": "Invalid categories",
        "Found": ", ".join(f"{c}: {n}" for c, n in invalid_category_counts.items()),
        "Decision": decision(
            sum(invalid_category_counts.values()),
            "Every value is in the expected set; keep all.",
            "Rows with unknown categories are excluded and counted.",
        ),
    },
    {
        "Issue": "Impossible numeric values",
        "Found": ", ".join(f"{c}: {n}" for c, n in impossible_counts.items()),
        "Decision": decision(
            sum(impossible_counts.values()),
            "None (rules: age 0-120 whole number, children 0-20 whole number, "
            "BMI 10-100, charges > 0); keep all. Extreme but possible charges are kept, "
            "because high-cost patients are real and are the point of the analysis.",
            "Rows breaking a rule are excluded and counted.",
        ),
    },
]
audit_table = pd.DataFrame(audit_rows).set_index("Issue")

def number(v):
    return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"


ranges = pd.DataFrame(
    {
        "min": clean[NUMERIC_COLUMNS].min(),
        "max": clean[NUMERIC_COLUMNS].max(),
        "unique values": clean[NUMERIC_COLUMNS].nunique(),
    }
)
ranges.index.name = "column"
category_counts = pd.DataFrame(
    {col: [", ".join(f"{k}: {v}" for k, v in clean[col].value_counts().items())] for col in VALID_CATEGORIES}
).T.rename(columns={0: "counts"})
category_counts.index.name = "column"

section(
    f"""
## Q1 — How much data is there, and is it complete?

**Finding:** The raw file has **{n_rows_raw:,} rows and {n_cols_raw} columns**
({', '.join(raw.columns)}){'' if not extra_columns else f'; unexpected extra columns: {extra_columns}'}.
It has {int(missing.sum())} missing values, {n_duplicates} full-row duplicate(s),
{sum(invalid_category_counts.values())} invalid category values and
{sum(impossible_counts.values())} impossible numeric values. After cleaning,
**{n_rows_clean:,} rows** remain ({n_rows_raw - n_rows_clean} removed).

**Evidence:** audit output printed by `analysis.py`, summarised below.

{md_table(audit_table)}

Ranges after cleaning:

{md_table(ranges, {"min": number, "max": number, "unique values": str})}

Category counts after cleaning:

{md_table(category_counts)}

{"Duplicated record(s) (all copies shown):" if n_duplicates else ""}

{md_table(duplicate_rows) if n_duplicates else ""}

**Qualification:** Removing {n_rows_raw - n_rows_clean} row(s) moves mean charges from
{money(mean_before_cleaning)} to {money(mean_after_cleaning)}
({pct(abs(mean_after_cleaning - mean_before_cleaning) / mean_before_cleaning * 100, 2)}),
{"so the cleaning decision does not change any conclusion" if abs(mean_after_cleaning - mean_before_cleaning) / mean_before_cleaning < 0.01 else "so results should be read with the cleaning decisions in mind"}.
The raw data stays untouched in `raw`;
all analysis uses the cleaned copy `clean`.
"""
)

# --------------------------------------------------------------------------- #
# Q2 - Distribution of charges
# --------------------------------------------------------------------------- #
charges = clean["charges"]
q2 = {
    "mean": charges.mean(),
    "median": charges.median(),
    "std": charges.std(),
    "p25": charges.quantile(0.25),
    "p50": charges.quantile(0.50),
    "p75": charges.quantile(0.75),
    "min": charges.min(),
    "max": charges.max(),
    "skew": charges.skew(),
}
iqr = q2["p75"] - q2["p25"]
upper_fence = q2["p75"] + 1.5 * iqr
high_outliers = charges[charges > upper_fence]
without_outliers = charges[charges <= upper_fence]
outlier_smoker_share = (clean.loc[high_outliers.index, "smoker"] == "yes").mean() * 100
cv = q2["std"] / q2["mean"]
print("\n=== Q2: charges distribution ===")
print(charges.describe())
print("Skewness:", round(q2["skew"], 3), "| high outliers (>Q3+1.5*IQR):", len(high_outliers))

if q2["skew"] > 0.5:
    shape = "right-skewed: most people have modest charges and a long tail of very high charges"
elif q2["skew"] < -0.5:
    shape = "left-skewed"
else:
    shape = "roughly symmetric"

fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(charges, bins=30, color=BLUE, edgecolor="white", linewidth=1)
ax.axvline(q2["median"], color=INK, linewidth=2, label=f"Median {money(q2['median'])}")
ax.axvline(q2["mean"], color=INK, linewidth=2, linestyle="--", label=f"Mean {money(q2['mean'])}")
ax.set_title(parse_math=False, label=
    f"Charges are {shape.split(':')[0]}: the mean ({money(q2['mean'])}) sits above the median ({money(q2['median'])})"
)
ax.set_xlabel("Annual insurance charges (USD)")
ax.set_ylabel("Number of people")
ax.xaxis.set_major_formatter(DOLLARS_K)
ax.legend()
q2_chart = save(fig, "q2_charges_distribution.png")

q2_table = pd.DataFrame(
    {
        "statistic": ["mean", "median", "standard deviation", "25th percentile", "50th percentile",
                      "75th percentile", "minimum", "maximum"],
        "value": [money(q2[k]) for k in ["mean", "median", "std", "p25", "p50", "p75", "min", "max"]],
    }
).set_index("statistic")

section(
    f"""
## Q2 — What does the charges distribution look like?

**Finding:** Charges are **{shape}** (skewness {q2['skew']:.2f}). The middle half of
people pay between {money(q2['p25'])} and {money(q2['p75'])}, but charges reach
{money(q2['max'])}. The mean ({money(q2['mean'])}) is {money(q2['mean'] - q2['median'])}
above the median ({money(q2['median'])}) because the long high-charge tail pulls it up,
so the median is the better "typical" value. The standard deviation ({money(q2['std'])})
is {cv:.0%} of the mean{", which shows how widely charges vary between people" if cv > 0.5 else ""}.

**Evidence:** summary table below and `{q2_chart}`.

{md_table(q2_table)}

![Histogram of charges]({q2_chart})

**Qualification:** {len(high_outliers)} people ({pct(len(high_outliers) / len(charges) * 100)})
are above the box-plot outlier fence of {money(upper_fence)}. They are real, plausible
charges, so they stay in the data. Removing them would cut the mean to
{money(without_outliers.mean())} while the median only moves to
{money(without_outliers.median())}, which shows that the mean depends on the tail and the median hardly does.
It would also bias the analysis: {pct(outlier_smoker_share, 0)} of these high-charge records are
smokers, so dropping them would hide much of the smoker effect found in Q3.
"""
)

# --------------------------------------------------------------------------- #
# Q3 - Smokers vs non-smokers
# --------------------------------------------------------------------------- #
by_smoker = clean.groupby("smoker")["charges"].agg(
    count="count", mean="mean", median="median", std="std"
)
smoker_mean = by_smoker.loc["yes", "mean"]
non_smoker_mean = by_smoker.loc["no", "mean"]
diff = smoker_mean - non_smoker_mean
diff_pct = diff / non_smoker_mean * 100
ratio = smoker_mean / non_smoker_mean
median_diff = by_smoker.loc["yes", "median"] - by_smoker.loc["no", "median"]
smoker_share = by_smoker.loc["yes", "count"] / by_smoker["count"].sum() * 100
non_smoker_p75 = clean.loc[clean["smoker"] == "no", "charges"].quantile(0.75)
smokers_above_ns_p75 = (clean.loc[clean["smoker"] == "yes", "charges"] > non_smoker_p75).mean() * 100
profile = clean.groupby("smoker")[["age", "bmi", "children"]].mean()
similar_profile = (
    abs(profile.loc["yes", "age"] - profile.loc["no", "age"]) < 2
    and abs(profile.loc["yes", "bmi"] - profile.loc["no", "bmi"]) < 1
)
overlap_text = (
    f"every smoker pays more than three quarters of non-smokers"
    if smokers_above_ns_p75 == 100
    else f"{pct(smokers_above_ns_p75, 0)} of smokers pay more than three quarters of non-smokers"
)
print("\n=== Q3: smokers vs non-smokers ===")
print(by_smoker)
print(f"Mean difference: {diff:,.2f} ({diff_pct:.1f}%)")

order = ["no", "yes"]
fig, (ax_bar, ax_box) = plt.subplots(1, 2, figsize=(11, 5))
means = by_smoker.loc[order, "mean"]
bars = ax_bar.bar([SMOKER_NAMES[s] for s in order], means, color=[SMOKER_COLOURS[s] for s in order], width=0.6)
for bar, value in zip(bars, means):
    ax_bar.text(bar.get_x() + bar.get_width() / 2, value, money(value), ha="center", va="bottom", color=INK)
ax_bar.set_ylim(0, means.max() * 1.15)
ax_bar.set_title(parse_math=False, label="Mean charges")
ax_bar.set_ylabel("Mean annual charges (USD)")
ax_bar.yaxis.set_major_formatter(DOLLARS_K)
ax_bar.grid(axis="x", visible=False)

box = ax_box.boxplot(
    [clean.loc[clean["smoker"] == s, "charges"] for s in order],
    tick_labels=[SMOKER_NAMES[s] for s in order],
    patch_artist=True,
    widths=0.5,
    medianprops={"color": INK, "linewidth": 2},
    flierprops={"marker": "o", "markersize": 4, "markerfacecolor": "none", "markeredgecolor": MUTED},
)
for patch, s in zip(box["boxes"], order):
    patch.set_facecolor(SMOKER_COLOURS[s])
    patch.set_alpha(0.8)
ax_box.set_title(parse_math=False, label="Spread of charges (box = middle 50%)")
ax_box.set_ylabel("Annual charges (USD)")
ax_box.yaxis.set_major_formatter(DOLLARS_K)
ax_box.grid(axis="x", visible=False)
fig.suptitle(parse_math=False, t=
    f"Smokers' mean charges are {ratio:.1f}x non-smokers' ({money(diff)} more per year)",
    x=0.01, ha="left", fontweight="bold", fontsize=13,
)
q3_chart = save(fig, "q3_smokers_vs_non_smokers.png")

by_smoker_display = by_smoker.rename(index=SMOKER_NAMES)
section(
    f"""
## Q3 — Do smokers have higher charges? By how much?

**Finding:** Yes. The mean charge for smokers is **{money(smoker_mean)}** against
**{money(non_smoker_mean)}** for non-smokers: **{money(diff)} higher ({pct(diff_pct, 0)}
more, {ratio:.1f}x)**. The medians tell the same story ({money(median_diff)} apart).
The distributions barely overlap: {overlap_text}
(non-smoker 75th percentile = {money(non_smoker_p75)}).

**Evidence:** group summary below and `{q3_chart}` (bar chart of means plus box plots of spread).

{md_table(by_smoker_display, {"count": str, **money_stats_formats(["mean", "median", "std"])})}

![Smokers vs non-smokers]({q3_chart})

**Qualification:** This is an association in the observed data, not proof that smoking
alone causes the difference. Smokers are only {pct(smoker_share, 0)} of the sample
({by_smoker.loc['yes', 'count']} people). Average age is
{profile.loc['yes', 'age']:.1f} for smokers vs {profile.loc['no', 'age']:.1f} for non-smokers and
average BMI {profile.loc['yes', 'bmi']:.1f} vs {profile.loc['no', 'bmi']:.1f},
{"so age and BMI differences do not explain the gap" if similar_profile else "so differences in age or BMI may explain part of the gap"},
but unmeasured factors (health history, coverage) could.
"""
)

# --------------------------------------------------------------------------- #
# Q4 - Age vs charges
# --------------------------------------------------------------------------- #
r_age = clean["age"].corr(clean["charges"])
rho_age = spearman(clean["age"], clean["charges"])
r_age_by_smoker = {s: g["age"].corr(g["charges"]) for s, g in clean.groupby("smoker")}
age_bands = pd.cut(clean["age"], bins=[18, 30, 40, 50, 65], right=False,
                   labels=["18-29", "30-39", "40-49", "50-64"])
by_age_band = clean.groupby(age_bands, observed=True)["charges"].agg(count="count", mean="mean", median="median")
by_age_band.index.name = "age band"
median_by_age = clean.groupby("age")["charges"].median()
slope_age, intercept_age = np.polyfit(clean["age"], clean["charges"], 1)
print("\n=== Q4: age vs charges ===")
print("Pearson correlation:", round(r_age, 3), "| Spearman:", round(rho_age, 3))
print(by_age_band)

fig, ax = plt.subplots(figsize=(9, 5.5))
ax.scatter(clean["age"], clean["charges"], s=14, alpha=0.45, color=BLUE, edgecolors="none", label="One person")
ax.plot(median_by_age.index, median_by_age.values, color=INK, linewidth=2, label="Median charge at each age")
ax.set_title(parse_math=False, label=f"Charges rise with age (r = {r_age:.2f}), but in separate bands, not one straight line")
ax.set_xlabel("Age (years)")
ax.set_ylabel("Annual charges (USD)")
ax.yaxis.set_major_formatter(DOLLARS_K)
ax.legend(loc="upper left")
q4_chart = save(fig, "q4_age_vs_charges.png")

monotonic = by_age_band["mean"].is_monotonic_increasing
section(
    f"""
## Q4 — How are age and charges related?

**Finding:** There is a **{strength(r_age)}** relationship: Pearson r = **{r_age:.2f}**
(Spearman rank correlation = {rho_age:.2f}).
{"The rank correlation is clearly higher than Pearson's r, so charges go up fairly consistently with age, but a straight line fits poorly because of the large jumps between the bands described below. " if rho_age - r_age > 0.1 else ""}On a straight-line summary, charges rise by
about {money(slope_age)} per extra year of age. Mean charges
{"rise in every age band" if monotonic else "do not rise steadily across age bands"},
from {money(by_age_band['mean'].iloc[0])} at {by_age_band.index[0]} to
{money(by_age_band['mean'].iloc[-1])} at {by_age_band.index[-1]}.

The scatter plot shows that a single straight line is not the whole story: the points
form **three roughly parallel bands**. Each band rises with age, but the gap between bands
is far larger than the effect of age. The lowest band holds most people (the median line
follows it). The bands line up with smoking status (see Q3 and Q5): within non-smokers
alone, r = {r_age_by_smoker['no']:.2f}; within smokers, r = {r_age_by_smoker['yes']:.2f}.

**Evidence:** `{q4_chart}` and the age-band table.

{md_table(by_age_band, {"count": str, **money_stats_formats(["mean", "median"])})}

![Age vs charges]({q4_chart})

**Qualification:** Correlation measures only linear association and does not show that
ageing causes higher charges. The sample covers ages {clean['age'].min()}-{clean['age'].max()}
only, so nothing can be said about children or people over {clean['age'].max()}.
"""
)

# --------------------------------------------------------------------------- #
# Q5 - BMI vs charges, split by smoking status
# --------------------------------------------------------------------------- #
r_bmi = clean["bmi"].corr(clean["charges"])
bmi_fit = {}
for s, g in clean.groupby("smoker"):
    slope, intercept = np.polyfit(g["bmi"], g["charges"], 1)
    bmi_fit[s] = {"r": g["bmi"].corr(g["charges"]), "slope": slope, "intercept": intercept}
clean["bmi_30_plus"] = np.where(clean["bmi"] >= 30, "BMI 30+", "BMI under 30")
bmi_split = clean.pivot_table(index="smoker", columns="bmi_30_plus", values="charges",
                              aggfunc=["count", "median", "mean"])
jump = {s: bmi_split.loc[s, ("mean", "BMI 30+")] - bmi_split.loc[s, ("mean", "BMI under 30")] for s in order}
print("\n=== Q5: BMI vs charges by smoker status ===")
print("Overall r:", round(r_bmi, 3), {s: round(v["r"], 3) for s, v in bmi_fit.items()})
print(bmi_split)

fig, ax = plt.subplots(figsize=(9, 5.5))
x_line = np.linspace(clean["bmi"].min(), clean["bmi"].max(), 50)
for s in order:
    g = clean[clean["smoker"] == s]
    ax.scatter(g["bmi"], g["charges"], s=14, alpha=0.45, color=SMOKER_COLOURS[s], edgecolors="none",
               label=f"{SMOKER_NAMES[s]} (r = {bmi_fit[s]['r']:.2f})")
    ax.plot(x_line, bmi_fit[s]["slope"] * x_line + bmi_fit[s]["intercept"], color=SMOKER_COLOURS[s], linewidth=2)
ax.set_title(parse_math=False, label=
    f"BMI goes with much higher charges for smokers (+{money(bmi_fit['yes']['slope'])} per BMI point)\n"
    f"but barely for non-smokers (+{money(bmi_fit['no']['slope'])})"
)
ax.set_xlabel("Body mass index (kg/m²)")
ax.set_ylabel("Annual charges (USD)")
ax.yaxis.set_major_formatter(DOLLARS_K)
ax.legend(title="Smoker status, lines = straight-line fit", loc="upper left")
q5_chart = save(fig, "q5_bmi_vs_charges_by_smoker.png")

bmi_split_display = pd.DataFrame(
    {
        "BMI band": [b for s in order for b in ["BMI under 30", "BMI 30+"]],
        "count": [int(bmi_split.loc[s, ("count", b)]) for s in order for b in ["BMI under 30", "BMI 30+"]],
        "mean": [bmi_split.loc[s, ("mean", b)] for s in order for b in ["BMI under 30", "BMI 30+"]],
        "median": [bmi_split.loc[s, ("median", b)] for s in order for b in ["BMI under 30", "BMI 30+"]],
    },
    index=pd.Index([SMOKER_NAMES[s] for s in order for _ in range(2)], name="group"),
)
section(
    f"""
## Q5 — Does the BMI relationship differ by smoking status?

**Finding:** Yes, strongly. Across everyone, the BMI–charges association is only
{strength(r_bmi).split()[0]} (r = {r_bmi:.2f}). Split by smoking status, the picture changes:

- **Smokers:** r = {bmi_fit['yes']['r']:.2f}; charges rise by about
  **{money(bmi_fit['yes']['slope'])} per BMI point**. Smokers with BMI 30+ pay on average
  **{money(jump['yes'])} more** than smokers under 30.
- **Non-smokers:** r = {bmi_fit['no']['r']:.2f}; only about
  **{money(bmi_fit['no']['slope'])} per BMI point**, and BMI 30+ adds just
  {money(jump['no'])} on average.

So BMI on its own says little, but **high BMI combined with smoking** goes with the
highest charges in the data. This interaction is hidden when everyone is plotted together.

**Evidence:** `{q5_chart}` (one set of axes, colour = smoker status) and the table below.
Q7 breaks BMI into four bands.

{md_table(bmi_split_display, {"count": str, **money_stats_formats(["mean", "median"])})}

![BMI vs charges by smoker status]({q5_chart})

**Qualification:** The straight-line slopes are descriptive summaries, not causal effects.
The smoker group is small ({by_smoker.loc['yes', 'count']} people), so its slope is less
certain than the non-smoker one.
"""
)

# --------------------------------------------------------------------------- #
# Q6 - Regions
# --------------------------------------------------------------------------- #
region_stats = clean.groupby("region")["charges"].agg(
    count="count", mean="mean", median="median", std="std", min="min", max="max"
).sort_values("mean", ascending=False)
region_stats["smoker share"] = clean.groupby("region")["smoker"].apply(lambda s: (s == "yes").mean() * 100)
non_smoker_region_mean = clean[clean["smoker"] == "no"].groupby("region")["charges"].mean()
top_region = region_stats.index[0]
bottom_region = region_stats.index[-1]
gap = region_stats["mean"].iloc[0] - region_stats["mean"].iloc[-1]
typical_within_std = region_stats["std"].mean()
eta_region = eta_squared(clean, "region")
print("\n=== Q6: regions ===")
print(region_stats)

regions_sorted = list(region_stats.index)
fig, (ax_bar, ax_box) = plt.subplots(1, 2, figsize=(12, 5))
bars = ax_bar.bar(regions_sorted, region_stats["mean"], color=BLUE, width=0.6)
for bar, value in zip(bars, region_stats["mean"]):
    ax_bar.text(bar.get_x() + bar.get_width() / 2, value, money(value), ha="center", va="bottom", color=INK)
ax_bar.set_ylim(0, region_stats["mean"].max() * 1.15)
ax_bar.set_title(parse_math=False, label="Mean charges, sorted (axis starts at $0)")
ax_bar.set_xlabel("Region")
ax_bar.set_ylabel("Mean annual charges (USD)")
ax_bar.yaxis.set_major_formatter(DOLLARS_K)
ax_bar.grid(axis="x", visible=False)

box = ax_box.boxplot(
    [clean.loc[clean["region"] == r, "charges"] for r in regions_sorted],
    tick_labels=regions_sorted,
    patch_artist=True,
    widths=0.5,
    medianprops={"color": INK, "linewidth": 2},
    flierprops={"marker": "o", "markersize": 4, "markerfacecolor": "none", "markeredgecolor": MUTED},
)
for patch in box["boxes"]:
    patch.set_facecolor(BLUE)
    patch.set_alpha(0.35)
ax_box.set_title(parse_math=False, label="Spread within each region")
ax_box.set_xlabel("Region")
ax_box.set_ylabel("Annual charges (USD)")
ax_box.yaxis.set_major_formatter(DOLLARS_K)
ax_box.grid(axis="x", visible=False)
fig.suptitle(parse_math=False, t=
    f"The {top_region} has the highest mean, but the {money(gap)} regional gap is small "
    f"next to the ~{money(typical_within_std)} spread inside each region",
    x=0.01, ha="left", fontweight="bold", fontsize=13,
)
q6_chart = save(fig, "q6_charges_by_region.png")

top_smoker_rank = int(region_stats["smoker share"].rank(ascending=False)[top_region])
gap_is_small = gap < 0.5 * typical_within_std
median_leader = region_stats["median"].idxmax()
median_text = (
    f"The medians do not even follow the same order: the highest median is in the {median_leader}."
    if median_leader != top_region
    else f"The {top_region} also has the highest median."
)
section(
    f"""
## Q6 — Which region has the highest average charges?

**Finding:** The **{top_region}** has the highest mean charge
(**{money(region_stats.loc[top_region, 'mean'])}**) and the {bottom_region} the lowest
({money(region_stats.loc[bottom_region, 'mean'])}): a gap of {money(gap)}.
{"That difference matters little in practice." if gap_is_small else "That difference is noticeable."} It is about
{gap / typical_within_std:.2f} of a typical within-region standard deviation
({money(typical_within_std)}){", the box plots overlap almost completely," if gap_is_small else ","} and region
explains only {pct(eta_region * 100)} of the variation in charges. {median_text}

**Evidence:** sorted bar chart and box plots in `{q6_chart}`; table below.

{md_table(region_stats, {"count": str, **money_stats_formats(["mean", "median", "std", "min", "max"]), "smoker share": pct})}

![Charges by region]({q6_chart})

**Qualification:** The {top_region} also has the {"highest" if top_smoker_rank == 1 else f"no. {top_smoker_rank}"}
share of smokers ({pct(region_stats.loc[top_region, 'smoker share'], 0)}), so part of its
higher mean may come from who lives there rather than the region itself. Among
non-smokers only, regional means range from {money(non_smoker_region_mean.min())} to
{money(non_smoker_region_mean.max())}. Four broad regions also hide local price differences.
"""
)

# --------------------------------------------------------------------------- #
# Q7 - Smoker status x BMI band
# --------------------------------------------------------------------------- #
bmi_labels = ["Under 18.5", "18.5–25", "25–30", "30+"]
clean["bmi_band"] = pd.cut(clean["bmi"], bins=[-float("inf"), 18.5, 25, 30, float("inf")],
                           labels=bmi_labels, right=False)
q7 = clean.groupby(["smoker", "bmi_band"], observed=True)["charges"].agg(["count", "mean", "median"])
SMALL_N = 30
small_cells = q7[q7["count"] < SMALL_N]
print("\n=== Q7: smoker status x BMI band ===")
print(q7)

fig, ax = plt.subplots(figsize=(10, 5.5))
x = np.arange(len(bmi_labels))
width = 0.38
for i, s in enumerate(order):
    sub = q7.loc[s].reindex(bmi_labels)
    positions = x + (i - 0.5) * width
    ax.bar(positions, sub["mean"].fillna(0), width=width - 0.03, color=SMOKER_COLOURS[s], label=SMOKER_NAMES[s])
    for pos, (mean_value, n) in zip(positions, zip(sub["mean"], sub["count"])):
        if pd.notna(mean_value):
            ax.text(pos, mean_value, f"n={int(n)}", ha="center", va="bottom", fontsize=9, color=MUTED)
ax.set_xticks(x, bmi_labels)
ax.set_xlabel("BMI band (kg/m²)")
ax.set_ylabel("Mean annual charges (USD)")
ax.yaxis.set_major_formatter(DOLLARS_K)
ax.set_ylim(0, q7["mean"].max() * 1.12)
ax.grid(axis="x", visible=False)
ax.legend(title="Smoker status", loc="upper left")
smoker_30 = q7.loc[("yes", "30+"), "mean"]
smoker_25 = q7.loc[("yes", "25–30"), "mean"]
ax.set_title(parse_math=False, label=
    f"Smokers in the 30+ BMI band average {money(smoker_30)}, {money(smoker_30 - smoker_25)} more than\n"
    f"smokers at 25–30; non-smokers' means rise only gently from band to band"
)
q7_chart = save(fig, "q7_charges_by_smoker_and_bmi_band.png")

q7_display = q7.rename(index=SMOKER_NAMES, level="smoker")
non_smoker_band_means = q7.loc["no", "mean"]
small_cells_text = (
    "Every cell has at least 30 people."
    if small_cells.empty
    else "Cells with fewer than 30 people are unstable: "
    + ", ".join(f"{SMOKER_NAMES[s]} / {b} (n={int(n)})" for (s, b), n in small_cells["count"].items())
    + ". Their means should not be over-interpreted."
)
section(
    f"""
## Q7 — Charges by smoker status and BMI band

**Finding:** Within non-smokers, mean charges range only from
{money(non_smoker_band_means.min())} to {money(non_smoker_band_means.max())} across the
four BMI bands. Within smokers, the **30+ band stands apart at {money(smoker_30)}**, about
{money(smoker_30 - smoker_25)} more than smokers in the 25–30 band and
{smoker_30 / q7.loc[('no', '30+'), 'mean']:.1f}x non-smokers in the same 30+ band.
The combination "smoker + BMI 30+" is the highest-charge group in the dataset.

**Evidence:** table below (every cell reports its count) and `{q7_chart}`.

{md_table(q7_display, {"count": str, **money_stats_formats(["mean", "median"])})}

![Charges by smoker status and BMI band]({q7_chart})

**Qualification:** {small_cells_text} BMI bands are used here only to group the records;
they are not medical diagnoses.
"""
)

# --------------------------------------------------------------------------- #
# Q8 - Best single column
# --------------------------------------------------------------------------- #
numeric_corr = clean[["age", "bmi", "children", "charges"]].corr()["charges"].drop("charges")
print("\n=== Q8: one-column choice ===")
print(numeric_corr.sort_values(ascending=False))
rows = []
for col, r in numeric_corr.items():
    rows.append({"column": col, "type": "numeric", "measure": f"Pearson r = {r:.2f}", "variance explained": r ** 2 * 100})
for col in VALID_CATEGORIES:
    group_means = clean.groupby(col)["charges"].mean()
    rows.append({
        "column": col,
        "type": "categorical",
        "measure": f"group means {money(group_means.min())}–{money(group_means.max())}",
        "variance explained": eta_squared(clean, col) * 100,
    })
q8 = pd.DataFrame(rows).set_index("column").sort_values("variance explained", ascending=False)
best = q8.index[0]
runner_up = q8.index[1]
print(q8)

fig, ax = plt.subplots(figsize=(9, 4.5))
plot_order = q8.sort_values("variance explained")
colours = [BLUE if c == best else GREY for c in plot_order.index]
ax.barh(plot_order.index, plot_order["variance explained"], color=colours, height=0.6)
for y, value in enumerate(plot_order["variance explained"]):
    ax.text(value + 0.6, y, pct(value), va="center", color=INK)
ax.set_xlim(0, q8["variance explained"].max() * 1.15)
ax.set_xlabel("Share of variation in charges explained (%): r² for numeric, η² for categorical")
ax.set_ylabel("Column")
ax.grid(axis="y", visible=False)
ax.set_title(parse_math=False, label=
    f"'{best}' explains {pct(q8.loc[best, 'variance explained'], 0)} of the variation in charges; "
    f"next best '{runner_up}' explains {pct(q8.loc[runner_up, 'variance explained'], 0)}"
)
q8_chart = save(fig, "q8_one_column_choice.png")

section(
    f"""
## Q8 — If you could use only one column, which would you choose?

**Finding:** **`{best}`.** On its own it accounts for about
**{pct(q8.loc[best, 'variance explained'], 0)}** of the variation in charges, about
{q8.loc[best, 'variance explained'] / q8.loc[runner_up, 'variance explained']:.1f}x as much as the
next best column (`{runner_up}`, {pct(q8.loc[runner_up, 'variance explained'], 0)}).

**How it was judged:** To compare numeric and categorical columns on one scale, both
are expressed as the *share of variation in charges explained*:

- numeric columns: r² (square of the Pearson correlation, i.e. a straight-line fit);
- categorical columns: η² (eta squared), the share of total variation that lies
  between the group means.

**Consistency:** the smoker signal is visible in every summary used: means
({ratio:.1f}x), medians ({money(median_diff)} apart), box plots that barely overlap
(`{q3_chart}`), and the bands in the age and BMI scatter plots (`{q4_chart}`, `{q5_chart}`).

**Evidence:** table below and `{q8_chart}`.

{md_table(q8, {"variance explained": pct})}

![One-column comparison]({q8_chart})

**Qualification:** This is not a predictive model. r² only captures straight-line
association (age's banded pattern from Q4 is partly missed), and a strong association
is not a causal explanation. Smoking also interacts with BMI (Q5), so the best single
column still leaves much of the story out.
"""
)

# --------------------------------------------------------------------------- #
# Q9 - Limitations
# --------------------------------------------------------------------------- #
section(
    f"""
## Q9 — What can this dataset NOT tell you?

| Limitation | Why, in this dataset | What would be needed |
|---|---|---|
| **Causation** | The records are observational: people were not assigned to smoke or to a BMI. Every difference in Q3–Q8 is an association. | A randomised or longitudinal study following the same people over time, or at least a model that controls for confounders measured in richer data. |
| **Missing variables** | Only {len(EXPECTED_COLUMNS) - 1} explanatory columns exist. There is no medical history, diagnoses, prescriptions, insurance plan or coverage level, deductible, income, occupation or exercise. | Linked claims and medical records plus plan details for the same people. |
| **What "charges" means** | No column says whether charges are premiums, billed costs or insurer payouts, what year they cover, or the currency (assumed USD). | A data dictionary from the source, with the time period and definition. |
| **Smoking measured crudely** | `smoker` is just yes/no, with no information on how much, for how long, or when someone quit. | Pack-years, duration and quit date; ideally verified, not self-reported. |
| **Generalisation** | Ages run only {clean['age'].min()}–{clean['age'].max()}, there are {clean['region'].nunique()} broad US regions, and the sampling method is unknown. The widely shared version of this file is reported to be partly simulated from census figures, so it may not reflect any real insurer. | Documentation of how the sample was drawn; a representative sample covering children, over-{clean['age'].max()}s and other countries. |
| **Geography too coarse** | 4 regions hide state- and city-level prices and provider differences (Q6). | State or postcode, plus local price data. |
| **No identity or time** | No person ID or date, so repeated records cannot be confirmed (the Q1 duplicate) and changes over time cannot be studied. | A stable anonymous ID and a date for each record. |
| **Small subgroups** | Some smoker × BMI cells are small (Q7), so their means are unstable. | A larger sample, or confidence intervals reported with each mean. |
"""
)

# --------------------------------------------------------------------------- #
# Write FINDINGS.md
# --------------------------------------------------------------------------- #
weak_columns = [c for c in q8.index if q8.loc[c, "variance explained"] < 2]
header = f"""# Findings — medical insurance charges (Q1–Q9)

> Generated automatically by `analysis.py` from `insurance.csv` (pandas {pd.__version__}).
> Do not edit by hand: change the code and re-run `python analysis.py` instead.
> Charges are assumed to be US dollars per year.

**Summary:** {n_rows_clean:,} records after cleaning. Charges are {shape.split(':')[0]}
(median {money(q2['median'])}, mean {money(q2['mean'])}). Smoking is by far the strongest
single signal (smokers' mean charges are {ratio:.1f}x non-smokers'), especially combined with a
BMI of 30+. Age adds a steady rise ({strength(r_age)}, r = {r_age:.2f}).
{", ".join(f"`{c}`" for c in weak_columns)} each explain under 2% of the variation.
Every result describes associations, not causes.
"""
FINDINGS_FILE.write_text(header + "\n\n" + "\n\n".join(report) + "\n", encoding="utf-8")
print(f"\nWrote {FINDINGS_FILE.name} and {len(list(CHARTS_DIR.glob('*.png')))} charts in {CHARTS_DIR.name}/")
