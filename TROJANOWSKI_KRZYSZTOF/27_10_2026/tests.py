"""Pytest test suite for Missions 1–5 in main.py."""

import pandas as pd
import pytest

from main import (
    answer_management_questions,
    prepare_sales,
    profile_damage,
)


def _sample_dirty_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": "1",
                "product": "Laptop",
                "category": "Electronics",
                "region": "North",
                "quantity": "3",
                "price": "3 500.00",
                "order_date": "05.01.2026",
            },
            {
                "id": "2",
                "product": "mouse ",
                "category": "Electronics",
                "region": "north",
                "quantity": "25",
                "price": "45.00",
                "order_date": "07.01.2026",
            },
            {
                "id": "10",
                "product": "Chair",
                "category": "Furniture",
                "region": "South",
                "quantity": "20",
                "price": "450.00",
                "order_date": "03.03.2026",
            },
            {
                "id": "10",
                "product": "Chair",
                "category": "Furniture",
                "region": "South",
                "quantity": "20",
                "price": "450.00",
                "order_date": "03.03.2026",
            },
            {
                "id": "8",
                "product": "Mouse",
                "category": "Electronics",
                "region": "West",
                "quantity": "-40",
                "price": "45.00",
                "order_date": "14.02.2026",
            },
            {
                "id": "17",
                "product": "Monitor",
                "category": "Electronics",
                "region": "West",
                "quantity": "6",
                "price": None,
                "order_date": "23.04.2026",
            },
        ],
        dtype=str,
    )


def test_input_dataframe_not_mutated():
    raw = _sample_dirty_df()
    snapshot = raw.copy(deep=True)
    _cleaned, _report = prepare_sales(raw)
    assert raw.equals(snapshot)


def test_numeric_and_string_standardisation():
    raw = _sample_dirty_df()
    cleaned, _report = prepare_sales(raw)

    r1 = cleaned[cleaned["id"] == "1"].iloc[0]
    assert r1["price"] == pytest.approx(3500.00)
    assert r1["quantity"] == 3
    assert r1["region_code"] == "N"

    r2 = cleaned[cleaned["id"] == "2"].iloc[0]
    assert r2["product"] == "Mouse"
    assert r2["region"] == "North"
    assert bool(r2["is_bulk"]) is True
    assert r2["product_label"] == "Mouse (x25)"


def test_duplicate_removal():
    raw = _sample_dirty_df()
    cleaned, report = prepare_sales(raw)
    assert len(cleaned) == 5
    assert report["exact_duplicates_dropped"] == 1
    assert (cleaned["id"] == "10").sum() == 1


def test_derived_total_vat_and_priority():
    raw = _sample_dirty_df()
    cleaned, _report = prepare_sales(raw)

    r1 = cleaned[cleaned["id"] == "1"].iloc[0]
    assert r1["total"] == pytest.approx(10500.00)
    assert r1["total_with_vat"] == pytest.approx(10500.00 * 1.23)
    assert r1["priority"] == "high"


def test_missing_and_negative_values_handled_safely():
    raw = _sample_dirty_df()
    cleaned, _report = prepare_sales(raw)

    r17 = cleaned[cleaned["id"] == "17"].iloc[0]
    assert pd.isna(r17["price"])
    assert pd.isna(r17["total"])
    assert pd.isna(r17["priority"])

    answers = answer_management_questions(cleaned)
    assert "8" in set(answers["flagged_orders"]["id"])
    assert "17" in set(answers["flagged_orders"]["id"])


def test_on_dirty_data_csv_if_present():
    raw = pd.read_csv("dirty_data.csv", dtype=str)
    profile = profile_damage(raw)
    assert profile["shape"] == (19, 7)

    cleaned, report = prepare_sales(raw)
    assert report["initial_rows"] == 19
    assert report["final_rows"] == 18
    assert report["exact_duplicates_dropped"] == 1