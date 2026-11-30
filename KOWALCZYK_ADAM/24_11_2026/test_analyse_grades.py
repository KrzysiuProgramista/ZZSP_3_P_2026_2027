import pandas as pd
import pytest

import analyse_grades as ag


def make_csv(tmp_path, rows):
    p = tmp_path / "grades.csv"
    pd.DataFrame(rows, columns=["subject", "grades_period_1"]).to_csv(p, index=False)
    return p


def test_grade_mapping_keeps_non_grades_out_of_zero(tmp_path):
    df = ag.load_grades(make_csv(tmp_path, [["Math", "5,+,bz,np,T,3"]]))
    assert df["grade_raw"].tolist() == ["5", "+", "bz", "np", "T", "3"]
    assert df["grade_value"].tolist()[0] == 5.0 and df["grade_value"].tolist()[-1] == 3.0
    assert df["grade_value"].isna().sum() == 4  # unknown is NaN, never 0
    assert (ag.numeric(df)["grade_value"] > 0).all()


def test_missing_values_subject_without_grades_is_dropped(tmp_path):
    df = ag.load_grades(make_csv(tmp_path, [["Math", "4,5"], ["Art", None], ["PE", "+,+"]]))
    assert set(df["subject"]) == {"Math", "PE"}  # Art has no grades at all
    assert set(ag.numeric(df)["subject"]) == {"Math"}  # PE only has '+' marks, so no numeric grades


def test_date_parsing_invalid_becomes_nat():
    d = ag.parse_dates(pd.Series(["18.11.2026", "2026-11-18", None]))
    assert d.iloc[0] == pd.Timestamp(2026, 11, 18)
    assert d.iloc[1:].isna().all()


def test_loaded_export_has_no_invented_dates(tmp_path):
    assert ag.load_grades(make_csv(tmp_path, [["Math", "4,5"]]))["date"].isna().all()


def test_progress_uses_months_when_dates_exist():
    df = pd.DataFrame({"subject": ["M"] * 3, "grade_raw": ["4", "5", "3"], "grade_value": [4.0, 5.0, 3.0],
                       "date": ag.parse_dates(pd.Series(["05.10.2026", "21.10.2026", "03.11.2026"]))})
    t, label = ag.progress(df)
    assert label == "Month" and t["mean"].tolist() == [4.5, 3.0]


def test_subject_with_too_few_grades_is_flagged(tmp_path):
    df = ag.load_grades(make_csv(tmp_path, [["Few", "1,2"], ["Many", "5,5,5"], ["Weak", "2,3,2"]]))
    flags = ag.grade_alerts(ag.numeric(df)).set_index("subject")["flag"]
    assert flags["Few"] == "INSUFFICIENT DATA"  # low average but only 2 grades: no other flag
    assert flags["Many"] == "NO FLAG" and flags["Weak"] == "REVIEW AVERAGE"


def test_recent_decline_and_variability(tmp_path):
    df = ag.load_grades(make_csv(tmp_path, [["Drop", "5,5,3,3"], ["Wild", "1,6,1,6,6"]]))
    flags = ag.grade_alerts(ag.numeric(df)).set_index("subject")["flag"]
    assert "RECENT DECLINE" in flags["Drop"] and "HIGH VARIABILITY" in flags["Wild"]


def test_make_dashboard_validates_and_saves(tmp_path):
    with pytest.raises(ValueError):
        ag.make_dashboard(pd.DataFrame({"subject": []}), tmp_path / "x.png")
    empty = ag.load_grades(make_csv(tmp_path, [["PE", "+,+"]]))
    with pytest.raises(ValueError):
        ag.make_dashboard(empty, tmp_path / "x.png")
    ok = ag.load_grades(make_csv(tmp_path, [["A", "5,4,5"], ["B", "3,4,2,5,4,3"]]))
    out = tmp_path / "d.png"
    ag.make_dashboard(ok, out)
    assert out.stat().st_size > 10_000
