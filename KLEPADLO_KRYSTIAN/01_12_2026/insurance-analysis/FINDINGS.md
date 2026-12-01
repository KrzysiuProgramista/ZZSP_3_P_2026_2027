# Medical Insurance Charges — Analysis Findings

## Q1 — Data Audit & Cleaning Decisions
**Finding:** The raw `insurance.csv` dataset contains **1,338 rows and 7 columns**. After removing **1 exact duplicate row**, the cleaned dataset used for all analyses contains **1,337 rows and 7 columns**.
**Evidence:** Computed in `analysis.py` (Q1 output).
- **Missing values:** 0 across all 7 columns. Action: none needed.
- **Duplicates:** 1 exact full-row duplicate (rows 195 and 581: age 19, male, BMI 30.59, 0 children, non-smoker, northwest, charges `$1,639.5631`). Action: **dropped** 1 copy because matching charges to 4 decimal places alongside identical demographics indicates a duplicate entry rather than two distinct individuals.
- **Impossible values:** None. Age ranges from 18 to 64, BMI from 15.96 to 53.13, children from 0 to 5, and charges from `$1,121.87` to `$63,770.43`. Action: kept all remaining records.
- **Data types & categories:** All numeric columns are `int64`/`float64`; categorical columns (`sex`, `smoker`, `region`) contain clean, consistent labels. Action: no standardization required.
## Q2 — Charges Distribution
**Finding:** Insurance charges are strongly right-skewed (skewness = **1.52**). The mean (`$13,279.12`) is substantially higher than the median (`$9,386.16`) because a long upper tail of high-cost records (up to `$63,770.43`) pulls the average upward.
**Evidence:**
- Mean: `$13,279.12` | Std: `$12,110.36`
- 25th percentile: `$4,746.34` | 50th percentile (median): `$9,386.16` | 75th percentile: `$16,657.72`
- Chart: `charts/q2_charges_distribution.png`
**Qualification:** Because of the strong right skew, the median and interquartile range represent a typical individual better than the mean alone.

## Q3 — Do Smokers Have Higher Charges?
**Finding:** Yes. Mean charges for smokers (`$32,050.23`, n = 274) are **`$23,609.57` (279.71%) higher** than for non-smokers (`$8,440.66`, n = 1,063). Median charges show an even larger relative gap (`$34,456.35` vs. `$7,345.73`).
**Evidence:** Group summary in `analysis.py` (Q3 output) and `charts/q3_smoker_comparison.png`.
**Qualification:** This is an observed association in this dataset, not proof that smoking alone caused the exact charge difference; other unmeasured factors (e.g., plan tier, pre-existing conditions) may also contribute.
## Q4 — How Are Age and Charges Related?
**Finding:** Age and charges have a weak-to-moderate positive linear correlation (**Pearson r = 0.30**). The scatter plot reveals three distinct upward-sloping bands rather than a single linear cloud, meaning charges rise with age within each band while another variable shifts individuals between bands.
**Evidence:** `analysis.py` (Q4 output) and `charts/q4_age_vs_charges.png`.
**Qualification:** A single straight-line correlation understates the structured pattern in the data and does not prove causation.

## Q5 — Does the BMI Relationship Differ by Smoking Status?
**Finding:** Yes, sharply. Among non-smokers, BMI has almost no linear relationship with charges (**r = 0.08**). Among smokers, BMI is strongly positively associated with charges (**r = 0.81**), with a steep jump above BMI 30.
**Evidence:** `analysis.py` (Q5 output), `charts/q5_bmi_smoker_interaction.png`, and the Q7 group table.
**Qualification:** This interaction is an empirical pattern in the dataset; BMI is not a medical diagnosis and does not prove a direct causal mechanism by itself.

## Q6 — Which Region Has the Highest Average Charges?
**Finding:** **Southeast** has the highest mean charges (`$14,735.41`), followed by Northeast (`$13,406.38`), Northwest (`$12,450.84`), and Southwest (`$12,346.94`). However, the gap between the highest and lowest regional means (`$2,388.47`) is small compared to within-region standard deviations (`$11,073`–`$13,971`), and the box plots overlap heavily.
**Evidence:** `analysis.py` (Q6 output) and `charts/q6_region_comparison.png`.
**Qualification:** Regional differences in mean charges are minor relative to individual-level variation and may reflect differences in smoker/BMI composition across regions rather than geography itself.
## Q7 — Charges by Smoker Status and BMI Band
**Finding:** Across every BMI band, smokers have much higher mean and median charges than non-smokers. Within non-smokers, charges rise gradually across BMI bands (`$5,532.99` to `$8,855.53`). Within smokers, mean charges jump sharply at **BMI 30+** (`$41,557.99`, n = 145) compared to BMI 25–30 (`$22,495.87`, n = 74).

| Smoker | BMI Band | Count | Mean (USD) | Median (USD) |
| :--- | :--- | ---: | ---: | ---: |
| no | Under 18.5 | 15 | 5,532.99 | 3,732.63 |
| no | 18.5–25 | 175 | 7,685.66 | 6,593.51 |
| no | 25–30 | 312 | 8,257.96 | 7,063.92 |
| no | 30+ | 561 | 8,855.53 | 8,083.92 |
| yes | Under 18.5 | 5 | 18,809.82 | 15,006.58 |
| yes | 18.5–25 | 50 | 19,942.22 | 19,479.90 |
| yes | 25–30 | 74 | 22,495.87 | 21,215.43 |
| yes | 30+ | 145 | 41,557.99 | 40,904.20 |

**Evidence:** `analysis.py` (Q7 output) and `charts/q7_smoker_bmi_band.png`.
**Qualification:** Sample sizes for `Under 18.5` are very small (n = 15 for non-smokers, n = 5 for smokers), making those group means unstable. BMI bands are statistical groupings, not clinical diagnoses.
## Q8 — Single Most Informative Column
**Finding:** **`smoker`** is the strongest single column for explaining variation in charges.
**Evidence:**
- `smoker` has a point-biserial correlation of **r = 0.79** with charges and separates the dataset into two groups with a `$23,609.57` (279.71%) mean difference and minimal distribution overlap.
- All other variables show much weaker linear associations: `age` (**r = 0.30**), `bmi` (**r = 0.20**), `children` (**r = 0.07**), `sex` (**r = 0.06**), and `region` (heavily overlapping distributions).
**Qualification:** Selecting `smoker` reflects the strongest observed association in this dataset, not a complete predictive model or a causal claim.

## Q9 — Limitations: What This Dataset Cannot Tell You
1. **Causation:** Observational cross-sectional data cannot prove that smoking, age, or BMI directly caused specific charges. *Needed:* Longitudinal cohort data or causal inference designs controlling for confounders.
2. **Missing variables:** The dataset omits medical history, chronic conditions, policy type/deductibles, hospital pricing, alcohol/exercise habits, and smoking intensity/duration. *Needed:* Linked clinical records and insurance plan metadata.
3. **Generalization:** The sampling method, time period, and insurer population are unknown, so results cannot be generalized to all US residents or other countries. *Needed:* Sampling documentation, year of collection, and nationally representative survey data.