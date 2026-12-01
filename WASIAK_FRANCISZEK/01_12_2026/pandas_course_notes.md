# Pandas Complete Course Notes

Merged from: Complete Course Review, Selecting & Filtering, Transformations & Cleaning, GroupBy & Aggregation, Merge/Join/Concat & Time Series, Visualisation, and the PandasGuide PDF (2017/2020, old API).

---

## Table of Contents
1. [Workflow](#1-workflow)
2. [DataFrame basics and inspection](#2-dataframe-basics-and-inspection)
3. [Selecting data](#3-selecting-data)
4. [Filtering rows](#4-filtering-rows)
5. [Modifying data safely](#5-modifying-data-safely)
6. [Creating and transforming columns](#6-creating-and-transforming-columns)
7. [Cleaning and validation](#7-cleaning-and-validation)
8. [GroupBy and aggregation](#8-groupby-and-aggregation)
9. [Combining tables](#9-combining-tables)
10. [Time series](#10-time-series)
11. [Visualisation](#11-visualisation)
12. [Reusable functions and testing](#12-reusable-functions-and-testing)
13. [End-to-end analysis example](#13-end-to-end-analysis-example)
14. [Extras from the PandasGuide PDF](#14-extras-from-the-pandasguide-pdf)
15. [Common mistakes cheat sheet](#15-common-mistakes-cheat-sheet)
16. [Exit-ticket questions](#16-exit-ticket-questions)

---

## 1. Workflow

```
QUESTION -> INSPECT -> CLEAN -> PREPARE -> ANALYSE -> VISUALISE -> EXPLAIN
```

| Stage | Question to ask |
|---|---|
| Question | What decision am I supporting? |
| Inspect | What are the rows, columns, types? |
| Clean | Missing, invalid, duplicate data? |
| Prepare | New columns needed? Tables to combine? |
| Analyse | Filter, group, compare, rank |
| Visualise | Show the pattern honestly |
| Explain | State the finding AND its limitation |

A result is trustworthy only when the whole path can be reproduced. Code produces the numbers; never type calculated values by hand.

---

## 2. DataFrame basics and inspection

A DataFrame is a labelled table: rows = observations, columns = variables, index = row labels. Pandas aligns by label, not just position.

```python
price_series = df["unit_price"]     # Series (1D)
price_frame  = df[["unit_price"]]   # DataFrame (2D)
```

### First inspection checklist
```python
import pandas as pd
df = pd.read_csv("sales.csv")

df.head()        # first rows
df.sample(5)     # random rows
df.shape         # (rows, cols)
df.info()        # dtypes + non-null counts
df.describe()    # numeric summary
df.nunique()     # distinct values
df.columns       # names
df.dtypes
```

A successful `read_csv()` does not mean the data is ready. Look for spaces, odd spellings, symbols, impossible values, and numbers stored as text.

---

## 3. Selecting data

| Goal | Syntax | Returns |
|---|---|---|
| One column | `df["product"]` | Series |
| Several columns | `df[["product","quantity"]]` | DataFrame |
| By label | `df.loc[rows, cols]` | DataFrame/Series |
| By position | `df.iloc[rows, cols]` | DataFrame/Series |
| By condition | `df[mask]` | filtered DataFrame |

```python
df.drop(columns=["region"])               # returns a NEW frame
df.select_dtypes(include="number")        # numeric columns only
```

### loc vs iloc
- `loc` = labels, slice **includes** the stop label.
- `iloc` = 0-based positions, slice **excludes** the stop (like Python).

```python
df.iloc[2:6]   # positions 2,3,4,5 -> 4 rows
df.iloc[2:5]   # positions 2,3,4   -> 3 rows
df.loc[2:5]    # labels 2,3,4,5    -> 4 rows
```

### Rows and columns together
```python
df.loc[0:4, ["product", "quantity"]]   # safer: uses names
df.iloc[0:5, [0, 3]]                   # breaks if column order changes
```

### Column as index
```python
by_product = df.set_index("product")
by_product.loc["Laptop"]    # multiple rows if names are not unique
```

---

## 4. Filtering rows

### Boolean masks
```python
mask = df["unit_price"] > 100
df[mask]
df[df["unit_price"] > 100]
```

### Combine conditions
```python
df[(df["category"] == "Electronics") & (df["region"] == "North")]   # AND
df[(df["category"] == "Furniture") | (df["quantity"] > 20)]         # OR
df[~(df["region"] == "North")]                                      # NOT
```

- Use `&`, `|`, `~`, never `and`/`or`/`not`.
- Every condition needs its own parentheses.
- Error "truth value of a Series is ambiguous" = wrong boolean logic.

### Readable helpers
```python
df[df["region"].isin(["North", "East"])]
df[df["price"].between(100, 500)]                       # inclusive
df[df["product"].str.contains("phone", case=False, na=False)]
df[df["product"].str.startswith("M", na=False)]

limit = 100
df.query("price > @limit")
df.query("quantity > 10 and region == 'North'")
```

`na=False` treats missing strings as non-matches. Prefer `query()` for simple conditions; brackets for complex logic or string methods.

---

## 5. Modifying data safely

```python
# SAFE: one .loc operation
df.loc[df["region"] == "West", "quantity"] = 0
df.loc[:, "discounted"] = df["category"] == "Furniture"

# RISKY: chained assignment (may modify a temporary copy)
df[df["region"] == "West"]["quantity"] = 0   # SettingWithCopyWarning
```

Use `.copy()` when you want an independent working DataFrame.

---

## 6. Creating and transforming columns

### Preferred order
**vectorised -> np.where / np.select -> map -> apply -> row loops (last resort)**

### Vectorised arithmetic
```python
df["total"]         = df["quantity"] * df["unit_price"]
df["total_vat"]     = df["total"] * 1.23
df["unit_price_eur"] = (df["unit_price"] / 4.3).round(2)
df["is_bulk"]       = df["quantity"] > 10
revenue = df["total"].sum()
```

Avoid:
```python
for i, row in df.iterrows():
    df.loc[i, "total"] = row["quantity"] * row["unit_price"]
```

### np.where (two outcomes)
```python
import numpy as np
df["size"] = np.where(df["total"] > 5000, "large", "small")
```
If `total` is NaN the comparison is False, so the row becomes "small". Handle NaN first.

### np.select (several outcomes, first match wins)
```python
conditions = [df["total"] > 8000, df["total"] > 2000]
df["priority"] = np.select(conditions, ["high", "medium"], default="low")
```

Order matters. Example of overlap: bulk discount 10%, Furniture 5%:
```python
conditions = [df["quantity"] > 10, df["category"] == "Furniture"]
df["discount"] = np.select(conditions, [0.10, 0.05], default=0.0)
```
A bulk Furniture order gets 10% because the bulk rule is first. Reverse the list if category should win.

### map() - dictionary lookup
```python
region_pl = {"North": "Polnoc", "South": "Poludnie", "East": "Wschod", "West": "Zachod"}
df["region_pl"] = df["region"].map(region_pl)
df["region_pl"] = df["region"].map(region_pl).fillna("unknown")   # explicit fallback
df.loc[df["region_pl"].isna(), "region"].unique()                  # find unmapped
```
Unmatched keys become NaN. Do not hide problems silently.

### apply()
```python
def price_band(price):
    if price < 100: return "cheap"
    elif price < 500: return "mid"
    return "expensive"

df["price_band"] = df["unit_price"].apply(price_band)

# vectorised equivalent
df["price_band"] = np.select([df["unit_price"] < 100, df["unit_price"] < 500],
                             ["cheap", "mid"], default="expensive")
```
`DataFrame.apply(axis=1)` calls Python once per row. Use only when the logic needs the full row.

### Benchmark, do not guess
```python
import timeit
v = timeit.timeit(lambda: np.where(df_big["unit_price"] < 100, "cheap", "other"), number=100)
a = timeit.timeit(lambda: df_big["unit_price"].apply(lambda x: "cheap" if x < 100 else "other"), number=100)
```

### String methods (`.str`)
```python
df["product_lower"]  = df["product"].str.lower()
df["product_len"]    = df["product"].str.len()
df["prefix"]         = df["region"].str[:3]
df["category"]       = df["category"].str.replace("Electronics", "Tech", regex=False)
df[["first", "last"]] = df["full_name"].str.strip().str.split(" ", n=1, expand=True)

# vectorised label (instead of apply axis=1)
df["label"] = df["product"].astype("string") + " x" + df["quantity"].astype("string")
```

### Rename, reorder, drop
```python
work = df.copy()
work = work.rename(columns={"unit_price": "price", "quantity": "qty"})
work = work[["total"] + [c for c in work.columns if c != "total"]]
work = work.drop(columns=["total_with_vat"], errors="ignore")
```

### prepare(df) pipeline
```python
def prepare(df):
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    out["total"] = out["quantity"] * out["unit_price"]
    out["month"] = out["date"].dt.to_period("M").astype("string")
    conds = [out["total"] > 8000, out["total"] > 2000]
    out["priority"] = np.select(conds, ["high", "medium"], default="low")
    out["region_pl"] = out["region"].map(region_pl).fillna("unknown")
    return out
```

### Challenge: salary calculator (no loops)
```python
df["seniority_rate"]   = (df["years_worked"] * 0.02).clip(upper=0.30)
df["seniority_bonus"]  = df["base_salary"] * df["seniority_rate"]
rate = df["performance_score"].map({1: 0, 2: 0, 3: 0.05, 4: 0.10, 5: 0.20})
df["performance_bonus"] = df["base_salary"] * rate
df["total_salary"] = df["base_salary"] + df["seniority_bonus"] + df["performance_bonus"]
df["tax"] = (0.12 * df["total_salary"].clip(upper=120_000)
             + 0.32 * (df["total_salary"] - 120_000).clip(lower=0))
df["net_salary"] = df["total_salary"] - df["tax"]
print(df.groupby("department")["net_salary"].mean().round(2))
```
Assumptions: annual salary, bonuses on base salary, only the part above 120,000 taxed at 32%.

---

## 7. Cleaning and validation

Missing values are a **decision**, not just a command. Keep the raw input intact and document every choice.

### Typical dirty data
Missing values, wrong dtypes (`"$1,250.00"`), inconsistent strings (`north`, `NORTH`, ` North `), duplicates, impossible values (negative quantity, year 2099).

### Step 1: measure missingness
```python
df.isna().sum()
df.isna().mean().mul(100).round(1).sort_values(ascending=False)
df.isna().any(axis=1).sum()      # rows with at least one gap
df.notna().all(axis=1).sum()     # complete rows
df.loc[df["price"].isna()]
```
Empty strings are not automatically missing.

### Step 2: drop, fill or keep?
| Column | Action | Question |
|---|---|---|
| product / id | Often drop/investigate | Can the row be identified? |
| quantity | Do not blindly fill 0 | Missing = zero or unknown? |
| price | Median / group median | Defensible estimate? |
| region | "unknown" | Required for the analysis? |
| optional note | Keep NaN | Would filling invent info? |

### Step 3: dropping
```python
df.dropna()                          # any NaN
df.dropna(subset=["product"])        # only if product missing
df.dropna(thresh=3)                  # keep rows with >= 3 non-null cells
keep_cols = df.columns[df.isna().mean() <= 0.50]
trimmed = df.loc[:, keep_cols]
```

### Step 4: filling
```python
df["price"]  = df["price"].fillna(df["price"].median())
df["region"] = df["region"].fillna("unknown")
df["status"] = df["status"].ffill()            # ordered data only

# group-specific median
df["price"] = df["price"].fillna(df.groupby("product")["price"].transform("median"))
```
Median is more robust than mean. If a group has no known value, the group median is still NaN.

### Step 5: duplicates
```python
df.duplicated().sum()
df.loc[df.duplicated(keep=False)]
df = df.drop_duplicates(keep="first")

# repeated id: keep the newest
df["order_date"] = pd.to_datetime(df["order_date"], format="%d.%m.%Y", errors="coerce")
latest = df.sort_values("order_date").drop_duplicates(subset="id", keep="last")
```
A duplicate row and a repeated id are different problems. Define what makes a record unique first.

### Step 6: dtypes
```python
price_text = (df["price"].astype("string").str.strip()
              .str.replace(r"[$€,]", "", regex=True)
              .replace("", pd.NA))
df["price"] = pd.to_numeric(price_text, errors="coerce")

df["order_date"] = pd.to_datetime(df["order_date"], format="%d.%m.%Y", errors="coerce")
df["quantity"]   = pd.to_numeric(df["quantity"], errors="coerce").astype("Int64")
df["category"]   = df["category"].astype("category")
```
This price parser assumes `$1,250.00`. A value like `1.250,00 €` needs another parser.

### Step 7: standardise strings
```python
df["product"] = df["product"].astype("string").str.strip()
region_key = df["region"].astype("string").str.strip().str.lower()
region_map = {"north": "North", "south": "South", "east": "East", "west": "West"}
df["region"] = region_key.map(region_map).fillna("unknown")
```

### Step 8: outliers - flag, review, decide
```python
df.select_dtypes(include="number").describe()
negative_qty = df.loc[df["quantity"] < 0]
mean, std = df["price"].mean(), df["price"].std()
price_outliers = df.loc[(df["price"] - mean).abs() > 3 * std]
future_dates = df.loc[df["order_date"] > pd.Timestamp.today().normalize()]
```
An unusual value is a clue, not proof of an error. Decide: drop, fix, or flag.

### clean(df) contract: returns `(cleaned_df, report)`
Steps: copy -> normalise -> convert -> deduplicate -> handle gaps -> validate -> report.

```python
report = {
    "rows_before": len(raw),
    "rows_after": len(cleaned),
    "rows_dropped": len(raw) - len(cleaned),
    "values_filled": filled_count,
    "actions_by_column": {
        "price": "filled missing values with product median",
        "region": "normalised case and whitespace",
        "order_date": "parsed as datetime; invalid dates flagged",
    },
}
```

### Tests for clean()
- Normal dirty DataFrame cleaned as expected
- Clean DataFrame stays unchanged
- Input never modified
- Invalid price strings handled and counted
- Duplicate rule followed
- Rows dropped / values filled reported
- Empty input does not crash
- All-missing columns handled

```python
def test_prepare_does_not_modify_input():
    original = sample_df()
    before = original.copy(deep=True)
    result = prepare(original)
    pd.testing.assert_frame_equal(original, before)
    assert "total" in result.columns
    assert "priority" in result.columns
```

### quality_report(df) challenge
Per column: dtype, missing count/%, unique count. Numeric: min, max, mean, outliers beyond 3 std. Dataset: duplicate rows. Hints: constant columns (1 unique value), identifier columns (unique per row), object columns with <20 unique values (consider `category`).

---

## 8. GroupBy and aggregation

### Split -> Apply -> Combine
```python
df.groupby("region")["total"].sum()
```
- `groupby("region")` = split
- `["total"]` = column to aggregate
- `.sum()` = apply

Multiple keys: `df.groupby(["region", "category"])["total"].sum()`

### Aggregation functions
`sum, mean, median, min, max, count, size, std, var, nunique, first, last, any`

### count() vs size()
- `count()` = non-missing values in the selected column
- `size()` = rows in the group (including NaN)

### Quick examples
```python
df.groupby("region")["total"].sum()
df.groupby("category")["quantity"].mean()
df.groupby("region")["total"].max()
df.groupby("region")["product"].nunique()
```

### Multiple aggregations
```python
# dict style (multi-level columns)
df.groupby("region").agg({"total": ["sum", "mean", "min", "max", "count"], "quantity": "mean"})

# named aggregation (best practice)
summary = df.groupby("region").agg(
    revenue=("total", "sum"),
    orders=("total", "size"),
    avg_order=("total", "mean"),
    max_order=("total", "max"),
    products=("product", "nunique"),
).reset_index()
```

### Custom aggregation
```python
def value_range(s):
    return s.max() - s.min()

df.groupby("region").agg(value_range=("total", value_range),
                         avg_quantity=("quantity", "mean"))

def bulk_percentage(q):
    return (q > 10).mean() * 100      # True=1, False=0

df.groupby("region").agg(bulk_pct=("quantity", bulk_percentage))
```

### MultiIndex is a result structure, not an error
```python
res = df.groupby(["region", "category"])["total"].sum()
res.reset_index()            # long format, index -> columns
res.unstack("category")      # wide / pivot-like
```

### agg vs transform vs filter
| Operation | Question | Output |
|---|---|---|
| `agg()` | Summary per group? | one row per group |
| `transform()` | Group value on each row? | same length as input |
| `filter()` | Which whole groups stay? | original rows of kept groups |

```python
# transform
df["region_total"]  = df.groupby("region")["total"].transform("sum")
df["share"]         = df["total"] / df["region_total"]
region_avg          = df.groupby("region")["total"].transform("mean")
df["above_region_avg"] = df["total"] > region_avg

# filter
df.groupby("region").filter(lambda g: g["total"].sum() > 10_000)
df.groupby("category").filter(lambda g: len(g) >= 5)
df.groupby("product").filter(lambda g: g["region"].nunique() > 2)
```

### Ranking and top-N
```python
df["rank_in_region"] = df.groupby("region")["total"].rank(method="dense", ascending=False)

top2 = df.sort_values("total", ascending=False).groupby("region").head(2)   # SORT FIRST

idx = df.groupby("category")["total"].idxmax()
largest = df.loc[idx]
```
Rank methods: `average`, `min`, `max`, `dense` (no gaps), `first`.

### Common groupby mistakes
1. Forgetting output shape - use `reset_index()` when you need columns.
2. Confusing `count` and `size`.
3. Using `agg` when you need row alignment - use `transform`.
4. Taking `head(n)` before sorting.

### Titanic case study
`survived` is 0/1, so its mean = survival rate.
```python
titanic.groupby("pclass")["survived"].mean()
titanic.groupby("sex")["survived"].mean()
titanic.groupby(["pclass", "sex"])["survived"].mean()
titanic.groupby("pclass")["age"].mean()
titanic.groupby("embarked")["fare"].mean()

alone = titanic["sibsp"].eq(0) & titanic["parch"].eq(0)
titanic.loc[alone].groupby("pclass").size()

known_age = titanic.dropna(subset=["age"]).copy()
known_age["is_child"] = known_age["age"] < 18
known_age.groupby("pclass")["is_child"].mean()
```
Always report a group size alongside a rate. Use proportions, not raw counts, for comparisons.

### Sales dashboard function
```python
def dashboard(df):
    data = df.copy()
    # by_region, by_category, by_month, top_products (top 5 + share), growth (MoM abs + %)
    return {"by_region": ..., "by_category": ..., "by_month": ...,
            "top_products": ..., "growth": ...}
```
Requirements: do not modify input, tidy DataFrames, sort months chronologically, handle bad dates deliberately.

```python
# best product per group
product_revenue = df.groupby(["region", "product"])["total"].sum().reset_index()

# monthly + growth
data = df.assign(month=pd.to_datetime(df["date"]).dt.to_period("M").dt.to_timestamp())
monthly = (data.groupby("month")
               .agg(revenue=("total", "sum"), orders=("total", "size"))
               .sort_index())
monthly["revenue_change"]     = monthly["revenue"].diff()
monthly["revenue_change_pct"] = monthly["revenue"].pct_change() * 100
```

Tests (at least 6): all five keys present; values are DataFrames; top_products <= 5 rows; months sorted; growth correct; `by_region["region"].is_unique`; input unchanged.

---

## 9. Combining tables

| Tool | Meaning |
|---|---|
| `concat` | stack (rows or columns) |
| `merge` | match on key columns |
| `join` | align by index |

### concat
```python
all_orders = pd.concat([jan_orders, feb_orders], ignore_index=True)    # rows
wide = pd.concat([prices, quantities], axis=1)                         # columns by index label
```
- `ignore_index=True` gives a fresh 0..n-1 index.
- Different columns -> union of columns, gaps become NaN.
- `axis=1` aligns on index labels, not row number. Different indexes create NaN.
- `join="inner"` keeps only shared labels; `keys=[...]` labels the pieces.

### merge
```python
orders.merge(customers, on="customer_id", how="left")
```

| how | Keys kept | Typical question |
|---|---|---|
| inner (default) | both sides only | Orders with a known customer |
| left | all left + matches | Keep every order |
| right | all right + matches | Keep every customer |
| outer | all from either | Audit both files |
| cross | all pairs | Rarely appropriate |

The default is inner and can silently drop rows.

### Duplicate keys multiply rows
One order x two customer rows with the same id = 2 result rows. Summing revenue then double counts.
```python
customers["customer_id"].duplicated().sum()
```

### Safer merge habit
```python
print(len(orders), len(customers))
merged = orders.merge(customers, on="customer_id", how="left", validate="many_to_one")
print(len(merged))

audit = orders.merge(customers, on="customer_id", how="outer", indicator=True)
audit["_merge"].value_counts()      # both / left_only / right_only
```

| validate= | Left key | Right key |
|---|---|---|
| one_to_one | unique | unique |
| one_to_many | unique | may repeat |
| many_to_one | may repeat | unique |
| many_to_many | may repeat | may repeat |

### Other merge options
| Problem | Use |
|---|---|
| Different key names | `left_on="cust_id", right_on="customer_id"` |
| Two-column key | `on=["country", "customer_code"]` |
| Key is an index | `left_index=True, right_index=True` |
| Same non-key column name | `suffixes=("_order", "_customer")` |
| Audit | `indicator=True` |

### join
```python
orders.set_index("customer_id").join(customers.set_index("customer_id"))
```

### Star schema (fact + lookups)
```python
analysis = (orders
    .merge(customers, on="customer_id", how="left", validate="many_to_one")
    .merge(products,  on="product_id",  how="left", validate="many_to_one"))
```

### Which tool?
| Situation | Tool |
|---|---|
| Jan + Feb files, same columns | `concat(axis=0)` |
| Orders need customer country | `merge(how="left")` |
| Audit all customers and orders | `merge(how="outer", indicator=True)` |
| Both use customer_id as index | `join()` |
| Same row order but different indexes | do not assume `axis=1`; create a real key |

---

## 10. Time series

### Parse -> validate -> sort -> index
```python
df["date"] = pd.to_datetime(df["date"], format="%d.%m.%Y", errors="coerce")
failed = df["date"].isna()
print(df.loc[failed])                 # do not hide failed dates
df = df.dropna(subset=["date"]).sort_values("date")
df = df.set_index("date").sort_index()
```
- `errors="coerce"` turns bad values into NaT.
- `format="mixed"` exists in recent pandas for genuinely mixed formats.
- Check `df["date"].dtype` is `datetime64[ns]`.

### Calendar features
```python
df["year"]    = df["date"].dt.year
df["month"]   = df["date"].dt.month
df["weekday"] = df["date"].dt.day_name()
df["quarter"] = df["date"].dt.quarter
df["week"]    = df["date"].dt.isocalendar().week
```

### Slicing with a DatetimeIndex
```python
df.loc["2026"]
df.loc["2026-03"]
df.loc["2026-01":"2026-03"]     # both ends included
```

### resample() = time-based groupby
```python
monthly = df["revenue"].resample("ME").sum()
quarterly_orders = df["order_id"].resample("QE").count()
monthly = df.resample("ME", on="date")["revenue"].sum()    # date still a column
```

| Alias | Meaning |
|---|---|
| D | day |
| W | week |
| ME / MS | month end / start |
| QE | quarter end |
| YE | year end |
| h / min | hour / minute |

Use modern aliases (`ME`, `QE`, `YE`) in current pandas.

| Question | Operation |
|---|---|
| Revenue per month | `resample("ME").sum()` |
| Avg order per week | `resample("W").mean()` |
| Orders per quarter | `resample("QE").size()` / `.count()` |
| Lowest daily temp | `resample("D").min()` |

### Empty bins
```python
df["revenue"].resample("ME").sum(min_count=1)   # empty bin -> NaN instead of 0
```

### Time + category
```python
monthly_region = df.groupby([pd.Grouper(key="date", freq="ME"), "region"])["revenue"].sum()
```

### Missing periods need a domain decision
```python
daily_orders = df["order_id"].resample("D").count()
all_days = pd.date_range(daily_orders.index.min(), daily_orders.index.max(), freq="D")
daily_orders = daily_orders.reindex(all_days).fillna(0)      # no orders = 0

daily_temp = df["temperature"].resample("D").mean().reindex(all_days)
temperature = daily_temp.interpolate()                        # justify this!
```
No orders can mean zero. A missing sensor reading is unknown, not 0 degrees.

### Rolling windows
```python
monthly_ma = monthly.rolling(3).mean()
daily_ma   = daily.rolling("7D").mean()
monthly.rolling(3, min_periods=1).mean()
```
- `rolling(7)` = 7 **observations** (rows), not always 7 days.
- `rolling("7D")` = 7 calendar days (needs a datetime index).
- NaN at the start = full window not yet available.
- `min_periods` changes how much evidence is required, not the window size.
- A moving average is smoothing, not a forecast.

### Change between periods
```python
monthly = df["revenue"].resample("ME").sum().to_frame("revenue")
monthly["absolute_change"] = monthly["revenue"].diff()
monthly["fraction_change"] = monthly["revenue"].pct_change()
monthly["previous_month"]  = monthly["revenue"].shift(1)
monthly["cumulative"]      = monthly["revenue"].cumsum()
monthly["growth_pct"]      = monthly["revenue"].pct_change() * 100
```
- `diff()` = same unit as the data (+25 revenue)
- `pct_change()` = fraction: 0.25 = +25%
- `pct_change(periods=12)` = year over year, only valid with consecutive monthly rows

### Weekdays, business days, time zones
```python
df["is_weekend"] = df.index.dayofweek >= 5
weekday_avg = df.loc[~df["is_weekend"], "total"].mean()
weekend_avg = df.loc[df["is_weekend"], "total"].mean()
```
`pd.bdate_range()` is Mon-Fri and does **not** remove public holidays.

```python
idx = idx.tz_localize("Europe/Warsaw")   # attach a zone to naive times
idx_utc = idx.tz_convert("UTC")          # same instant, different clock display
```

### End-to-end: merge, then analyse
```python
orders["order_date"] = pd.to_datetime(orders["order_date"])
sales = orders.merge(customers, on="customer_id", how="left", validate="many_to_one")
monthly = (sales.groupby([pd.Grouper(key="order_date", freq="ME"), "country"])["total"]
                .sum().rename("revenue").reset_index()
                .sort_values(["country", "order_date"]))
monthly["mom_pct"] = monthly.groupby("country")["revenue"].pct_change() * 100
```
Bad joins create bad trends. Validate before analysing time.

### trend_report() challenge
Output columns: `revenue, order_count, avg_order_value, revenue_change_pct, orders_change_pct, avg_order_change_pct, rolling_revenue, trend` (up/down/flat). Also best/worst period, a text summary, empty-DataFrame and single-period handling, 6 tests.

```python
ma = report["revenue"].rolling(3, min_periods=1).mean()
previous_ma = ma.shift(1)
report["rolling_revenue"] = ma
report["trend"] = np.select(
    [previous_ma.isna(), ma > previous_ma, ma < previous_ma],
    ["unknown", "up", "down"], default="flat")
```
Edge cases: first period, equal MAs ("flat"), empty input, one period, missing month, zero previous revenue, sorted output.

---

## 11. Visualisation

A chart is an answer, not decoration. Workflow: **ask -> prepare -> choose -> plot -> review -> export**.

### Choose the chart by the question
| Question | Chart | Why |
|---|---|---|
| Change over time | Line | Order of time matters |
| Which category is larger | Bar / barh | Lengths are easy to compare |
| Distribution | Histogram / box | Spread, shape, outliers |
| Two variables together | Scatter | Each point is one observation |
| Composition of groups | Stacked bar | Parts within totals |

Pie charts are rarely best. People compare lengths better than angles. Use only with very few parts and a meaningful whole.

### Pandas + Matplotlib
```python
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

revenue = df.groupby("region")["total"].sum().sort_values(ascending=False)
ax = revenue.plot(kind="bar", color="#168E98")
ax.set_title("North generates the most revenue")
ax.set_xlabel("Region")
ax.set_ylabel("Revenue (PLN)")
plt.tight_layout()
plt.savefig("revenue_by_region.png", dpi=150)
plt.show()
```
`plot()` returns an Axes - store it in `ax`.

### Aggregate before plotting
Plotting raw orders does not answer "which region earns most". Group first.

### Bar vs barh
```python
revenue_by_product = df.groupby("product")["total"].sum().sort_values()
revenue_by_product.plot(kind="barh")    # ascending sort puts the largest on top
```

### Line chart
```python
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values("date")
monthly = df.set_index("date").resample("ME")["total"].sum()
monthly.plot(marker="o")
```
Unsorted dates create a zig-zag. A trend line does not prove cause.

### Histogram
```python
df["total"].plot(kind="hist", bins=20, edgecolor="white")
plt.xlabel("Order value (PLN)")
plt.ylabel("Number of orders")

values = df["total"].dropna()
plt.hist(values, bins=20)
plt.axvline(values.mean(), color="red", linestyle="--", label="Mean")
plt.axvline(values.median(), color="orange", linestyle=":", label="Median")
plt.legend()
```
Few bins hide structure; many bins show noise. If big orders pull the mean right, mean > median.

### Box plot
```python
df.boxplot(column="total", by="category")
plt.suptitle("")
```
Median line; box = Q1-Q3 (IQR); whiskers to 1.5 x IQR; points beyond = potential outliers (investigate, do not auto-delete).

| Histogram | Box plot |
|---|---|
| Shape of one distribution | Median, quartiles, spread |
| Shows skew / multiple peaks | Compact group comparison |
| Sensitive to bin count | Hides full shape |

### Scatter
```python
ax = df.plot(kind="scatter", x="quantity", y="unit_price", alpha=0.6)
ax.set_xlabel("Quantity (units)")
ax.set_ylabel("Unit price (PLN)")

fig, ax = plt.subplots()
for category, group in df.groupby("category"):
    ax.scatter(group["quantity"], group["unit_price"],
               s=20 + 180 * group["total"] / df["total"].max(),
               label=category, alpha=0.65)
ax.legend(title="Category")
```
Association is not causation.

### Grouped, stacked, 100% stacked
```python
pivot = df.pivot_table(index="region", columns="category",
                       values="total", aggfunc="sum", fill_value=0)
pivot.plot(kind="bar")                  # grouped
pivot.plot(kind="bar", stacked=True)    # total + composition
share = pivot.div(pivot.sum(axis=1), axis=0)
share.plot(kind="bar", stacked=True)    # proportions only
```
- Grouped: revenue per category in each region.
- Stacked: total and contribution.
- 100% stacked: product mix, **not** which region earns most.

### Moving average, formatting, annotation
```python
monthly = df.set_index("date").sort_index()["total"].resample("ME").sum()
ax = monthly.plot(marker="o", label="Monthly revenue")
monthly.rolling(3).mean().plot(ax=ax, label="3-month moving average")
ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
best_month, best_value = monthly.idxmax(), monthly.max()
ax.annotate(f"Peak: {best_value:,.0f} PLN", xy=(best_month, best_value),
            xytext=(10, 15), textcoords="offset points",
            arrowprops={"arrowstyle": "->"})
ax.legend()
```

### Subplots and dashboard
Figure = the page; Axes = one chart.
```python
fig, axes = plt.subplots(2, 2, figsize=(12, 8))
revenue_region.plot(kind="bar", ax=axes[0, 0])
monthly.plot(ax=axes[0, 1])
df["total"].plot(kind="hist", ax=axes[1, 0])
df.boxplot(column="total", by="category", ax=axes[1, 1])
fig.suptitle("Sales performance overview")
fig.tight_layout(rect=[0, 0, 1, 0.96])
```
Four views: trend, comparison, composition, distribution.

### Honest charts
- Bar charts start at zero; a truncated axis exaggerates differences.
- Line charts may use a non-zero axis, but make the scale clear.
- Title states the finding. Both axes labelled with units. Legend when colour encodes groups.
- Max ~8 categories; otherwise table or top-N.
- Use distinct markers/line styles so it works in grayscale. Avoid 3D and clutter.

### Export
```python
fig, ax = plt.subplots(figsize=(8, 5))
monthly.plot(ax=ax, marker="o")
ax.set_title("Monthly revenue increased")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue (PLN)")
fig.tight_layout()
fig.savefig("monthly_revenue.png", dpi=150, bbox_inches="tight")
plt.show()
```
Call `savefig` before `show`, or the PNG may be blank.

### Plotting mistakes
| Mistake | Fix |
|---|---|
| Raw orders to compare regions | `groupby` first |
| Dates out of order | `to_datetime` + sort |
| Money as `1.2e6` | `StrMethodFormatter` |
| Overlapping labels | `barh`, sort, top N |
| Missing legend | set labels + `ax.legend()` |
| Blank/clipped PNG | `tight_layout`, `savefig` before `show` |

### Final challenge: make_report(df, output_dir)
Create six PNG charts and `report.md` with relative image links; generate sentences from calculated values (no hard-coded claims); run on two datasets.

### Chart quality checklist
- One clear question?
- Right chart type?
- Aggregated at the right level?
- Dates sorted, axes labelled with units?
- Finding-based title?
- Legend and number format clear?
- Honest scale, readable in grayscale?
- PNG saved and verified?

---

## 12. Reusable functions and testing

```python
def filter_below(df, column, value):
    if column not in df.columns:
        raise ValueError(f"Unknown column: {column}")
    return df[df[column] < value]

def filter_between(df, column, low, high): ...     # inclusive range
def filter_by_values(df, column, values): ...      # Series.isin(values)

def top_n(df, column, n):
    if column not in df.columns:
        raise ValueError(f"Unknown column: {column}")
    return df.nlargest(n, columns=column)
```
Validate `n >= 0` as an extension.

```python
def test_filter_below():
    result = filter_below(df, "quantity", 10)
    assert (result["quantity"] < 10).all()
```

### report(df, **filters) challenge
```python
report(df, region="North", category="Electronics")
```
1. Validate every column.
2. Apply all filters (AND).
3. Print matched rows / total rows.
4. Print total value (`quantity * unit_price` or an existing total column).
5. Return the filtered DataFrame.

Tests:
1. One filter returns only matching rows.
2. Two filters use AND.
3. No match: empty DataFrame and total 0.
4. Unknown column raises `ValueError`.
5. `report(df)` with no filters behaves as documented.

```python
with pytest.raises(ValueError, match="Unknown column"):
    report(df, department="North")
```

---

## 13. End-to-end analysis example

Question: **Do smokers have higher average insurance charges?**
```python
# 1. inspect and validate columns
# 2. check missing / duplicate rows
summary = df.groupby("smoker")["charges"].agg(
    count="count", mean="mean", median="median", std="std")
summary["mean_difference"] = summary["mean"] - summary["mean"].min()
summary.plot(kind="bar", y="mean")
```
- Code produces the number.
- Chart supports the comparison (show spread where useful).
- A sentence states the size of the difference and avoids causal claims.

---

## 14. Extras from the PandasGuide PDF

> The PDF was written for Python 3.6 / pandas 0.22. Some syntax is outdated: `.ix` is removed (use `.loc`/`.iloc`), `DataFrame.from_csv` is removed (use `read_csv`), `sum(level=...)` is removed (use `groupby(level=...)`), `fillna(method="ffill")` is replaced by `.ffill()`, and freq `"M"`/`"A"`/`"H"` are now `"ME"`/`"YE"`/`"h"`.

### Series and DataFrame creation
```python
s = pd.Series(['FB', '2001-08-02', 90, 3.2], index=['name', 'date', 'shares', 'price'])
s['shares']; s[['shares', 'price']]

data = {'name': ['AA', 'IBM', 'GOOG'], 'shares': [100, 30, 90], 'price': [12.3, 10.3, 32.2]}
df = pd.DataFrame(data)
df['owner'] = 'Unknown'
df = df.set_index('name')
del df['owner']
df.drop('shares', axis=1)
```

### Reading and writing files
```python
pd.read_csv('ex1.csv')
pd.read_csv('ex2.csv', header=None)
pd.read_csv('ex2.csv', names=['a', 'b', 'c', 'd', 'message'], index_col='message')
pd.read_csv('csv_mindex.csv', index_col=['key1', 'key2'])
pd.read_csv('ex4.csv', skiprows=[0, 2, 3])
pd.read_csv('titles.csv', encoding='utf-8')
pd.set_option('max_rows', 10, 'max_columns', 10)

d.to_csv('d_out.csv')
d.to_csv('d_out2.csv', header=False, index=False)
```

### Handy operations
```python
titles['year'].value_counts().sort_index().plot()
t[t['title'].str.startswith("Maa")]
t[(t['year'] >= 1990) & (t['year'] < 2000)]
t[t['title'] == 'Macbeth'].sort_values('year')

c['n'].isnull(); c['n'].notnull()
c[c['n'].isnull()].fillna('NA')

decade = c['year'] // 10 * 10          # custom group key
c.groupby(decade).n.size()
c.groupby([c['year'] // 10 * 10, 'type']).size().unstack()
```

### Self-merge (co-stars)
```python
c = casts[casts['name'] == 'Aaron Abrams']
costar = c.merge(casts, on=['title', 'year'])
costar = costar[costar['name_y'] != 'Aaron Abrams']
```

### Index speed
Setting and **sorting** an index makes `.loc` lookups much faster (about 9.85 ms down to 0.48 ms in the PDF's test).
```python
cs = cast.set_index(['title']).sort_index()
cs.loc['Macbeth']
cm = cast.set_index(['title', 'n']).sort_index()
cm.loc['Macbeth'].loc[4:18]
cm.reset_index('n')
```

### NumPy basics
```python
d = np.array([1, 2, 3]); nd = np.array([[1, 2, 3], [3, 4, 5]])
nd.shape; nd.dtype
np.zeros([3, 2]); np.eye(3); np.ones_like(e2)
o.astype(np.int32)

data[name == 'a']
data[(data > 1) & (data < 2)]

a = np.arange(0, 20).reshape(4, 5)
a[[2, 0, 1]]; a.T
np.concatenate([arr, rn]); np.concatenate([arr, rn], axis=1)
```

### Hierarchical indexing
```python
data = pd.Series([10, 20, 30, 40, 15, 25, 35, 25],
                 index=[['a']*4 + ['b']*4, ['obj1', 'obj2', 'obj3', 'obj4']*2])
data['b']; data[:, 'obj2']
data.unstack(); data.unstack(0); d.stack()

df.index.names = ['key1', 'key2']
df.swaplevel('key1', 'key2')
df.sort_index(level='key2')
```

### Duplicates and replace
```python
df.duplicated(); df.drop_duplicates(); df.drop_duplicates(keep="last")
df.drop_duplicates(['k1']); df.drop_duplicates(['k1', 'k2'])
df.replace('one', 'One'); df.replace({'one': 'One', 3: 30})
```

### Merge notes
Many-to-one merge multiplies rows: 3 `b` rows x 2 `b` rows = 6 rows. Always set `on=`. Use `left_on`/`right_on` for different names. `how` = `left`, `right`, `outer`; default inner.

### GroupBy iteration
```python
gp1 = df['data1'].groupby(df['k1'])
gp2 = df['data1'].groupby([df['k1'], df['k2']])
for name, group in gp1: ...
for (k1, k2), group in gp2: ...
gp1.mean(); gp1.max(); gp2.min()
```

### Dates, periods, offsets
```python
pd.date_range('2011-03-01 10:15', periods=10, freq='ME')
pd.date_range(start='2015 Jul 2 10:15', end='2015 July 12', freq='12h', tz='Asia/Kolkata')
rng.tz_convert('Australia/Sydney')

pd.to_datetime(dd)                       # US style
pd.to_datetime(dd, dayfirst=True)        # European

pr = pd.Period('2012', freq='M')
pr.asfreq('D', 'start')                  # 2012-01-01
pr.asfreq('D', 'end')                    # 2012-01-31
pd.period_range('2010', '2015', freq='Y')
d.to_period(freq='M'); prd.to_timestamp(how='end')

pd.Timedelta('3 days')
pd.Timestamp('9 July 2016 12:00') + pd.Timedelta('1 day 3 min')
```

### Stocks example
```python
stocks = pd.read_csv('stocks.csv', parse_dates=['date'], index_col='date')
stocks.loc['1990-Feb-01':'1990-Feb-06']        # end date included
stocks.loc['1990-Feb']
stocks.resample('BME').mean()                  # business month end
stocks.resample('BME').size()
stocks.resample('B').asfreq().ffill()          # upsample + forward fill
stocks.AA.rolling(window=200).mean().plot()
```
Slicing by date needs a sorted index (`sort_index()`).

### Multi-file example (baby names)
Yearly files `yob1880.txt` ... have `name,gender,birthcount`.
```python
names1880 = pd.read_csv('yob1880.txt', names=['name', 'gender', 'birthcount'])
len(names1880)    # 2000 rows
```
The PDF text cuts off in chapter 6 (it continues into totals by sex and `pivot_table`).

### Plain-Python (csv module) vs pandas
`csv.DictReader`, list comprehensions, `operator.itemgetter` (sort), `collections.Counter` (count by year), `collections.defaultdict(list)` (group by year). Works, but pandas is far shorter for the same tasks.

---

## 15. Common mistakes cheat sheet

| Mistake | Why it is a problem | Better habit |
|---|---|---|
| `and` / `or` with Series | Truth value is ambiguous | `&`, `\|`, `~` with parentheses |
| Chained assignment | Might edit a temporary copy | One `.loc[mask, col] = value` |
| Filling every NaN with 0 | Changes unknown to known-zero | Choose per column and justify |
| Blind merge | Rows vanish or multiply | Check keys, counts, `indicator`, `validate` |
| Relying on default `how="inner"` | Silent row loss | Choose `how` on purpose |
| `rolling(7)` as 7 days | It means 7 observations | `rolling("7D")` |
| `pct_change` read as percent | 0.15 = 15% | Multiply by 100 for display |
| `groupby().head(n)` unsorted | First rows as they appear | Sort first |
| `count()` vs `size()` | NaN handling differs | Know which you need |
| Raw rows plotted by group | Wrong level of detail | Aggregate first |
| Chart without units/finding | Unreadable | Title + labels + honest scale |
| Mutating the raw input | Hidden side effects | `df.copy()`, test with `assert_frame_equal` |
| Auto-deleting outliers | May be real | Flag, review, decide |

---

## 16. Exit-ticket questions

**Selecting & filtering**
1. Difference between `df["product"]` and `df[["product"]]`?
2. Why does `df.loc[2:5]` include one more row than `df.iloc[2:5]`?
3. Why `&` instead of `and`?
4. When is `query()` easier to read?
5. Why is `.loc` safer than chained assignment?

**Transformations & cleaning**
1. Why is `quantity * unit_price` better than `iterrows()`?
2. When choose `map()`, `apply()`, `np.where()`, `np.select()`?
3. Why can filling missing quantity with 0 corrupt an analysis?
4. Duplicate row vs repeated id?
5. How do you prove `clean(df)` did not modify its input?

**GroupBy**
- Explain split-apply-combine in your own words and write one correct groupby expression.
- Need a summary per group: `agg`. Group value on every row: `transform`. Keep only some groups: `filter`. Top rows per group: `sort_values` + `groupby().head()`. Index of group max: `idxmax`.

**Combining & time**
- Stacking, matching keys, or aligning indexes?
- Why does the output have exactly these rows?
- Does `rolling(7)` mean 7 rows or 7 calendar days here?

**Visualisation**
- Choose the chart for the question. Prepare and aggregate first. Make it readable and honest.
