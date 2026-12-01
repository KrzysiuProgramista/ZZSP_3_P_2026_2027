"""
Lesson 11 - Pandas Visualisation: Exercises 1 and 2
Run from the folder that contains sales.csv:  python visualise_sales.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                      # draw to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

OUT = Path("charts")
OUT.mkdir(exist_ok=True)

# ----------------------------------------------------------------------
# PREPARE THE DATA
# ----------------------------------------------------------------------
# The lesson uses generic column names (region, product, total, quantity, date).
# This file has different names, so we map them once, here:
#   region   -> Region          product -> Item Type
#   total    -> Total Revenue   quantity -> Units Sold     date -> Order Date
import sys

# Optional argument: path to the CSV (default: sales.csv next to this script's cwd)
df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "sales.csv")
df = df.rename(columns={
    "Region": "region",
    "Item Type": "product",
    "Total Revenue": "total",
    "Units Sold": "quantity",
    "Order Date": "date",
    "Unit Price": "unit_price",
})
# Works with both versions of the file: the original (with Total Revenue)
# and the cleaned one (date, region, product, category, quantity, unit_price).
if "total" not in df.columns:
    df["total"] = df["quantity"] * df["unit_price"]
df["date"] = pd.to_datetime(df["date"], format="mixed")
df = df.sort_values("date")

# The file has NO "category" column (the lesson's Electronics/Furniture idea).
# Assumption: group the 12 product types into 4 broader categories.
CATEGORY = {
    "Baby Food": "Food & Beverage", "Beverages": "Food & Beverage",
    "Cereal": "Food & Beverage", "Fruits": "Food & Beverage",
    "Meat": "Food & Beverage", "Snacks": "Food & Beverage",
    "Vegetables": "Food & Beverage",
    "Cosmetics": "Health & Beauty", "Personal Care": "Health & Beauty",
    "Household": "Home & Office", "Office Supplies": "Home & Office",
    "Clothes": "Clothing",
}
if "category" not in df.columns:
    df["category"] = df["product"].map(CATEGORY)

# The file does not state a currency, so axes say "Revenue" and show millions.
millions = FuncFormatter(lambda v, _: f"{v / 1e6:,.0f}M")
BLUE = "#168E98"


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


# ======================================================================
# EXERCISE 1 - Your first charts
# ======================================================================

# 1. Bar chart: revenue per region (aggregate first, then plot)
rev_region = df.groupby("region")["total"].sum().sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(10, 6))
rev_region.plot(kind="bar", color=BLUE, ax=ax)
ax.set_title(f"{rev_region.index[0]} generates the most revenue "
             f"({rev_region.iloc[0] / rev_region.sum():.0%} of the total)")
ax.set_xlabel("Region")
ax.set_ylabel("Total revenue (millions)")
ax.yaxis.set_major_formatter(millions)
plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
save(fig, "ex1_1_revenue_by_region.png")

# 2. Horizontal bar chart: revenue per product, sorted
#    (ascending sort => the largest bar ends up at the TOP of a barh chart)
rev_product = df.groupby("product")["total"].sum().sort_values()
fig, ax = plt.subplots(figsize=(10, 6))
rev_product.plot(kind="barh", color=BLUE, ax=ax)
ax.set_title(f"{rev_product.index[-1]} is the top product by revenue")
ax.set_xlabel("Total revenue (millions)")
ax.set_ylabel("Product")
ax.xaxis.set_major_formatter(millions)
save(fig, "ex1_2_revenue_by_product.png")

# 3. Line chart: monthly revenue ("ME" = month end)
monthly = df.set_index("date").resample("ME")["total"].sum()
fig, ax = plt.subplots(figsize=(11, 5.5))
monthly.plot(kind="line", marker="o", color=BLUE, ax=ax)
peak = monthly.idxmax()
ax.set_title(f"Monthly revenue is uneven, peaking in {peak:%B %Y}")
ax.set_xlabel("Month")
ax.set_ylabel("Total revenue (millions)")
ax.yaxis.set_major_formatter(millions)
ax.grid(alpha=0.3)
save(fig, "ex1_3_monthly_revenue.png")

# 4. Histogram: order values
fig, ax = plt.subplots(figsize=(10, 6))
df["total"].plot(kind="hist", bins=20, edgecolor="white", color=BLUE, ax=ax)
ax.set_title("Most orders are small; a few very large orders stretch the tail")
ax.set_xlabel("Order value (millions)")
ax.set_ylabel("Number of orders")
ax.xaxis.set_major_formatter(millions)
save(fig, "ex1_4_order_value_histogram.png")

# 5. Box plot: order values per category
fig, ax = plt.subplots(figsize=(10, 6))
df.boxplot(column="total", by="category", ax=ax, grid=False)
fig.suptitle("")                            # remove pandas' automatic super-title
ax.set_title("Order values differ widely between categories")
ax.set_xlabel("Category")
ax.set_ylabel("Order value (millions)")
ax.yaxis.set_major_formatter(millions)
save(fig, "ex1_5_order_value_by_category.png")


# ======================================================================
# EXERCISE 2 - Reading a distribution  (order quantity = "Units Sold")
# ======================================================================
qty = df["quantity"].dropna()
mean, median = qty.mean(), qty.median()


def quantity_histogram(bins, filename):
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(qty, bins=bins, color=BLUE, edgecolor="white")
    ax.axvline(mean, color="red", linestyle="--", label=f"Mean = {mean:,.0f}")
    ax.axvline(median, color="orange", linestyle=":", linewidth=2.5,
               label=f"Median = {median:,.0f}")
    ax.set_title(f"Order quantity with {bins} bins")
    ax.set_xlabel("Order quantity (units)")
    ax.set_ylabel("Number of orders")
    ax.legend()
    save(fig, filename)


# 1 + 2. Histograms with 10 and 50 bins, each with mean and median lines
quantity_histogram(10, "ex2_hist_10_bins.png")
quantity_histogram(50, "ex2_hist_50_bins.png")

# Comparison of 10 vs 50 bins (quantity runs from ~100 to ~10,000 units):
#   10 bins: a broad overview. Each bar holds ~10 orders and the picture is
#            clear: order quantities are spread roughly evenly (flat), with no
#            single typical size.
#   50 bins: with only 100 orders there are ~2 per bin, so bar heights jump
#            between 0, 1, 2, 3, 4 by chance. The gaps and the spike near 2,200
#            are noise, not real patterns. More bins != more insight on small data.
# Mean (5,129) and median (5,382) are close together, so there is almost no
# skew (skewness = -0.1), unlike order VALUE (Exercise 1.4), which is right-skewed.

# 3. Box plot of the same data
fig, ax = plt.subplots(figsize=(7, 6))
ax.boxplot(qty, tick_labels=["All orders"], widths=0.4)
ax.set_title("Order quantity: median and spread")
ax.set_ylabel("Order quantity (units)")
ax.set_xlabel("")
save(fig, "ex2_boxplot.png")

# 4. What each plot shows that the other does not
#
# The BOX PLOT tells you what the histogram does not:
#   - exact summary numbers at a glance: median, Q1, Q3, IQR, whiskers
#   - flags potential outliers explicitly (points beyond 1.5 x IQR)
#   - is stable: it does not change with a bin-width choice
#   - compact enough to put many groups side by side (as in Exercise 1.5)
#
# The HISTOGRAM tells you what the box plot does not:
#   - the SHAPE: flat, one peak, several peaks, gaps
#   - where values cluster. A box plot hides this, so very different
#     distributions can produce the same box
#   - how many orders fall in each range
#   - for THIS data: the box plot shows a median near the middle and a wide
#     IQR (about 2,800 to 7,400), but only the histogram reveals that the
#     values are spread almost evenly across the whole range, rather than
#     clustered around the median
#   - (the downside: the picture depends on the number of bins)
#
# Printed summary used when writing the notes above:
print(qty.describe())
print("skew:", round(qty.skew(), 2))
