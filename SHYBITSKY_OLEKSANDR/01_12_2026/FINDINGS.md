# Medical Insurance Charges — Analysis Findings

All metrics and tables in this report are programmatically generated from `insurance.csv`.

## Q1 — How much data is there, and is it complete?
- **Finding:** The raw dataset contains **1338** rows and **7** columns. After cleaning, **1337** valid unique records remain.
- **Evidence:** Total missing values in raw data: **0**. Exact duplicate rows found: **1** (removed to avoid double-counting identical records without customer IDs). Impossible numeric values found: **0**. Category labels were standardized to lowercase.
- **Qualification:** Without a unique person identifier, exact duplicates are assumed to be ingestion errors rather than two distinct individuals with identical charges to six decimal places.

## Q2 — What does the charges distribution look like?
- **Finding:** Insurance charges are strongly right-skewed (skewness = **1.52**), with a mean of **$13,279.12** exceeding the median of **$9,386.16** by **$3,892.96**.
- **Evidence:** Std dev = **$12,110.36**, 25th percentile = **$4,746.34**, 50th percentile = **$9,386.16**, 75th percentile = **$16,657.72**. See `charts/q2_charges_distribution.png`.
- **Qualification:** A long upper tail of high-cost claims pulls the arithmetic mean well above the typical (median) charge.

## Q3 — Do smokers have higher charges? By how much?
- **Finding:** Yes. Smokers have an average charge of **$32,050.23** compared to **$8,440.66** for non-smokers — an absolute difference of **$23,609.57** (**+279.7%**).
- **Evidence:** Median charges are **$34,456.35** (n=274) vs **$7,345.73** (n=1063). See `charts/q3_charges_by_smoker.png`.
- **Qualification:** This represents a strong observational association in the dataset, not standalone proof that smoking alone caused every dollar of difference.

## Q4 — How are age and charges related?
- **Finding:** Age shows a moderate positive linear correlation with charges (Pearson r = **0.298**, Spearman rho = **0.534**), increasing by roughly **$257.23** per year of age on average.
- **Evidence:** Scatter plot `charts/q4_age_vs_charges.png` reveals three parallel upward-sloping bands rather than a single tight line.
- **Qualification:** A single linear trend line under-explains the variance because individuals split into distinct cost tiers at every age.

## Q5 — Does the BMI relationship differ by smoking status?
- **Finding:** Yes, dramatically. Overall BMI correlation is weak (r = **0.198**), but splitting by smoking status reveals a strong correlation among smokers (r = **0.806**) versus almost no linear relationship among non-smokers (r = **0.084**).
- **Evidence:** In `charts/q5_bmi_charges_by_smoker.png`, smokers with BMI >= 30 show a sharp upward jump in charges, while non-smokers remain relatively flat across BMI values.
- **Qualification:** Interaction effects show that evaluating BMI without conditioning on smoking status hides the primary risk pattern.

## Q6 — Which region has the highest average charges?
- **Finding:** **Southeast** has the highest mean charges (**$14,735.41**), exceeding the lowest region (**Southwest**, **$12,346.94**) by **$2,388.47**.
- **Evidence:** However, median charges across regions are much closer (range: **$8,798.59** to **$10,057.65**), and the average within-region standard deviation (**$11,964.30**) is **5.0x** larger than the gap between highest and lowest regional means. See `charts/q6_charges_by_region.png`.
- **Qualification:** Regional differences are minor compared to individual variation within each region and may reflect differing regional proportions of smokers or BMI levels.

## Q7 — How do charges compare across smoking status and BMI bands?
- **Finding:** Smokers in the **30+** BMI band have a mean charge of **$41,557.99** (n=145), compared to **$19,942.22** (n=50) for smokers in the **18.5–25** band and **$8,855.53** (n=561) for non-smokers in the **30+** band.
- **Evidence:** Grouped aggregation table and `charts/q7_smoker_bmi_band.png` show sample sizes per cell; note that the `Under 18.5` smoker cell has very small sample size (n=5) and is less stable.
- **Qualification:** BMI bands are descriptive statistical groupings in this dataset, not clinical diagnoses.

## Q8 — If you could use only one column, which would you choose?
- **Finding:** **`smoker`** is unambiguously the single most informative column, with a correlation of r = **0.787** (explaining **62.0%** of variance in charges on its own), far ahead of `age` (r = **0.298**, R² = **8.9%**) and `bmi` (r = **0.198**, R² = **3.9%**).
- **Evidence:** Supported by group mean/median separation (Q3), distribution separation (`charts/q3_charges_by_smoker.png`), interaction stratification (`charts/q5_bmi_charges_by_smoker.png`), and variance-explained comparison (`charts/q8_feature_explanatory_power.png`).
- **Qualification:** High predictive/associative power in this sample does not mean `smoker` captures all medical cost drivers or proves direct causality.

## Q9 — What can this dataset NOT tell you?
- **Causation:** Because this is an observational dataset without longitudinal tracking or experimental control, it cannot prove that smoking or high BMI caused specific charges. *Needed:* Longitudinal cohort data tracking health changes and costs over time.
- **Missing Clinical & Policy Variables:** The dataset lacks pre-existing conditions, chronic illnesses, plan deductible/coverage tier, hospital pricing, and smoking intensity (pack-years). *Needed:* Claims diagnoses (ICD codes), policy benefit structures, and detailed lifestyle history.
- **Generalisability & Sampling:** We do not know how or when these records were sampled, what currency/year the charges represent, or whether they reflect a specific insurer or country. *Needed:* Sampling methodology metadata, observation year, and population weighting.
