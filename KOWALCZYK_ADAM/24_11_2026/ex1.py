import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

HERE = Path(__file__).parent
CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "sales.csv"
OUT = HERE / "charts"
OUT.mkdir(exist_ok=True)
CUR = "USD"  # shortcut: Kaggle page names no currency, change if known
MONEY = StrMethodFormatter("{x:,.0f}")

df = pd.read_csv(CSV)
df.columns = df.columns.str.strip()
df["Order Date"] = pd.to_datetime(df["Order Date"])  # month-first, as in the Kaggle file
df = df.sort_values("Order Date")
df["total"] = df["Total Revenue"]  # one order = one row; revenue is the order value


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


# 1. Bar: revenue per region
rev = df.groupby("Region")["total"].sum().sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(9, 5))
rev.plot(kind="bar", ax=ax, color="#168E98")
ax.set_title(f"{rev.index[0]} generates the most revenue ({rev.iloc[0] / rev.sum():.0%} of total)")
ax.set_xlabel("Region")
ax.set_ylabel(f"Revenue ({CUR})")
ax.yaxis.set_major_formatter(MONEY)
ax.tick_params(axis="x", rotation=30)
save(fig, "1_revenue_by_region.png")

# 2. Horizontal bar: revenue per product, sorted (ascending -> largest on top)
prod = df.groupby("Item Type")["total"].sum().sort_values()
fig, ax = plt.subplots(figsize=(9, 6))
prod.plot(kind="barh", ax=ax, color="#168E98")
ax.set_title(f"{prod.index[-1]} is the top product by revenue")
ax.set_xlabel(f"Revenue ({CUR})")
ax.set_ylabel("Product (item type)")
ax.xaxis.set_major_formatter(MONEY)
save(fig, "2_revenue_by_product.png")

# 3. Line: monthly revenue
monthly = df.set_index("Order Date")["total"].resample("ME").sum()
fig, ax = plt.subplots(figsize=(10, 5))
monthly.plot(ax=ax, marker="o", color="#168E98")
ax.set_title(f"Monthly revenue peaked in {monthly.idxmax():%B %Y}")
ax.set_xlabel("Month")
ax.set_ylabel(f"Revenue ({CUR})")
ax.yaxis.set_major_formatter(MONEY)
save(fig, "3_monthly_revenue.png")

# 4. Histogram: order values
fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(df["total"], bins=20, color="#168E98", edgecolor="white")
ax.set_title(f"Typical order is worth about {df['total'].median():,.0f} {CUR} (median)")
ax.set_xlabel(f"Order value ({CUR})")
ax.set_ylabel("Number of orders")
ax.xaxis.set_major_formatter(MONEY)
save(fig, "4_order_value_histogram.png")

# 5. Box plot: order values per category (Item Type is the only product category in this file)
fig, ax = plt.subplots(figsize=(10, 6))
order = df.groupby("Item Type")["total"].median().sort_values().index
ax.boxplot([df.loc[df["Item Type"] == c, "total"] for c in order], tick_labels=order)
ax.set_title(f"{order[-1]} has the highest median order value")
ax.set_xlabel("Category (item type)")
ax.set_ylabel(f"Order value ({CUR})")
ax.yaxis.set_major_formatter(MONEY)
ax.tick_params(axis="x", rotation=45)
save(fig, "5_order_value_boxplot.png")

print(f"Saved 5 charts to {OUT}")
