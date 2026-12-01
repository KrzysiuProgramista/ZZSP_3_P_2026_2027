"""Tests for analyse_grades.py - run with:  python -m pytest test_analyse_grades.py
Uses small synthetic data only (no real grades)."""
import pandas as pd

from analyse_grades import (build_raw, clean, corrections, grade_alerts,
                            subject_summary, tokenize)


def make_df(rows):
    export = pd.DataFrame(rows, columns=["Przedmiot", "Oceny bieżące (okres 1)"])
    return clean(build_raw(export))


def test_grade_mapping_numbers_and_corrections():
    # [2 4] = original 2 corrected to 4: only the 4 counts
    df = make_df([("Maths", "[2 4 ]2 [1 5 ]")])
    assert df["grade_value"].tolist() == [2.0, 4.0, 2.0, 1.0, 5.0]
    assert df.loc[df["counts_in_average"], "grade_value"].tolist() == [4.0, 2.0, 5.0]
    assert round(subject_summary(df).loc["Maths", "average"], 2) == 3.67
    assert corrections(df)["change"].tolist() == [2.0, 4.0]


def test_non_grade_marks_are_missing_not_zero():
    df = make_df([("PE", "+ 4 bz T + 5")])
    assert df["grade_value"].isna().sum() == 4
    assert (df["grade_value"] == 0).sum() == 0
    assert subject_summary(df).loc["PE", "average"] == 4.5
    assert set(df.loc[df["grade_value"].isna(), "mark_type"]) == {
        "plus", "missing work", "diagnostic test"}


def test_date_parsing_missing_dates_become_nat():
    raw = pd.DataFrame({"subject": [" Maths ", "Maths"], "grade_raw": ["4", "5"],
                        "date": ["05.10.2026", ""], "position": [1, 2],
                        "correction_role": ["", ""]})
    df = clean(raw)
    assert df["subject"].tolist() == ["Maths", "Maths"]
    assert df["date"].iloc[0] == pd.Timestamp(2026, 10, 5)
    assert pd.isna(df["date"].iloc[1])


def test_subject_with_too_few_grades_is_flagged():
    df = make_df([("Physics", "5 5"), ("Maths", "1 6 1 6"), ("History", "4 4 4")])
    alerts = grade_alerts(subject_summary(df))
    assert alerts.loc["Physics", "status"] == "INSUFFICIENT DATA"
    assert "HIGH VARIABILITY" in alerts.loc["Maths", "status"]
    assert alerts.loc["History", "status"] == "NO FLAG"


def test_empty_cell_gives_no_rows():
    assert tokenize("") == [] and tokenize(None) == []
