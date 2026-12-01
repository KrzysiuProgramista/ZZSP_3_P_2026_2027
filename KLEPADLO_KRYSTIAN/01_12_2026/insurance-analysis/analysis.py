from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

CHARTS_DIR = Path("charts")
CHARTS_DIR.mkdir(exist_ok=True)

df_raw = pd.read_csv("insurance.csv")

print("=== Q1: DATA AUDIT ===")
print("Raw shape:", df_raw.shape)
print("Missing values:\n", df_raw.isna().sum())
print("Exact duplicates:", df_raw.duplicated().sum())
print("Duplicate rows:\n", df_raw[df_raw.duplicated(keep=False)])
print("Numeric summary:\n", df_raw.describe())
for col in ["sex", "smoker", "region"]:
    print(f"Categories ({col}):", df_raw[col].unique().tolist())

df = df_raw.drop_duplicates().copy()
print("Cleaned shape:", df.shape)

print("\n=== Q2: CHARGES DISTRIBUTION ===")
charges = df["charges"]
mean_c = charges.mean()
median_c = charges.median()
std_c = charges.std()
q25, q50, q75 = charges.quantile([0.25, 0.50, 0.75])
print(f"Mean: {mean_c:,.2f} | Median: {median_c:,.2f} | Std: {std_c:,.2f}")
print(f"25%: {q25:,.2f} | 50%: {q50:,.2f} | 75%: {q75:,.2f} | Skew: {charges.skew():.2f}")
plt.figure(figsize=(8, 5))
plt.hist(charges, bins=30, color="#4C78A8", edgecolor="white")
plt.axvline(mean_c, color="#E45756", linestyle="--", linewidth=2, label=f"Mean (${mean_c:,.0f})")
plt.axvline(median_c, color="#54A24B", linestyle="-", linewidth=2, label=f"Median (${median_c:,.0f})")
plt.title("Medical Insurance Charges Are Right-Skewed (Mean Exceeds Median)")
plt.xlabel("Charges (USD)")
plt.ylabel("Number of Individuals")
plt.legend()
plt.tight_layout()
plt.savefig(CHARTS_DIR / "q2_charges_distribution.png", dpi=150)
plt.close()

print("\n=== Q3: SMOKER COMPARISON ===")
by_smoker = df.groupby("smoker")["charges"].agg(count="count", mean="mean", median="median", std="std")
print(by_smoker)
diff_mean = by_smoker.loc["yes", "mean"] - by_smoker.loc["no", "mean"]
pct_mean = diff_mean / by_smoker.loc["no", "mean"] * 100
print(f"Mean difference (yes - no): ${diff_mean:,.2f} ({pct_mean:.2f}%)")
fig, axes = plt.subplots(1, 2, figsize=(11, 5))
by_smoker["mean"].plot(kind="bar", ax=axes[0], color=["#4C78A8", "#E45756"])
axes[0].set_title("Mean Charges Are 279.7% Higher for Smokers")
axes[0].set_xlabel("Smoker Status")
axes[0].set_ylabel("Mean Charges (USD)")
axes[0].set_ylim(0, by_smoker["mean"].max() * 1.15)
axes[0].tick_params(axis="x", rotation=0)

df.boxplot(column="charges", by="smoker", ax=axes[1], grid=False)
axes[1].set_title("Charge Distribution and Spread by Smoker Status")
axes[1].set_xlabel("Smoker Status")
axes[1].set_ylabel("Charges (USD)")
fig.suptitle("")
plt.tight_layout()
plt.savefig(CHARTS_DIR / "q3_smoker_comparison.png", dpi=150)
plt.close()

print("\n=== Q4: AGE VS CHARGES ===")
r_age = df["age"].corr(df["charges"])
print(f"Pearson r (age, charges): {r_age:.4f}")

plt.figure(figsize=(8, 5))
plt.scatter(df["age"], df["charges"], alpha=0.45, color="#4C78A8")
plt.title(f"Charges Increase with Age in Distinct Bands (Pearson r = {r_age:.2f})")
plt.xlabel("Age (years)")
plt.ylabel("Charges (USD)")
plt.tight_layout()
plt.savefig(CHARTS_DIR / "q4_age_vs_charges.png", dpi=150)
plt.close()

print("\n=== Q5: BMI VS CHARGES BY SMOKER ===")
for status, group in df.groupby("smoker"):
    print(f"Smoker={status} | Pearson r(bmi, charges): {group['bmi'].corr(group['charges']):.4f}")

plt.figure(figsize=(8, 5))
colors = {"no": "#4C78A8", "yes": "#E45756"}
for status, group in df.groupby("smoker"):
    plt.scatter(group["bmi"], group["charges"], alpha=0.5, label=status, color=colors[status])
plt.title("Higher BMI Is Strongly Associated with Higher Charges Only Among Smokers")
plt.xlabel("BMI (kg/m²)")
plt.ylabel("Charges (USD)")
plt.legend(title="Smoker")
plt.tight_layout()
plt.savefig(CHARTS_DIR / "q5_bmi_smoker_interaction.png", dpi=150)
plt.close()
print("\n=== Q6: REGION COMPARISON ===")
region_stats = df.groupby("region")["charges"].agg(
    count="count", mean="mean", median="median", std="std", min="min", max="max"
).sort_values("mean", ascending=False)
print(region_stats)

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
region_stats["mean"].plot(kind="bar", ax=axes[0], color="#4C78A8")
axes[0].set_title("Southeast Has the Highest Mean Charges Across Regions")
axes[0].set_xlabel("Region")
axes[0].set_ylabel("Mean Charges (USD)")
axes[0].set_ylim(0, region_stats["mean"].max() * 1.15)
axes[0].tick_params(axis="x", rotation=0)

order = region_stats.index.tolist()
axes[1].boxplot([df.loc[df["region"] == r, "charges"] for r in order], tick_labels=order)
axes[1].set_title("Within-Region Spread Heavily Overlaps Across All Regions")
axes[1].set_xlabel("Region")
axes[1].set_ylabel("Charges (USD)")
plt.tight_layout()
plt.savefig(CHARTS_DIR / "q6_region_comparison.png", dpi=150)
plt.close()

print("\n=== Q7: SMOKER X BMI BAND ===")
bins = [-float("inf"), 18.5, 25, 30, float("inf")]
labels = ["Under 18.5", "18.5–25", "25–30", "30+"]
df["bmi_band"] = pd.cut(df["bmi"], bins=bins, labels=labels, right=False)
q7_summary = df.groupby(["smoker", "bmi_band"], observed=True)["charges"].agg(["count", "mean", "median"])
print(q7_summary)

pivot_mean = q7_summary["mean"].unstack(level=0)
pivot_mean.plot(kind="bar", figsize=(8, 5), color=["#4C78A8", "#E45756"])
plt.title("Smokers with BMI 30+ Have Sharply Higher Mean Charges")
plt.xlabel("BMI Band (kg/m²)")
plt.ylabel("Mean Charges (USD)")
plt.legend(title="Smoker")
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig(CHARTS_DIR / "q7_smoker_bmi_band.png", dpi=150)
plt.close()

print("\n=== Q8: SINGLE MOST INFORMATIVE COLUMN ===")
numeric_corr = df.select_dtypes("number").corr()["charges"].sort_values(ascending=False)
print("Numeric correlations with charges:\n", numeric_corr)
smoker_r = (df["smoker"] == "yes").astype(int).corr(df["charges"])
sex_r = (df["sex"] == "male").astype(int).corr(df["charges"])
print(f"Point-biserial r (smoker, charges): {smoker_r:.4f}")
print(f"Point-biserial r (sex, charges): {sex_r:.4f}")