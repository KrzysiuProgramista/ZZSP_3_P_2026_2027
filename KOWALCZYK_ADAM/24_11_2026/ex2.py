import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).parent
CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "sales.csv"
OUT = HERE / "charts"
OUT.mkdir(exist_ok=True)

df = pd.read_csv(CSV)
df.columns = df.columns.str.strip()
qty = df["Units Sold"].dropna()  # order quantity
mean, median = qty.mean(), qty.median()

# 1 + 2. Histogram with 10 and with 50 bins, plus mean and median lines
for bins in (10, 50):
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(qty, bins=bins, color="#168E98", edgecolor="white")
    ax.axvline(mean, color="red", linestyle="--", label=f"Mean = {mean:,.0f}")
    ax.axvline(median, color="orange", linestyle=":", linewidth=2, label=f"Median = {median:,.0f}")
    ax.set_title(f"Order quantity distribution ({bins} bins)")
    ax.set_xlabel("Order quantity (units)")
    ax.set_ylabel("Number of orders")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / f"ex2_quantity_hist_{bins}_bins.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

# 3. Box plot of the same data
fig, ax = plt.subplots(figsize=(9, 3.5))
ax.boxplot(qty, orientation="horizontal", tick_labels=["All orders"])
ax.set_title("Order quantity: median, quartiles and outliers")
ax.set_xlabel("Order quantity (units)")
fig.tight_layout()
fig.savefig(OUT / "ex2_quantity_boxplot.png", dpi=150, bbox_inches="tight")
plt.close(fig)

q1, q3 = qty.quantile([0.25, 0.75])
print(f"n={len(qty)} mean={mean:,.1f} median={median:,.1f} Q1={q1:,.1f} Q3={q3:,.1f} "
      f"min={qty.min():,} max={qty.max():,}")

# 4. What each plot tells you that the other does not
# Box plot tells you what the histogram does not: exact median, Q1/Q3 and IQR as numbers
#   read straight off the chart, an explicit rule for outliers (points beyond 1.5 x IQR),
#   and it does not change with the bin count. It is also compact, so many groups fit side by side.
# Histogram tells you what the box plot does not: the SHAPE - whether the data is flat,
#   skewed, or has two or more peaks (a box plot of a bimodal variable looks like a unimodal one),
#   where values cluster, and whether there are gaps. The 10-bin vs 50-bin comparison also shows
#   that the histogram's picture depends on the bin choice: 10 bins give a smooth overview,
#   50 bins show more detail but more noise.
# In this data (100 orders, quantities 124-9,925): the histogram is roughly flat with no clear
#   peak, and the 50-bin version is mostly noise (1-5 orders per bin). The box plot only says
#   "median 5,382, middle half 2,836-7,369, no outliers" - it cannot show that the data is flat.
# Mean vs median: if the two lines are close the distribution is roughly symmetric; if the
#   mean is pulled away from the median, the data is skewed.
