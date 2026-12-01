# Findings — medical insurance charges (Q1–Q9)

> Generated automatically by `analysis.py` from `insurance.csv` (pandas 3.1.1).
> Do not edit by hand: change the code and re-run `python analysis.py` instead.
> Charges are assumed to be US dollars per year.

**Summary:** 1,337 records after cleaning. Charges are right-skewed
(median $9,386, mean $13,279). Smoking is by far the strongest
single signal (smokers' mean charges are 3.8x non-smokers'), especially combined with a
BMI of 30+. Age adds a steady rise (moderate positive, r = 0.30).
`region`, `children`, `sex` each explain under 2% of the variation.
Every result describes associations, not causes.


## Q1 — How much data is there, and is it complete?

**Finding:** The raw file has **1,338 rows and 7 columns**
(age, sex, bmi, children, smoker, region, charges).
It has 0 missing values, 1 full-row duplicate(s),
0 invalid category values and
0 impossible numeric values. After cleaning,
**1,337 rows** remain (1 removed).

**Evidence:** audit output printed by `analysis.py`, summarised below.

| Issue | Found | Decision |
|---|---|---|
| Missing values | age: 0, sex: 0, bmi: 0, children: 0, smoker: 0, region: 0, charges: 0 | None missing, so nothing to fill or drop. |
| Full-row duplicates | 1 | Drop the repeat, keep the first. There is no ID column, but identical values in all 7 columns (charges to 4 decimals) are very unlikely to be two different people, so the repeat is treated as a data-entry duplicate. |
| Numbers stored as text | age: 0, bmi: 0, children: 0, charges: 0 | All numeric columns parse as numbers; no conversion needed. |
| Inconsistent category spelling (case / spaces) | sex: 0, smoker: 0, region: 0 | Already consistent; strip + lower-case applied anyway as a safeguard. |
| Invalid categories | sex: 0, smoker: 0, region: 0 | Every value is in the expected set; keep all. |
| Impossible numeric values | age: 0, children: 0, bmi: 0, charges: 0 | None (rules: age 0-120 whole number, children 0-20 whole number, BMI 10-100, charges > 0); keep all. Extreme but possible charges are kept, because high-cost patients are real and are the point of the analysis. |

Ranges after cleaning:

| column | min | max | unique values |
|---|---|---|---|
| age | 18 | 64 | 47 |
| bmi | 15.96 | 53.13 | 548 |
| children | 0 | 5 | 6 |
| charges | 1,121.87 | 63,770.43 | 1337 |

Category counts after cleaning:

| column | counts |
|---|---|
| sex | male: 675, female: 662 |
| smoker | no: 1063, yes: 274 |
| region | southeast: 364, southwest: 325, northwest: 324, northeast: 324 |

Duplicated record(s) (all copies shown):

| index | age | sex | bmi | children | smoker | region | charges |
|---|---|---|---|---|---|---|---|
| 195 | 19 | male | 30.59 | 0 | no | northwest | 1,639.56 |
| 581 | 19 | male | 30.59 | 0 | no | northwest | 1,639.56 |

**Qualification:** Removing 1 row(s) moves mean charges from
$13,270 to $13,279
(0.07%),
so the cleaning decision does not change any conclusion.
The raw data stays untouched in `raw`;
all analysis uses the cleaned copy `clean`.

## Q2 — What does the charges distribution look like?

**Finding:** Charges are **right-skewed: most people have modest charges and a long tail of very high charges** (skewness 1.52). The middle half of
people pay between $4,746 and $16,658, but charges reach
$63,770. The mean ($13,279) is $3,893
above the median ($9,386) because the long high-charge tail pulls it up,
so the median is the better "typical" value. The standard deviation ($12,110)
is 91% of the mean, which shows how widely charges vary between people.

**Evidence:** summary table below and `charts/q2_charges_distribution.png`.

| statistic | value |
|---|---|
| mean | $13,279 |
| median | $9,386 |
| standard deviation | $12,110 |
| 25th percentile | $4,746 |
| 50th percentile | $9,386 |
| 75th percentile | $16,658 |
| minimum | $1,122 |
| maximum | $63,770 |

![Histogram of charges](charts/q2_charges_distribution.png)

**Qualification:** 139 people (10.4%)
are above the box-plot outlier fence of $34,525. They are real, plausible
charges, so they stay in the data. Removing them would cut the mean to
$9,935 while the median only moves to
$8,412, which shows that the mean depends on the tail and the median hardly does.
It would also bias the analysis: 98% of these high-charge records are
smokers, so dropping them would hide much of the smoker effect found in Q3.

## Q3 — Do smokers have higher charges? By how much?

**Finding:** Yes. The mean charge for smokers is **$32,050** against
**$8,441** for non-smokers: **$23,610 higher (280%
more, 3.8x)**. The medians tell the same story ($27,111 apart).
The distributions barely overlap: every smoker pays more than three quarters of non-smokers
(non-smoker 75th percentile = $11,363).

**Evidence:** group summary below and `charts/q3_smokers_vs_non_smokers.png` (bar chart of means plus box plots of spread).

| smoker | count | mean | median | std |
|---|---|---|---|---|
| Non-smoker | 1063 | $8,441 | $7,346 | $5,993 |
| Smoker | 274 | $32,050 | $34,456 | $11,542 |

![Smokers vs non-smokers](charts/q3_smokers_vs_non_smokers.png)

**Qualification:** This is an association in the observed data, not proof that smoking
alone causes the difference. Smokers are only 20% of the sample
(274 people). Average age is
38.5 for smokers vs 39.4 for non-smokers and
average BMI 30.7 vs 30.7,
so age and BMI differences do not explain the gap,
but unmeasured factors (health history, coverage) could.

## Q4 — How are age and charges related?

**Finding:** There is a **moderate positive** relationship: Pearson r = **0.30**
(Spearman rank correlation = 0.53).
The rank correlation is clearly higher than Pearson's r, so charges go up fairly consistently with age, but a straight line fits poorly because of the large jumps between the bands described below. On a straight-line summary, charges rise by
about $257 per extra year of age. Mean charges
rise in every age band,
from $9,201 at 18-29 to
$17,903 at 50-64.

The scatter plot shows that a single straight line is not the whole story: the points
form **three roughly parallel bands**. Each band rises with age, but the gap between bands
is far larger than the effect of age. The lowest band holds most people (the median line
follows it). The bands line up with smoking status (see Q3 and Q5): within non-smokers
alone, r = 0.63; within smokers, r = 0.37.

**Evidence:** `charts/q4_age_vs_charges.png` and the age-band table.

| age band | count | mean | median |
|---|---|---|---|
| 18-29 | 416 | $9,201 | $3,220 |
| 30-39 | 257 | $11,739 | $6,082 |
| 40-49 | 279 | $14,399 | $8,606 |
| 50-64 | 385 | $17,903 | $12,630 |

![Age vs charges](charts/q4_age_vs_charges.png)

**Qualification:** Correlation measures only linear association and does not show that
ageing causes higher charges. The sample covers ages 18-64
only, so nothing can be said about children or people over 64.

## Q5 — Does the BMI relationship differ by smoking status?

**Finding:** Yes, strongly. Across everyone, the BMI–charges association is only
weak (r = 0.20). Split by smoking status, the picture changes:

- **Smokers:** r = 0.81; charges rise by about
  **$1,473 per BMI point**. Smokers with BMI 30+ pay on average
  **$20,195 more** than smokers under 30.
- **Non-smokers:** r = 0.08; only about
  **$83 per BMI point**, and BMI 30+ adds just
  $879 on average.

So BMI on its own says little, but **high BMI combined with smoking** goes with the
highest charges in the data. This interaction is hidden when everyone is plotted together.

**Evidence:** `charts/q5_bmi_vs_charges_by_smoker.png` (one set of axes, colour = smoker status) and the table below.
Q7 breaks BMI into four bands.

| group | BMI band | count | mean | median |
|---|---|---|---|---|
| Non-smoker | BMI under 30 | 502 | $7,977 | $6,762 |
| Non-smoker | BMI 30+ | 561 | $8,856 | $8,084 |
| Smoker | BMI under 30 | 129 | $21,363 | $20,167 |
| Smoker | BMI 30+ | 145 | $41,558 | $40,904 |

![BMI vs charges by smoker status](charts/q5_bmi_vs_charges_by_smoker.png)

**Qualification:** The straight-line slopes are descriptive summaries, not causal effects.
The smoker group is small (274 people), so its slope is less
certain than the non-smoker one.

## Q6 — Which region has the highest average charges?

**Finding:** The **southeast** has the highest mean charge
(**$14,735**) and the southwest the lowest
($12,347): a gap of $2,388.
That difference matters little in practice. It is about
0.20 of a typical within-region standard deviation
($11,964), the box plots overlap almost completely, and region
explains only 0.7% of the variation in charges. The medians do not even follow the same order: the highest median is in the northeast.

**Evidence:** sorted bar chart and box plots in `charts/q6_charges_by_region.png`; table below.

| region | count | mean | median | std | min | max | smoker share |
|---|---|---|---|---|---|---|---|
| southeast | 364 | $14,735 | $9,294 | $13,971 | $1,122 | $63,770 | 25.0% |
| northeast | 324 | $13,406 | $10,058 | $11,256 | $1,695 | $58,571 | 20.7% |
| northwest | 324 | $12,451 | $8,977 | $11,073 | $1,621 | $60,021 | 17.9% |
| southwest | 325 | $12,347 | $8,799 | $11,557 | $1,242 | $52,591 | 17.8% |

![Charges by region](charts/q6_charges_by_region.png)

**Qualification:** The southeast also has the highest
share of smokers (25%), so part of its
higher mean may come from who lives there rather than the region itself. Among
non-smokers only, regional means range from $8,019 to
$9,166. Four broad regions also hide local price differences.

## Q7 — Charges by smoker status and BMI band

**Finding:** Within non-smokers, mean charges range only from
$5,533 to $8,856 across the
four BMI bands. Within smokers, the **30+ band stands apart at $41,558**, about
$19,062 more than smokers in the 25–30 band and
4.7x non-smokers in the same 30+ band.
The combination "smoker + BMI 30+" is the highest-charge group in the dataset.

**Evidence:** table below (every cell reports its count) and `charts/q7_charges_by_smoker_and_bmi_band.png`.

| smoker | bmi_band | count | mean | median |
|---|---|---|---|---|
| Non-smoker | Under 18.5 | 15 | $5,533 | $3,733 |
| Non-smoker | 18.5–25 | 175 | $7,686 | $6,594 |
| Non-smoker | 25–30 | 312 | $8,258 | $7,064 |
| Non-smoker | 30+ | 561 | $8,856 | $8,084 |
| Smoker | Under 18.5 | 5 | $18,810 | $15,007 |
| Smoker | 18.5–25 | 50 | $19,942 | $19,480 |
| Smoker | 25–30 | 74 | $22,496 | $21,215 |
| Smoker | 30+ | 145 | $41,558 | $40,904 |

![Charges by smoker status and BMI band](charts/q7_charges_by_smoker_and_bmi_band.png)

**Qualification:** Cells with fewer than 30 people are unstable: Non-smoker / Under 18.5 (n=15), Smoker / Under 18.5 (n=5). Their means should not be over-interpreted. BMI bands are used here only to group the records;
they are not medical diagnoses.

## Q8 — If you could use only one column, which would you choose?

**Finding:** **`smoker`.** On its own it accounts for about
**62%** of the variation in charges, about
7.0x as much as the
next best column (`age`, 9%).

**How it was judged:** To compare numeric and categorical columns on one scale, both
are expressed as the *share of variation in charges explained*:

- numeric columns: r² (square of the Pearson correlation, i.e. a straight-line fit);
- categorical columns: η² (eta squared), the share of total variation that lies
  between the group means.

**Consistency:** the smoker signal is visible in every summary used: means
(3.8x), medians ($27,111 apart), box plots that barely overlap
(`charts/q3_smokers_vs_non_smokers.png`), and the bands in the age and BMI scatter plots (`charts/q4_age_vs_charges.png`, `charts/q5_bmi_vs_charges_by_smoker.png`).

**Evidence:** table below and `charts/q8_one_column_choice.png`.

| column | type | measure | variance explained |
|---|---|---|---|
| smoker | categorical | group means $8,441–$32,050 | 62.0% |
| age | numeric | Pearson r = 0.30 | 8.9% |
| bmi | numeric | Pearson r = 0.20 | 3.9% |
| region | categorical | group means $12,347–$14,735 | 0.7% |
| children | numeric | Pearson r = 0.07 | 0.5% |
| sex | categorical | group means $12,570–$13,975 | 0.3% |

![One-column comparison](charts/q8_one_column_choice.png)

**Qualification:** This is not a predictive model. r² only captures straight-line
association (age's banded pattern from Q4 is partly missed), and a strong association
is not a causal explanation. Smoking also interacts with BMI (Q5), so the best single
column still leaves much of the story out.

## Q9 — What can this dataset NOT tell you?

| Limitation | Why, in this dataset | What would be needed |
|---|---|---|
| **Causation** | The records are observational: people were not assigned to smoke or to a BMI. Every difference in Q3–Q8 is an association. | A randomised or longitudinal study following the same people over time, or at least a model that controls for confounders measured in richer data. |
| **Missing variables** | Only 6 explanatory columns exist. There is no medical history, diagnoses, prescriptions, insurance plan or coverage level, deductible, income, occupation or exercise. | Linked claims and medical records plus plan details for the same people. |
| **What "charges" means** | No column says whether charges are premiums, billed costs or insurer payouts, what year they cover, or the currency (assumed USD). | A data dictionary from the source, with the time period and definition. |
| **Smoking measured crudely** | `smoker` is just yes/no, with no information on how much, for how long, or when someone quit. | Pack-years, duration and quit date; ideally verified, not self-reported. |
| **Generalisation** | Ages run only 18–64, there are 4 broad US regions, and the sampling method is unknown. The widely shared version of this file is reported to be partly simulated from census figures, so it may not reflect any real insurer. | Documentation of how the sample was drawn; a representative sample covering children, over-64s and other countries. |
| **Geography too coarse** | 4 regions hide state- and city-level prices and provider differences (Q6). | State or postcode, plus local price data. |
| **No identity or time** | No person ID or date, so repeated records cannot be confirmed (the Q1 duplicate) and changes over time cannot be studied. | A stable anonymous ID and a date for each record. |
| **Small subgroups** | Some smoker × BMI cells are small (Q7), so their means are unstable. | A larger sample, or confidence intervals reported with each mean. |
