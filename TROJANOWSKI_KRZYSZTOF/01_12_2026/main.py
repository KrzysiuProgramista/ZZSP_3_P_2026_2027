import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

os.makedirs("charts", exist_ok=True)
plt.style.use("seaborn-v0_8-whitegrid")

# Step 1: Audit & Cleaning (Q1)
df_raw = pd.read_csv("insurance.csv")
print("Shape:", df_raw.shape)
print("Missing values:\n", df_raw.isna().sum())
print("Exact duplicates:", df_raw.duplicated().sum())

df = df_raw.drop_duplicates().copy()

# Step 2: Distribution of charges (Q2)
charges = df["charges"]
print("\nQ2 Charges summary:\n", charges.describe())
print("Skewness:", charges.skew())

fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(charges, bins=30, color="#4C72B0", edgecolor="white", alpha=0.85)
ax.axvline(charges.mean(), color="#C44E52", linestyle="--", linewidth=2, label=f"Mean (${charges.mean():,.2f})")
ax.axvline(charges.median(), color="#2A9D8F", linestyle="-", linewidth=2, label=f"Median (${charges.median():,.2f})")
ax.set_title("Insurance Charges Are Strongly Right-Skewed, Pulling the Mean Above the Median", fontsize=12, fontweight="bold")
ax.set_xlabel("Annual Medical Insurance Charges (USD)")
ax.set_ylabel("Number of Insured Individuals")
ax.legend()
plt.tight_layout()
plt.savefig("charts/q2_charges_distribution.png", dpi=150)
plt.close()

# Step 3: Smoker comparison (Q3)
by_smoker = df.groupby("smoker")["charges"].agg(count="count", mean="mean", median="median", std="std")
diff_smoker = by_smoker.loc["yes", "mean"] - by_smoker.loc["no", "mean"]
pct_smoker = diff_smoker / by_smoker.loc["no", "mean"] * 100
print("\nQ3 By smoker:\n", by_smoker)
print(f"Smoker mean diff: ${diff_smoker:,.2f} ({pct_smoker:.2f}%)")

fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
order_smoker = ["no", "yes"]
labels_smoker = ["Non-Smoker (no)", "Smoker (yes)"]
means_smoker = [by_smoker.loc[k, "mean"] for k in order_smoker]
axes[0].bar(labels_smoker, means_smoker, color=["#55A868", "#C44E52"], width=0.55)
axes[0].set_ylim(0, max(means_smoker) * 1.18)
for i, v in enumerate(means_smoker):
    axes[0].text(i, v + 700, f"${v:,.0f}", ha="center", fontweight="bold")
axes[0].set_title("Smokers Have Over Triple the Mean Charges", fontsize=11, fontweight="bold")
axes[0].set_xlabel("Smoking Status")
axes[0].set_ylabel("Mean Charges (USD)")

sns.boxplot(data=df, x="smoker", y="charges", order=order_smoker, palette={"no": "#55A868", "yes": "#C44E52"}, ax=axes[1])
axes[1].set_xticks([0, 1])
axes[1].set_xticklabels(labels_smoker)
axes[1].set_title("Charge Spread and High Outliers by Smoking Status", fontsize=11, fontweight="bold")
axes[1].set_xlabel("Smoking Status")
axes[1].set_ylabel("Charges (USD)")
plt.tight_layout()
plt.savefig("charts/q3_charges_by_smoker.png", dpi=150)
plt.close()

# Step 4: Age & charges (Q4)
r_age = df["age"].corr(df["charges"])
print(f"\nQ4 Pearson correlation (age vs charges): {r_age:.4f}")

fig, ax = plt.subplots(figsize=(9, 5))
ax.scatter(df["age"], df["charges"], alpha=0.5, color="#4C72B0", edgecolors="none")
m_age, b_age = np.polyfit(df["age"], df["charges"], 1)
x_vals = np.linspace(df["age"].min(), df["age"].max(), 100)
ax.plot(x_vals, m_age * x_vals + b_age, color="#C44E52", linewidth=2, label=f"Linear fit (r = {r_age:.2f})")
ax.set_title("Charges Tend to Rise With Age, Forming Distinct Vertical Bands", fontsize=12, fontweight="bold")
ax.set_xlabel("Age (Years)")
ax.set_ylabel("Charges (USD)")
ax.legend()
plt.tight_layout()
plt.savefig("charts/q4_age_vs_charges.png", dpi=150)
plt.close()

# Step 5 & 7: BMI, smoker interaction & BMI bands (Q5, Q7)
bins = [-float("inf"), 18.5, 25, 30, float("inf")]
labels = ["Under 18.5", "18.5–25", "25–30", "30+"]
df["bmi_band"] = pd.cut(df["bmi"], bins=bins, labels=labels, right=False)

fig, ax = plt.subplots(figsize=(9, 5.2))
palette_smoker = {"no": "#55A868", "yes": "#C44E52"}
for status, group in df.groupby("smoker"):
    ax.scatter(group["bmi"], group["charges"], alpha=0.55, label=f"Smoker: {status}", color=palette_smoker[status], edgecolors="none")
ax.axvline(30, color="#555555", linestyle=":", linewidth=1.5, label="BMI = 30 Threshold")
ax.set_title("Higher BMI Strongly Coincides With Higher Charges Among Smokers", fontsize=12, fontweight="bold")
ax.set_xlabel("Body Mass Index (BMI, kg/m²)")
ax.set_ylabel("Charges (USD)")
ax.legend(title="Group / Threshold")
plt.tight_layout()
plt.savefig("charts/q5_bmi_by_smoker.png", dpi=150)
plt.close()

q7_summary = df.groupby(["smoker", "bmi_band"], observed=True)["charges"].agg(count="count", mean="mean", median="median", std="std")
print("\nQ7 Smoker x BMI band:\n", q7_summary)

pivot_mean = df.pivot_table(index="bmi_band", columns="smoker", values="charges", aggfunc="mean", observed=False)
pivot_count = df.pivot_table(index="bmi_band", columns="smoker", values="charges", aggfunc="count", observed=False)
fig, ax = plt.subplots(figsize=(9, 5))
x = np.arange(len(labels))
width = 0.36
ax.bar(x - width/2, pivot_mean["no"], width, label="Non-Smoker (no)", color="#55A868")
ax.bar(x + width/2, pivot_mean["yes"], width, label="Smoker (yes)", color="#C44E52")
ax.set_xticks(x)
ax.set_xticklabels([f"{lbl}\n(n={int(pivot_count.loc[lbl, 'no'])} no / {int(pivot_count.loc[lbl, 'yes'])} yes)" for lbl in labels])
ax.set_title("Smoker Charge Gap Widens Markedly at BMI 30 and Above", fontsize=12, fontweight="bold")
ax.set_xlabel("BMI Band (kg/m²)")
ax.set_ylabel("Mean Charges (USD)")
ax.legend(title="Smoker Status")
plt.tight_layout()
plt.savefig("charts/q7_smoker_bmi_band.png", dpi=150)
plt.close()

# Step 6: Region comparison (Q6)
region_stats = df.groupby("region")["charges"].agg(
    count="count", mean="mean", median="median", std="std", min="min", max="max"
).sort_values("mean", ascending=False)
print("\nQ6 By region:\n", region_stats)

fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
r_order = region_stats.index.tolist()
r_means = region_stats["mean"].tolist()
axes[0].bar(r_order, r_means, color="#4C72B0", width=0.55)
axes[0].set_ylim(0, max(r_means) * 1.18)
for i, v in enumerate(r_means):
    axes[0].text(i, v + 300, f"${v:,.0f}", ha="center", fontweight="bold", fontsize=9)
axes[0].set_title("Southeast Has Highest Mean Charges, With Small Gaps", fontsize=11, fontweight="bold")
axes[0].set_xlabel("Region")
axes[0].set_ylabel("Mean Charges (USD)")

sns.boxplot(data=df, x="region", y="charges", order=r_order, palette="Blues_d", ax=axes[1])
axes[1].set_title("Wide Within-Region Spread Overlaps Across All Regions", fontsize=11, fontweight="bold")
axes[1].set_xlabel("Region")
axes[1].set_ylabel("Charges (USD)")
plt.tight_layout()
plt.savefig("charts/q6_charges_by_region.png", dpi=150)
plt.close()

# Step 8: Single-column evidence (Q8)
numeric_corrs = df.select_dtypes("number").corr()["charges"].sort_values(ascending=False)
smoker_corr = (df["smoker"] == "yes").astype(int).corr(df["charges"])
print("\nQ8 Numeric correlations:\n", numeric_corrs)
print(f"Smoker binary correlation with charges: {smoker_corr:.4f}")

