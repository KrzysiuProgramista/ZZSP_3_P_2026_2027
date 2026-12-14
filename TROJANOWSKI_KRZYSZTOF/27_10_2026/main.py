"""DATA RESCUE: Complete Solution for Missions 1–5."""

from __future__ import annotations

import os
import numpy as np
import pandas as pd

REGION_CODE_MAP: dict[str, str] = {
    "North": "N",
    "South": "S",
    "East": "E",
    "West": "W",
}

PRODUCT_CANONICAL_MAP: dict[str, str] = {
    "laptop pro 14": "Laptop Pro 14",
    "wireless mouse": "Wireless Mouse",
    "desk lamp": "Desk Lamp",
}

WORD_TO_INT: dict[str, int] = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


# ==============================================================================
# MISSION 1 — Profile the damage
# ==============================================================================
def profile_damage(df: pd.DataFrame) -> dict:
    """Inspect dataset shape, dtypes, missingness, duplicates, and categorical values."""
    n_rows = len(df)
    missing_counts = df.isna().sum().to_dict()
    missing_pct = {
        col: round((cnt / n_rows) * 100, 2) if n_rows else 0.0
        for col, cnt in missing_counts.items()
    }

    exact_duplicate_rows = int(df.duplicated().sum())
    repeated_id_rows = int(df["id"].duplicated().sum()) if "id" in df.columns else 0
    repeated_ids = (
        sorted(df.loc[df["id"].duplicated(keep=False), "id"].dropna().unique().tolist())
        if "id" in df.columns
        else []
    )

    cat_cols = [c for c in ["region", "category", "channel", "product"] if c in df.columns]
    unique_values = {col: df[col].value_counts(dropna=False).to_dict() for col in cat_cols}

    return {
        "shape": df.shape,
        "dtypes": {col: str(dt) for col, dt in df.dtypes.items()},
        "missing_counts": {k: int(v) for k, v in missing_counts.items()},
        "missing_pct": missing_pct,
        "exact_duplicate_rows": exact_duplicate_rows,
        "repeated_id_rows": repeated_id_rows,
        "repeated_ids": repeated_ids,
        "unique_values": unique_values,
    }


# ==============================================================================
# MISSION 2 — Clean the raw columns
# ==============================================================================
def _parse_price_value(val: object) -> float:
    """Convert price strings (currency symbols, space/comma thousands, comma decimals) to float64."""
    if pd.isna(val):
        return np.nan
    s = str(val).strip()
    if s == "" or s.lower() in {"unknown", "nan", "none", "n/a", "null"}:
        return np.nan

    s = s.replace("€", "").replace("$", "").replace("£", "").replace(" ", "")
    if not s:
        return np.nan

    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s and "." not in s:
        s = s.replace(",", ".")

    try:
        return float(s)
    except ValueError:
        return np.nan


def _parse_quantity_value(val: object) -> int | pd.NAType:
    """Convert numeric or word quantities into nullable Int64 or pd.NA."""
    if pd.isna(val):
        return pd.NA
    s = str(val).strip().lower()
    if s == "" or s in {"unknown", "nan", "none", "n/a", "null"}:
        return pd.NA
    if s in WORD_TO_INT:
        return WORD_TO_INT[s]
    try:
        num = float(s)
        if np.isfinite(num) and num.is_integer():
            return int(num)
        return pd.NA
    except ValueError:
        return pd.NA


def _normalise_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise compatible column names across data.csv, dirty_data.csv, and dirty_sales.csv."""
    out = df.copy(deep=True)
    rename_map: dict[str, str] = {}
    if "order_date" not in out.columns and "date" in out.columns:
        rename_map["date"] = "order_date"
    if "price" not in out.columns and "unit_price" in out.columns:
        rename_map["unit_price"] = "price"
    if rename_map:
        out = out.rename(columns=rename_map)
    if "id" not in out.columns:
        out.insert(0, "id", [f"ROW-{i + 1:04d}" for i in range(len(out))])
    return out


def clean_sales(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return a cleaned copy and a report of cleaning actions without mutating df."""
    out = _normalise_schema(df)
    initial_rows = len(out)

    # 1. Strip whitespace from string/object columns; treat blank strings as NaN
    str_cols = out.select_dtypes(include=["object", "string"]).columns
    whitespace_cells_stripped = 0
    for col in str_cols:
        before = out[col]
        stripped = before.where(before.isna(), before.astype(str).str.strip())
        stripped = stripped.mask(stripped.notna() & (stripped == ""), np.nan)
        whitespace_cells_stripped += int((before.fillna("") != stripped.fillna("")).sum())
        out[col] = stripped

    # 2. Standardise product, category, region, and optional channel values
    standardised_values = 0
    if "product" in out.columns:
        prod_before = out["product"].copy()
        out["product"] = out["product"].map(
            lambda x: np.nan
            if pd.isna(x)
            else PRODUCT_CANONICAL_MAP.get(str(x).lower(), str(x).title())
        )
        standardised_values += int((prod_before.fillna("") != out["product"].fillna("")).sum())

    if "category" in out.columns:
        cat_before = out["category"].copy()
        out["category"] = out["category"].where(
            out["category"].isna(), out["category"].astype(str).str.title()
        )
        standardised_values += int((cat_before.fillna("") != out["category"].fillna("")).sum())

    if "region" in out.columns:
        reg_before = out["region"].copy()
        out["region"] = out["region"].where(
            out["region"].isna(), out["region"].astype(str).str.title()
        )
        standardised_values += int((reg_before.fillna("") != out["region"].fillna("")).sum())

    if "channel" in out.columns:
        chan_before = out["channel"].copy()
        out["channel"] = out["channel"].where(
            out["channel"].isna(), out["channel"].astype(str).str.title()
        )
        standardised_values += int((chan_before.fillna("") != out["channel"].fillna("")).sum())

    # 3. Convert price to float64; keep invalid/unknown/missing as NaN (not 0)
    price_before = out["price"].copy()
    out["price"] = out["price"].map(_parse_price_value).astype("float64")
    price_fixed = int((price_before.notna() & out["price"].notna()).sum())

    # 4. Convert quantity to nullable Int64; keep 0 and negative values so they can be flagged
    qty_before = out["quantity"].copy()
    out["quantity"] = pd.Series(
        out["quantity"].map(_parse_quantity_value), index=out.index, dtype="Int64"
    )
    qty_fixed = int((qty_before.notna() & out["quantity"].notna()).sum())

    # 5. Parse order_date (supports DD.MM.YYYY and ISO YYYY-MM-DD); invalid dates -> NaT
    date_before = out["order_date"].copy()
    parsed_dmy = pd.to_datetime(out["order_date"], format="%d.%m.%Y", errors="coerce")
    parsed_iso = pd.to_datetime(out["order_date"], format="%Y-%m-%d", errors="coerce")
    out["order_date"] = parsed_dmy.fillna(parsed_iso)
    invalid_dates = int((date_before.notna() & out["order_date"].isna()).sum())

    # 6. Drop exact duplicate rows; for repeated IDs, keep newest order_date (NaT last)
    exact_dups_dropped = int(out.duplicated().sum())
    out = out.drop_duplicates().copy()
    rows_after_exact = len(out)

    repeated_ids = sorted(
        out.loc[out["id"].duplicated(keep=False), "id"].dropna().unique().tolist()
    )
    out = (
        out.sort_values(by=["order_date"], ascending=True, na_position="last", kind="mergesort")
        .drop_duplicates(subset=["id"], keep="last")
        .sort_index()
        .reset_index(drop=True)
    )
    repeated_id_rows_dropped = int(rows_after_exact - len(out))

    report = {
        "initial_rows": initial_rows,
        "final_rows": len(out),
        "dropped_rows": int(initial_rows - len(out)),
        "exact_duplicates_dropped": exact_dups_dropped,
        "repeated_id_rows_dropped": repeated_id_rows_dropped,
        "repeated_ids": repeated_ids,
        "fixed_values": {
            "whitespace_cells_stripped": whitespace_cells_stripped,
            "standardised_categorical_values": standardised_values,
            "price_parsed": price_fixed,
            "quantity_parsed": qty_fixed,
            "invalid_dates_coerced_to_nat": invalid_dates,
        },
        "remaining_missing_values": {col: int(out[col].isna().sum()) for col in out.columns},
    }
    return out, report


# ==============================================================================
# MISSION 3 — Create useful columns (vectorised)
# ==============================================================================
def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy enriched with derived columns using vectorised operations."""
    out = df.copy(deep=True)
    qty_float = out["quantity"].astype("float64")
    price_float = out["price"].astype("float64")

    out["total"] = qty_float * price_float
    out["total_with_vat"] = out["total"] * 1.23
    out["is_bulk"] = out["quantity"].ge(10)

    has_total = out["total"].notna()
    priority_vals = np.select(
        [
            (has_total & (out["total"] >= 5000)).to_numpy(dtype=bool),
            (has_total & (out["total"] >= 1000)).to_numpy(dtype=bool),
            (has_total & (out["total"] < 1000)).to_numpy(dtype=bool),
        ],
        ["high", "medium", "low"],
        default=None,
    )
    out["priority"] = pd.Series(priority_vals, index=out.index, dtype="string")

    mapped_region = out["region"].map(REGION_CODE_MAP)
    out["region_code"] = pd.Series(
        np.where(out["region"].isna(), pd.NA, mapped_region.fillna("UNK")),
        index=out.index,
        dtype="string",
    )

    prod_str = out["product"].astype("string").fillna("Unknown Product")
    qty_str = out["quantity"].astype("string").fillna("?")
    out["product_label"] = prod_str + " (x" + qty_str + ")"
    return out


# ==============================================================================
# MISSION 5 — Repeatable pipeline
# ==============================================================================
def prepare_sales(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Run cleaning and feature engineering without mutating the input DataFrame."""
    cleaned, report = clean_sales(df)
    enriched = add_features(cleaned)
    return enriched, report


# ==============================================================================
# MISSION 4 — Management questions
# ==============================================================================
def answer_management_questions(
    df: pd.DataFrame,
    max_valid_date: str = "2026-10-31",
    high_price_threshold: float = 50000.0,
) -> dict:
    """Compute answers to all 6 management questions from the enriched DataFrame."""
    category_sales = (
        df.groupby("category", dropna=False)["total"]
        .sum(min_count=1)
        .sort_values(ascending=False)
    )
    top_category = str(category_sales.index[0])
    top_category_sales = float(category_sales.iloc[0])

    top_5_orders = (
        df.sort_values("total", ascending=False)
        .head(5)[["id", "order_date", "product", "category", "region", "quantity", "price", "total"]]
        .copy()
    )

    region_order_counts = (
        df.groupby("region", dropna=False)["id"].count().sort_values(ascending=False)
    )
    top_region = str(region_order_counts.index[0])
    top_region_count = int(region_order_counts.iloc[0])

    missing_pq_df = df[df["price"].isna() | df["quantity"].isna()].copy()
    total_sales_excl_vat = float(df["total"].sum())
    total_sales_incl_vat = float(df["total_with_vat"].sum())

    cutoff_ts = pd.Timestamp(max_valid_date)
    cond_invalid_date = df["order_date"].isna().fillna(False).to_numpy(dtype=bool)
    cond_future_date = (
        (df["order_date"].notna() & (df["order_date"] > cutoff_ts))
        .fillna(False)
        .to_numpy(dtype=bool)
    )
    cond_missing_qty = df["quantity"].isna().fillna(False).to_numpy(dtype=bool)
    cond_non_pos_qty = (
        (df["quantity"].notna() & (df["quantity"] <= 0))
        .fillna(False)
        .to_numpy(dtype=bool)
    )
    cond_missing_price = df["price"].isna().fillna(False).to_numpy(dtype=bool)
    cond_outlier_price = (
        (df["price"].notna() & (df["price"] > high_price_threshold))
        .fillna(False)
        .to_numpy(dtype=bool)
    )

    any_flag = (
        cond_invalid_date
        | cond_future_date
        | cond_missing_qty
        | cond_non_pos_qty
        | cond_missing_price
        | cond_outlier_price
    )

    reasons = np.select(
        [
            cond_invalid_date,
            cond_future_date,
            cond_non_pos_qty,
            cond_missing_qty,
            cond_missing_price,
            cond_outlier_price,
        ],
        [
            "invalid_date",
            "future_date",
            "non_positive_quantity",
            "missing_quantity",
            "missing_or_unknown_price",
            "suspicious_high_price",
        ],
        default="",
    )

    flagged_orders = df.loc[
        any_flag, ["id", "order_date", "product", "quantity", "price", "total"]
    ].copy()
    flagged_orders["review_reason"] = reasons[any_flag]

    return {
        "top_category": top_category,
        "top_category_sales": top_category_sales,
        "category_sales": category_sales,
        "top_5_orders": top_5_orders,
        "top_region": top_region,
        "top_region_count": top_region_count,
        "region_order_counts": region_order_counts,
        "missing_price_or_quantity_count": int(len(missing_pq_df)),
        "missing_price_or_quantity_ids": missing_pq_df["id"].tolist(),
        "total_sales_excl_vat": total_sales_excl_vat,
        "total_sales_incl_vat": total_sales_incl_vat,
        "flagged_orders": flagged_orders,
    }


if __name__ == "__main__":
    target_file = "dirty_data.csv" if os.path.exists("dirty_data.csv") else "dirty_sales.csv"
    raw = pd.read_csv(target_file, dtype=str)

    print(f"=== MISSION 1: DAMAGE PROFILE ({target_file}) ===")
    profile = profile_damage(raw)
    print("Shape:", profile["shape"])
    print("Missing %:", profile["missing_pct"])
    print(
        "Duplicates:",
        profile["exact_duplicate_rows"],
        "Repeated IDs:",
        profile["repeated_ids"],
    )

    print("\n=== MISSIONS 2, 3 & 5: PIPELINE EXECUTION ===")
    cleaned, report = prepare_sales(raw)
    print("Report:", report)
    print(cleaned.to_string())

    print("\n=== MISSION 4: MANAGEMENT ANSWERS ===")
    answers = answer_management_questions(cleaned)
    print("Highest category:", answers["top_category"], f"{answers['top_category_sales']:,.2f}")
    print("\nTop 5 orders:")
    print(answers["top_5_orders"].to_string(index=False))
    print("\nTop region:", answers["top_region"], answers["top_region_count"])
    print(
        "\nMissing price or quantity:",
        answers["missing_price_or_quantity_count"],
        answers["missing_price_or_quantity_ids"],
    )
    print(
        "\nTotal sales excl VAT:",
        f"{answers['total_sales_excl_vat']:,.2f}",
        "| incl VAT:",
        f"{answers['total_sales_incl_vat']:,.2f}",
    )
    print("\nFlagged orders:")
    print(answers["flagged_orders"].to_string(index=False))