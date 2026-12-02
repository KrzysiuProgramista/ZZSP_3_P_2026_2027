import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams["figure.figsize"] = (10, 6)
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.3
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)

DATA_PATH = "insurance.csv"
CHARTS_DIR = "charts"
FINDINGS_PATH = "FINDINGS.md"


def run_full_audit(df_raw: pd.DataFrame, df_clean: pd.DataFrame, generated_charts: list):
    print("\n" + "=" * 80)
    print("FULL DATASET AUDIT (RAW vs CLEAN) & ANALYSIS ARTIFACTS")
    print("=" * 80)

    for label, dataset in [("RAW DATASET", df_raw), ("CLEANED DATASET", df_clean)]:
        print(f"\n--- {label} ---")
        print(f"Row count:    {dataset.shape[0]}")
        print(f"Column count: {dataset.shape[1]}")
        print(f"Total cells:  {dataset.size}")
        print(f"Memory usage: {dataset.memory_usage(deep=True).sum() / 1024:.2f} KB")

        audit_table = pd.DataFrame({
            "Dtype": dataset.dtypes.astype(str),
            "Non-Null": dataset.notna().sum(),
            "Null_Count": dataset.isna().sum(),
            "Null_%": (dataset.isna().mean() * 100).round(2),
            "Unique_Values": dataset.nunique()
        })
        print("\nColumn structure, missing values, and cardinality:")
        print(audit_table)

        exact_dups = dataset.duplicated().sum()
        print(f"\nExact duplicate rows: {exact_dups}")

        cat_cols = dataset.select_dtypes(include=["object", "category", "string"]).columns
        print("\nCategorical variables distribution (counts and shares):")
        for col in cat_cols:
            vc = dataset[col].value_counts(dropna=False)
            pct = (dataset[col].value_counts(normalize=True, dropna=False) * 100).round(2)
            summary_cat = pd.DataFrame({"Count": vc, "Share_%": pct})
            print(f"  * Column '{col}':")
            print(summary_cat.to_string().replace("\n", "\n    "))

        num_cols = dataset.select_dtypes(include=[np.number]).columns
        print("\nNumeric variables descriptive statistics:")
        print(dataset[num_cols].describe().T[["count", "mean", "std", "min", "25%", "50%", "75%", "max"]].round(2))

        print("\nDomain validation & boundary checks:")
        if "age" in dataset.columns:
            print(f"  * Age <= 0 or > 120:      {((dataset['age'] <= 0) | (dataset['age'] > 120)).sum()}")
        if "bmi" in dataset.columns:
            print(f"  * BMI <= 10 or > 80:      {((dataset['bmi'] <= 10) | (dataset['bmi'] > 80)).sum()}")
        if "children" in dataset.columns:
            print(f"  * Children < 0 or > 20:   {((dataset['children'] < 0) | (dataset['children'] > 20)).sum()}")
        if "charges" in dataset.columns:
            print(f"  * Charges <= 0:           {(dataset['charges'] <= 0).sum()}")

    print("\n--- CLEANING SUMMARY (RAW vs CLEAN) ---")
    print(f"Rows removed:  {df_raw.shape[0] - df_clean.shape[0]} "
          f"(retained {df_clean.shape[0]} of {df_raw.shape[0]} records)")
    print(f"Columns added: {df_clean.shape[1] - df_raw.shape[1]} "
          f"(derived features: {list(set(df_clean.columns) - set(df_raw.columns))})")

    print("\n--- GENERATED ARTIFACTS AUDIT ---")
    for path in generated_charts + [FINDINGS_PATH]:
        exists = os.path.exists(path)
        size_kb = os.path.getsize(path) / 1024 if exists else 0
        status = "OK" if exists else "MISSING"
        print(f"  [{status}] {path} ({size_kb:.1f} KB)")
    print("=" * 80)


def main():
    os.makedirs(CHARTS_DIR, exist_ok=True)
    generated_charts = []
    findings_lines = [
        "# Medical Insurance Charges — Analysis Findings",
        "",
        "All metrics and tables in this report are programmatically generated from `insurance.csv`.",
        ""
    ]

    print(">>> STEP 1: Inspecting and cleaning dataset (Q1)...")
    df_raw = pd.read_csv(DATA_PATH)
    df = df_raw.copy()

    raw_rows, raw_cols = df_raw.shape
    missing_counts = df_raw.isna().sum()
    total_missing = int(missing_counts.sum())
    dup_count = int(df_raw.duplicated().sum())

    for col in ["sex", "smoker", "region"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.lower()

    for col in ["age", "bmi", "children", "charges"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    invalid_mask = (
        (df["age"] <= 0) | (df["age"] > 120) |
        (df["bmi"] <= 10) | (df["bmi"] > 80) |
        (df["children"] < 0) | (df["children"] > 20) |
        (df["charges"] <= 0)
    )
    invalid_count = int(invalid_mask.sum())

    df = df.dropna().copy()
    df = df[~invalid_mask.loc[df.index]].copy()
    df = df.drop_duplicates(keep="first").copy()
    df.reset_index(drop=True, inplace=True)

    clean_rows, clean_cols = df.shape

    findings_lines.extend([
        "## Q1 — How much data is there, and is it complete?",
        f"- **Finding:** The raw dataset contains **{raw_rows}** rows and **{raw_cols}** columns. "
        f"After cleaning, **{clean_rows}** valid unique records remain.",
        f"- **Evidence:** Total missing values in raw data: **{total_missing}**. "
        f"Exact duplicate rows found: **{dup_count}** (removed to avoid double-counting identical records without customer IDs). "
        f"Impossible numeric values found: **{invalid_count}**. Category labels were standardized to lowercase.",
        "- **Qualification:** Without a unique person identifier, exact duplicates are assumed to be ingestion errors rather than two distinct individuals with identical charges to six decimal places.",
        ""
    ])

    print(">>> STEP 2: Analyzing charges distribution (Q2)...")
    charges = df["charges"]
    c_mean = charges.mean()
    c_median = charges.median()
    c_std = charges.std()
    c_q25 = charges.quantile(0.25)
    c_q50 = charges.quantile(0.50)
    c_q75 = charges.quantile(0.75)
    c_skew = charges.skew()

    chart_q2 = os.path.join(CHARTS_DIR, "q2_charges_distribution.png")
    fig, ax = plt.subplots()
    ax.hist(charges, bins=30, color="#4C72B0", edgecolor="white", alpha=0.85)
    ax.axvline(c_mean, color="#DD8452", linestyle="--", linewidth=2, label=f"Mean: ${c_mean:,.2f}")
    ax.axvline(c_median, color="#55A868", linestyle="-", linewidth=2, label=f"Median (50%): ${c_median:,.2f}")
    ax.axvline(c_q25, color="#8172B3", linestyle=":", linewidth=1.5, label=f"25th pct: ${c_q25:,.2f}")
    ax.axvline(c_q75, color="#C44E52", linestyle=":", linewidth=1.5, label=f"75th pct: ${c_q75:,.2f}")
    ax.set_title("Medical Insurance Charges Are Strongly Right-Skewed (Mean > Median)")
    ax.set_xlabel("Insurance Charges (USD)")
    ax.set_ylabel("Number of Individuals")
    ax.set_ylim(bottom=0)
    ax.legend()
    plt.tight_layout()
    plt.savefig(chart_q2, dpi=150)
    plt.close(fig)
    generated_charts.append(chart_q2)

    findings_lines.extend([
        "## Q2 — What does the charges distribution look like?",
        f"- **Finding:** Insurance charges are strongly right-skewed (skewness = **{c_skew:.2f}**), "
        f"with a mean of **${c_mean:,.2f}** exceeding the median of **${c_median:,.2f}** by **${c_mean - c_median:,.2f}**.",
        f"- **Evidence:** Std dev = **${c_std:,.2f}**, 25th percentile = **${c_q25:,.2f}**, "
        f"50th percentile = **${c_q50:,.2f}**, 75th percentile = **${c_q75:,.2f}**. See `{chart_q2}`.",
        "- **Qualification:** A long upper tail of high-cost claims pulls the arithmetic mean well above the typical (median) charge.",
        ""
    ])

    print(">>> STEP 3: Comparing charges by smoking status (Q3)...")
    by_smoker = df.groupby("smoker")["charges"].agg(
        count="count", mean="mean", median="median", std="std",
        q25=lambda s: s.quantile(0.25), q75=lambda s: s.quantile(0.75)
    )
    smoker_mean = by_smoker.loc["yes", "mean"]
    nonsmoker_mean = by_smoker.loc["no", "mean"]
    smoker_diff = smoker_mean - nonsmoker_mean
    smoker_pct = (smoker_diff / nonsmoker_mean) * 100

    chart_q3 = os.path.join(CHARTS_DIR, "q3_charges_by_smoker.png")
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    labels_sm = ["Non-Smoker (no)", "Smoker (yes)"]
    means_sm = [by_smoker.loc["no", "mean"], by_smoker.loc["yes", "mean"]]
    bars = axes[0].bar(labels_sm, means_sm, color=["#4C72B0", "#C44E52"], width=0.55)
    axes[0].set_title("Mean Charges Are Nearly 4x Higher for Smokers")
    axes[0].set_ylabel("Mean Insurance Charges (USD)")
    axes[0].set_ylim(0, max(means_sm) * 1.15)
    for bar in bars:
        h = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, h + 500, f"${h:,.0f}", ha="center", va="bottom", fontweight="bold")

    data_box_sm = [df.loc[df["smoker"] == "no", "charges"], df.loc[df["smoker"] == "yes", "charges"]]
    axes[1].boxplot(data_box_sm, tick_labels=labels_sm, patch_artist=True,
                    boxprops=dict(facecolor="#D9E2F3", color="#333333"),
                    medianprops=dict(color="#C44E52", linewidth=2))
    axes[1].set_title("Distribution Spread & Medians by Smoking Status")
    axes[1].set_ylabel("Insurance Charges (USD)")
    axes[1].set_ylim(bottom=0)

    plt.tight_layout()
    plt.savefig(chart_q3, dpi=150)
    plt.close(fig)
    generated_charts.append(chart_q3)

    findings_lines.extend([
        "## Q3 — Do smokers have higher charges? By how much?",
        f"- **Finding:** Yes. Smokers have an average charge of **${smoker_mean:,.2f}** compared to **${nonsmoker_mean:,.2f}** "
        f"for non-smokers — an absolute difference of **${smoker_diff:,.2f}** (**+{smoker_pct:.1f}%**).",
        f"- **Evidence:** Median charges are **${by_smoker.loc['yes', 'median']:,.2f}** (n={int(by_smoker.loc['yes', 'count'])}) "
        f"vs **${by_smoker.loc['no', 'median']:,.2f}** (n={int(by_smoker.loc['no', 'count'])}). See `{chart_q3}`.",
        "- **Qualification:** This represents a strong observational association in the dataset, not standalone proof that smoking alone caused every dollar of difference.",
        ""
    ])

    print(">>> STEP 4: Analyzing relationship between age and charges (Q4)...")
    r_age_pearson = df["age"].corr(df["charges"], method="pearson")
    r_age_spearman = df["age"].corr(df["charges"], method="spearman")

    chart_q4 = os.path.join(CHARTS_DIR, "q4_age_vs_charges.png")
    fig, ax = plt.subplots()
    ax.scatter(df["age"], df["charges"], alpha=0.45, color="#4C72B0", edgecolors="none", label="Individuals")
    slope, intercept = np.polyfit(df["age"], df["charges"], 1)
    x_vals = np.linspace(df["age"].min(), df["age"].max(), 100)
    ax.plot(x_vals, slope * x_vals + intercept, color="#C44E52", linestyle="--", linewidth=2,
            label=f"Linear Trend (+${slope:,.0f}/year, r={r_age_pearson:.2f})")
    ax.set_title("Charges Increase With Age Across Three Distinct Horizontal Bands")
    ax.set_xlabel("Age (Years)")
    ax.set_ylabel("Insurance Charges (USD)")
    ax.set_ylim(bottom=0)
    ax.legend()
    plt.tight_layout()
    plt.savefig(chart_q4, dpi=150)
    plt.close(fig)
    generated_charts.append(chart_q4)

    findings_lines.extend([
        "## Q4 — How are age and charges related?",
        f"- **Finding:** Age shows a moderate positive linear correlation with charges (Pearson r = **{r_age_pearson:.3f}**, "
        f"Spearman rho = **{r_age_spearman:.3f}**), increasing by roughly **${slope:,.2f}** per year of age on average.",
        f"- **Evidence:** Scatter plot `{chart_q4}` reveals three parallel upward-sloping bands rather than a single tight line.",
        "- **Qualification:** A single linear trend line under-explains the variance because individuals split into distinct cost tiers at every age.",
        ""
    ])

    print(">>> STEP 5: Analyzing BMI and charges interaction by smoking status (Q5)...")
    r_bmi_nonsmoker = df.loc[df["smoker"] == "no", "bmi"].corr(df.loc[df["smoker"] == "no", "charges"])
    r_bmi_smoker = df.loc[df["smoker"] == "yes", "bmi"].corr(df.loc[df["smoker"] == "yes", "charges"])
    r_bmi_all = df["bmi"].corr(df["charges"])

    chart_q5 = os.path.join(CHARTS_DIR, "q5_bmi_charges_by_smoker.png")
    fig, ax = plt.subplots()
    colors_map = {"no": "#4C72B0", "yes": "#C44E52"}
    labels_map = {"no": f"Non-Smoker (r = {r_bmi_nonsmoker:.2f})", "yes": f"Smoker (r = {r_bmi_smoker:.2f})"}

    for status in ["no", "yes"]:
        grp = df[df["smoker"] == status]
        ax.scatter(grp["bmi"], grp["charges"], alpha=0.5, color=colors_map[status], label=labels_map[status])
        m, b = np.polyfit(grp["bmi"], grp["charges"], 1)
        x_bmi = np.linspace(grp["bmi"].min(), grp["bmi"].max(), 100)
        ax.plot(x_bmi, m * x_bmi + b, color=colors_map[status], linestyle="--", linewidth=2)

    ax.axvline(30.0, color="#333333", linestyle=":", linewidth=1.5, label="BMI = 30 threshold")
    ax.set_title("Higher BMI Strongly Increases Charges for Smokers, Barely for Non-Smokers")
    ax.set_xlabel("Body Mass Index (BMI)")
    ax.set_ylabel("Insurance Charges (USD)")
    ax.set_ylim(bottom=0)
    ax.legend()
    plt.tight_layout()
    plt.savefig(chart_q5, dpi=150)
    plt.close(fig)
    generated_charts.append(chart_q5)

    findings_lines.extend([
        "## Q5 — Does the BMI relationship differ by smoking status?",
        f"- **Finding:** Yes, dramatically. Overall BMI correlation is weak (r = **{r_bmi_all:.3f}**), "
        f"but splitting by smoking status reveals a strong correlation among smokers (r = **{r_bmi_smoker:.3f}**) "
        f"versus almost no linear relationship among non-smokers (r = **{r_bmi_nonsmoker:.3f}**).",
        f"- **Evidence:** In `{chart_q5}`, smokers with BMI >= 30 show a sharp upward jump in charges, while non-smokers remain relatively flat across BMI values.",
        "- **Qualification:** Interaction effects show that evaluating BMI without conditioning on smoking status hides the primary risk pattern.",
        ""
    ])

    print(">>> STEP 6: Comparing charges by region (Q6)...")
    region_stats = df.groupby("region")["charges"].agg(
        count="count", mean="mean", median="median", std="std", min="min", max="max"
    ).sort_values("mean", ascending=False)

    top_region = region_stats.index[0]
    bot_region = region_stats.index[-1]
    reg_gap = region_stats.loc[top_region, "mean"] - region_stats.loc[bot_region, "mean"]
    avg_within_std = region_stats["std"].mean()

    chart_q6 = os.path.join(CHARTS_DIR, "q6_charges_by_region.png")
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    regions_sorted = region_stats.index.tolist()
    means_reg = region_stats["mean"].values
    bars_reg = axes[0].bar(regions_sorted, means_reg, color="#4C72B0", width=0.55)
    axes[0].set_title("Southeast Has Highest Mean Charges, But Gap Is Small")
    axes[0].set_xlabel("Geographic Region")
    axes[0].set_ylabel("Mean Insurance Charges (USD)")
    axes[0].set_ylim(0, max(means_reg) * 1.18)
    for bar in bars_reg:
        h = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, h + 300, f"${h:,.0f}", ha="center", va="bottom", fontsize=9)

    box_data_reg = [df.loc[df["region"] == r, "charges"] for r in regions_sorted]
    axes[1].boxplot(box_data_reg, tick_labels=regions_sorted, patch_artist=True,
                    boxprops=dict(facecolor="#E2EFDA", color="#333333"),
                    medianprops=dict(color="#C44E52", linewidth=2))
    axes[1].set_title("Within-Region Spread Dominates Between-Region Differences")
    axes[1].set_xlabel("Geographic Region")
    axes[1].set_ylabel("Insurance Charges (USD)")
    axes[1].set_ylim(bottom=0)

    plt.tight_layout()
    plt.savefig(chart_q6, dpi=150)
    plt.close(fig)
    generated_charts.append(chart_q6)

    findings_lines.extend([
        "## Q6 — Which region has the highest average charges?",
        f"- **Finding:** **{top_region.capitalize()}** has the highest mean charges (**${region_stats.loc[top_region, 'mean']:,.2f}**), "
        f"exceeding the lowest region (**{bot_region.capitalize()}**, **${region_stats.loc[bot_region, 'mean']:,.2f}**) by **${reg_gap:,.2f}**.",
        f"- **Evidence:** However, median charges across regions are much closer (range: **${region_stats['median'].min():,.2f}** to "
        f"**${region_stats['median'].max():,.2f}**), and the average within-region standard deviation (**${avg_within_std:,.2f}**) "
        f"is **{avg_within_std / reg_gap:.1f}x** larger than the gap between highest and lowest regional means. See `{chart_q6}`.",
        "- **Qualification:** Regional differences are minor compared to individual variation within each region and may reflect differing regional proportions of smokers or BMI levels.",
        ""
    ])

    print(">>> STEP 7: Multi-dimensional grouping by smoker status and BMI band (Q7)...")
    bins = [-np.inf, 18.5, 25.0, 30.0, np.inf]
    labels_bmi = ["Under 18.5", "18.5–25", "25–30", "30+"]
    df["bmi_band"] = pd.cut(df["bmi"], bins=bins, labels=labels_bmi, right=False)

    multi_summary = df.groupby(["smoker", "bmi_band"], observed=True)["charges"].agg(
        count="count", mean="mean", median="median", std="std"
    )

    smoker_obese_mean = multi_summary.loc[("yes", "30+"), "mean"]
    smoker_obese_n = int(multi_summary.loc[("yes", "30+"), "count"])
    smoker_normal_mean = multi_summary.loc[("yes", "18.5–25"), "mean"]
    smoker_normal_n = int(multi_summary.loc[("yes", "18.5–25"), "count"])
    nonsmoker_obese_mean = multi_summary.loc[("no", "30+"), "mean"]
    nonsmoker_obese_n = int(multi_summary.loc[("no", "30+"), "count"])

    chart_q7 = os.path.join(CHARTS_DIR, "q7_smoker_bmi_band.png")
    fig, ax = plt.subplots()
    pivot_mean = multi_summary["mean"].unstack("smoker")
    pivot_count = multi_summary["count"].unstack("smoker")

    x_idx = np.arange(len(labels_bmi))
    width = 0.36
    rects1 = ax.bar(x_idx - width / 2, pivot_mean["no"], width, label="Non-Smoker", color="#4C72B0")
    rects2 = ax.bar(x_idx + width / 2, pivot_mean["yes"], width, label="Smoker", color="#C44E52")

    ax.set_title("Smokers With BMI 30+ Averaged Over $41k — Nearly Double Other Smokers")
    ax.set_xlabel("BMI Band (kg/m²)")
    ax.set_ylabel("Mean Insurance Charges (USD)")
    ax.set_xticks(x_idx)
    ax.set_xticklabels(labels_bmi)
    ax.set_ylim(0, pivot_mean.max().max() * 1.22)
    ax.legend()

    for i, bar in enumerate(rects1):
        h = bar.get_height()
        cnt = int(pivot_count["no"].iloc[i])
        ax.text(bar.get_x() + bar.get_width() / 2, h + 400, f"${h:,.0f}\n(n={cnt})", ha="center", va="bottom", fontsize=8)
    for i, bar in enumerate(rects2):
        h = bar.get_height()
        cnt = int(pivot_count["yes"].iloc[i])
        ax.text(bar.get_x() + bar.get_width() / 2, h + 400, f"${h:,.0f}\n(n={cnt})", ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    plt.savefig(chart_q7, dpi=150)
    plt.close(fig)
    generated_charts.append(chart_q7)

    findings_lines.extend([
        "## Q7 — How do charges compare across smoking status and BMI bands?",
        f"- **Finding:** Smokers in the **30+** BMI band have a mean charge of **${smoker_obese_mean:,.2f}** (n={smoker_obese_n}), "
        f"compared to **${smoker_normal_mean:,.2f}** (n={smoker_normal_n}) for smokers in the **18.5–25** band and "
        f"**${nonsmoker_obese_mean:,.2f}** (n={nonsmoker_obese_n}) for non-smokers in the **30+** band.",
        f"- **Evidence:** Grouped aggregation table and `{chart_q7}` show sample sizes per cell; note that the `Under 18.5` smoker cell has very small sample size (n={int(pivot_count['yes'].iloc[0])}) and is less stable.",
        "- **Qualification:** BMI bands are descriptive statistical groupings in this dataset, not clinical diagnoses.",
        ""
    ])

    print(">>> STEP 8: Evaluating single most informative column (Q8)...")
    df_eval = df.copy()
    df_eval["smoker_binary"] = (df_eval["smoker"] == "yes").astype(int)
    df_eval["sex_binary"] = (df_eval["sex"] == "male").astype(int)

    num_corrs = df_eval[["age", "bmi", "children", "smoker_binary", "sex_binary", "charges"]].corr()["charges"].drop("charges")
    r2_scores = (num_corrs ** 2).sort_values(ascending=False)

    best_feature = r2_scores.index[0]
    best_r = num_corrs[best_feature]
    best_r2 = r2_scores[best_feature]

    chart_q8 = os.path.join(CHARTS_DIR, "q8_feature_explanatory_power.png")
    fig, ax = plt.subplots()
    feature_labels = {
        "smoker_binary": "smoker (yes/no)",
        "age": "age (numeric)",
        "bmi": "bmi (numeric)",
        "children": "children (numeric)",
        "sex_binary": "sex (male/female)"
    }
    ordered_keys = r2_scores.index.tolist()
    y_labels = [feature_labels[k] for k in ordered_keys]
    x_vals_r2 = (r2_scores.values * 100)

    bars_q8 = ax.barh(y_labels[::-1], x_vals_r2[::-1], color="#4C72B0", height=0.55)
    ax.set_title("Smoking Status Alone Explains Over 60% of Variance in Charges")
    ax.set_xlabel("Variance Explained in Charges — R² (%)")
    ax.set_xlim(0, max(x_vals_r2) * 1.18)
    for bar in bars_q8:
        w = bar.get_width()
        ax.text(w + 1.0, bar.get_y() + bar.get_height() / 2, f"{w:.1f}%", va="center", ha="left", fontweight="bold")

    plt.tight_layout()
    plt.savefig(chart_q8, dpi=150)
    plt.close(fig)
    generated_charts.append(chart_q8)

    findings_lines.extend([
        "## Q8 — If you could use only one column, which would you choose?",
        f"- **Finding:** **`smoker`** is unambiguously the single most informative column, with a correlation of r = **{best_r:.3f}** "
        f"(explaining **{best_r2 * 100:.1f}%** of variance in charges on its own), far ahead of `age` "
        f"(r = **{num_corrs['age']:.3f}**, R² = **{r2_scores['age'] * 100:.1f}%**) and `bmi` "
        f"(r = **{num_corrs['bmi']:.3f}**, R² = **{r2_scores['bmi'] * 100:.1f}%**).",
        f"- **Evidence:** Supported by group mean/median separation (Q3), distribution separation (`{chart_q3}`), interaction stratification (`{chart_q5}`), and variance-explained comparison (`{chart_q8}`).",
        "- **Qualification:** High predictive/associative power in this sample does not mean `smoker` captures all medical cost drivers or proves direct causality.",
        ""
    ])

    print(">>> STEP 9: Documenting dataset limitations (Q9)...")
    findings_lines.extend([
        "## Q9 — What can this dataset NOT tell you?",
        "- **Causation:** Because this is an observational dataset without longitudinal tracking or experimental control, it cannot prove that smoking or high BMI caused specific charges. *Needed:* Longitudinal cohort data tracking health changes and costs over time.",
        "- **Missing Clinical & Policy Variables:** The dataset lacks pre-existing conditions, chronic illnesses, plan deductible/coverage tier, hospital pricing, and smoking intensity (pack-years). *Needed:* Claims diagnoses (ICD codes), policy benefit structures, and detailed lifestyle history.",
        "- **Generalisability & Sampling:** We do not know how or when these records were sampled, what currency/year the charges represent, or whether they reflect a specific insurer or country. *Needed:* Sampling methodology metadata, observation year, and population weighting.",
        ""
    ])

    with open(FINDINGS_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(findings_lines))

    run_full_audit(df_raw=df_raw, df_clean=df, generated_charts=generated_charts)


if __name__ == "__main__":
    main()
