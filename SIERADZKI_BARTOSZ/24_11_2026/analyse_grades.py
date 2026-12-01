"""
My Grades - Personal Learning Analytics Dashboard
=================================================
Workflow: read the Librus export -> one row per grade -> clean & validate
-> analyse with pandas -> 2x2 dashboard -> grade alerts.

Run:   python analyse_grades.py [path/to/oceny.csv]
Input: oceny.csv  (the Librus "Oceny" table, ';'-separated)   - PRIVATE
Output:
    work/grades_raw.csv           one row per mark, grade_raw kept as-is - PRIVATE
    work/grades_clean.csv         + grade_value, counts_in_average     - PRIVATE
    output/my_academic_dashboard.png

How the Librus notation is interpreted (see README.md):
    1-6   numeric grade
    +     plus (activity mark)          -> not a grade, NOT zero
    T     diagnostic test (formative)   -> not a grade, NOT zero
    bz    "brak zadania" (missing work) -> not a grade, NOT zero
    [a b] a correction: a = original grade, b = retake grade.
          Only the retake (last mark in the bracket) counts in the average.
          Checked against Librus: Język niemiecki "[2 4 ]2 [1 5 ]" ->
          (4 + 2 + 5) / 3 = 3.67, exactly the Librus average.
"""
from __future__ import annotations

import re
import sys
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

GRADE_MAP = {"1": 1.0, "2": 2.0, "3": 3.0, "4": 4.0, "5": 5.0, "6": 6.0}
NON_GRADE_MARKS = {"+": "plus", "-": "minus", "T": "diagnostic test",
                   "bz": "missing work", "np": "unprepared", "nb": "absent"}
GRADE_COLUMN = "Oceny bieżące (okres 1)"
LIBRUS_AVG_COLUMN = "Śr.I"
SKIP_ROWS = {"Zachowanie", "Średnia"}   # behaviour + overall-average rows

MIN_GRADES = 3            # fewer than this -> INSUFFICIENT DATA
MIN_FOR_BOXPLOT = 4       # a box plot of 2-3 values is not meaningful
REVIEW_THRESHOLD = 3.0    # agreed threshold for REVIEW AVERAGE
VARIABILITY_THRESHOLD = 1.5   # standard deviation for HIGH VARIABILITY

COLOR = "#168E98"
COLOR_LIGHT = "#A7D3D7"
COLOR_ACCENT = "#E09F3E"


# ----------------------------------------------------------------------
# STEP A/B - from the Librus table to one row per mark
# ----------------------------------------------------------------------
def tokenize(cell: str) -> list[tuple[str, str]]:
    """Split one Librus grade cell into (mark, role) pairs.

    role is "" for an ordinary mark, "original" for a mark that was later
    corrected and "retake" for the correction (last mark inside [ ... ]).
    """
    out: list[tuple[str, str]] = []
    bracket: list[str] | None = None
    for tok in re.findall(r"\[|\]|[^\s\[\]]+", cell or ""):
        if tok == "[":
            bracket = []
        elif tok == "]":
            if bracket:
                out += [(t, "original") for t in bracket[:-1]]
                out.append((bracket[-1], "retake"))
            bracket = None
        elif bracket is not None:
            bracket.append(tok)
        else:
            out.append((tok, ""))
    return out


def build_raw(export: pd.DataFrame) -> pd.DataFrame:
    """One row per mark. Columns follow the project template; fields the
    export does not provide (date, category, description, weight) stay empty."""
    rows = []
    for _, r in export.iterrows():
        subject = str(r["Przedmiot"]).strip()
        if subject in SKIP_ROWS:
            continue
        for pos, (mark, role) in enumerate(tokenize(r[GRADE_COLUMN]), start=1):
            rows.append({"subject": subject, "grade_raw": mark, "date": "",
                         "category": "", "description": "", "weight": "",
                         "position": pos, "correction_role": role})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------
# STEP C - clean & validate
# ----------------------------------------------------------------------
def clean(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["subject"] = df["subject"].astype("string").str.strip()
    df["grade_raw"] = df["grade_raw"].astype("string").str.strip()
    df["date"] = pd.to_datetime(df["date"].replace("", pd.NA),
                                format="%d.%m.%Y", errors="coerce")
    df["correction_role"] = df["correction_role"].fillna("").astype(str)
    # Unknown symbols become NaN, never 0.
    df["grade_value"] = df["grade_raw"].map(GRADE_MAP).astype("float")
    df["mark_type"] = df["grade_raw"].map(
        lambda g: "grade" if g in GRADE_MAP else NON_GRADE_MARKS.get(g, "unknown"))
    df["counts_in_average"] = df["grade_value"].notna() & (df["correction_role"] != "original")
    return df


def validate(df: pd.DataFrame, export: pd.DataFrame) -> pd.DataFrame:
    """Print data checks and compare our simple mean with the Librus average."""
    print("dtypes:\n", df.dtypes, "\n")
    print("Missing values:\n", df.isna().sum(), "\n")
    print("Marks that are not grades (kept, but not converted to numbers):")
    print(df.loc[df["grade_value"].isna(), "grade_raw"].value_counts(), "\n")
    unknown = df.loc[df["mark_type"] == "unknown", "grade_raw"].unique()
    if len(unknown):
        print("WARNING - unrecognised symbols:", list(unknown))
    print(f"Dates available: {df['date'].notna().sum()} of {len(df)} marks\n")

    librus = (export.assign(subject=export["Przedmiot"].str.strip())
              .set_index("subject")[LIBRUS_AVG_COLUMN]
              .pipe(pd.to_numeric, errors="coerce"))
    mine = counted(df).groupby("subject")["grade_value"].mean()
    check = pd.DataFrame({"my_mean": mine, "librus_avg": librus}).dropna()
    check["difference"] = (check["my_mean"] - check["librus_avg"]).round(2)
    print("My unweighted mean vs Librus (weighted) average:")
    print(check.round(2).to_string(), "\n")
    return check


def counted(df: pd.DataFrame) -> pd.DataFrame:
    """Only the grades that count towards the average."""
    return df[df["counts_in_average"]]


# ----------------------------------------------------------------------
# STEP D - analysis
# ----------------------------------------------------------------------
def subject_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (counted(df).groupby("subject")["grade_value"]
            .agg(grade_count="count", average="mean", median="median",
                 minimum="min", maximum="max", std="std")
            .sort_values("average", ascending=False))


def grade_distribution(df: pd.DataFrame) -> pd.Series:
    return (counted(df)["grade_value"].value_counts()
            .reindex([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], fill_value=0))


def most_frequent(dist: pd.Series) -> list[int]:
    """All grades sharing the highest count (ties are reported, not hidden)."""
    return [int(g) for g in dist[dist == dist.max()].index]


def corrections(df: pd.DataFrame) -> pd.DataFrame:
    """Original grade vs retake grade, for every [a b] pair with two numbers.
    This is the only 'before -> after' information the export contains."""
    rows = []
    for subject, g in df.groupby("subject", sort=False):
        g = g.sort_values("position")
        pending = None
        for _, r in g.iterrows():
            if r["correction_role"] == "original":
                pending = r["grade_value"]
            elif r["correction_role"] == "retake":
                if pd.notna(pending) and pd.notna(r["grade_value"]):
                    rows.append({"subject": subject, "original": pending,
                                 "retake": r["grade_value"]})
                pending = None
    out = pd.DataFrame(rows, columns=["subject", "original", "retake"])
    out["change"] = out["retake"] - out["original"]
    return out


def grade_alerts(summary: pd.DataFrame, has_dates: bool = False) -> pd.DataFrame:
    """EXTENSION - review flags. A flag means 'look more closely',
    not a prediction or an official grade."""
    def flags(row) -> str:
        if row["grade_count"] < MIN_GRADES:
            return "INSUFFICIENT DATA"
        out = []
        if row["average"] < REVIEW_THRESHOLD:
            out.append("REVIEW AVERAGE")
        if row["grade_count"] >= MIN_FOR_BOXPLOT and row["std"] > VARIABILITY_THRESHOLD:
            out.append("HIGH VARIABILITY")
        # RECENT DECLINE needs reliable dates; without them it is not checked.
        return ", ".join(out) or "NO FLAG"

    result = summary[["grade_count", "average", "std"]].copy()
    result["status"] = summary.apply(flags, axis=1)
    if not has_dates:
        result["recent_decline"] = "not checked (no dates)"
    return result


# ----------------------------------------------------------------------
# STEP E/F - charts and the 2x2 dashboard
# ----------------------------------------------------------------------
def plot_averages(ax, summary: pd.DataFrame) -> None:
    s = summary.sort_values("average")
    colors = [COLOR if n >= MIN_GRADES else COLOR_LIGHT for n in s["grade_count"]]
    labels = [textwrap.fill(name, 32) for name in s.index]   # wrap long names
    ax.barh(labels, s["average"], color=colors, edgecolor="black", linewidth=0.4)
    for y, (avg, n) in enumerate(zip(s["average"], s["grade_count"])):
        ax.text(avg + 0.05, y, f"{avg:.2f}  (n={n})", va="center", fontsize=7.5)
    ax.set_xlim(0, 6.9)
    ax.set_xticks(range(0, 7))
    top, low = s.index[-1], s.index[0]
    ax.set_title(f"1. Highest average: {top} ({s['average'].iloc[-1]:.2f}); "
                 f"lowest: {low} ({s['average'].iloc[0]:.2f})", fontsize=10, loc="left")
    ax.set_xlabel("Unweighted average grade (1–6 scale)   ·   light bars: fewer than "
                  f"{MIN_GRADES} grades")
    ax.tick_params(axis="y", labelsize=7.5)


def plot_distribution(ax, dist: pd.Series) -> None:
    labels = [str(int(g)) for g in dist.index]
    bars = ax.bar(labels, dist.values, color=COLOR, edgecolor="black", linewidth=0.4)
    ax.bar_label(bars, padding=2, fontsize=9)
    ax.set_ylim(0, dist.max() * 1.15)
    top = most_frequent(dist)
    share = dist.max() * len(top) / dist.sum()
    label = " and ".join(str(g) for g in top)
    ax.set_title(f"2. Most frequent grade{'s' if len(top) > 1 else ''}: {label} "
                 f"({dist.max()} each, together {share:.0%} of {dist.sum()} grades)"
                 if len(top) > 1 else
                 f"2. Most frequent grade: {label} ({dist.max()} of {dist.sum()} "
                 f"grades, {share:.0%})", fontsize=10, loc="left")
    ax.set_xlabel("Grade")
    ax.set_ylabel("Number of grades")


def plot_corrections(ax, corr: pd.DataFrame) -> None:
    """Replaces 'progress over time': the export has no dates, so we show the
    only before/after evidence available - original grade vs retake."""
    if corr.empty:
        ax.text(0.5, 0.5, "No dated grades and no corrections in the export",
                ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        return
    corr = corr.reset_index(drop=True)
    labels = [f"{s} (#{i + 1})" if (corr["subject"] == s).sum() > 1 else s
              for i, s in enumerate(corr["subject"])]
    y = range(len(corr))
    for i, r in corr.iterrows():
        ax.annotate("", xy=(r["retake"], i), xytext=(r["original"], i),
                    arrowprops=dict(arrowstyle="->", color="black", lw=1.2))
    ax.scatter(corr["original"], y, s=70, color="white", edgecolor="black",
               zorder=3, label="Original grade")
    ax.scatter(corr["retake"], y, s=70, color=COLOR, edgecolor="black",
               zorder=3, label="Retake grade")
    ax.set_yticks(list(y), labels, fontsize=8)
    ax.set_xlim(0.5, 6.5)
    ax.set_xticks(range(1, 7))
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=0.3)
    ax.set_title(f"3. Every retake improved the grade "
                 f"(+{corr['change'].min():.0f} to +{corr['change'].max():.0f})",
                 fontsize=10, loc="left")
    ax.set_xlabel("Grade (1–6)   ·   replaces the time chart: the export has no dates")
    ax.legend(loc="lower right", fontsize=8)


def plot_consistency(ax, df: pd.DataFrame, summary: pd.DataFrame) -> None:
    enough = summary[summary["grade_count"] >= MIN_FOR_BOXPLOT].sort_values("std")
    data = [counted(df).loc[counted(df)["subject"] == s, "grade_value"].values
            for s in enough.index]
    labels = [f"{s} (n={n})" for s, n in zip(enough.index, enough["grade_count"])]
    ax.boxplot(data, tick_labels=labels, orientation="horizontal", widths=0.5,
               patch_artist=True, boxprops=dict(facecolor=COLOR_LIGHT),
               medianprops=dict(color="black", linewidth=2))
    ax.set_xlim(0.5, 6.5)
    ax.set_xticks(range(1, 7))
    ax.grid(axis="x", alpha=0.3)
    ax.tick_params(axis="y", labelsize=8)
    widest = enough.index[-1]
    ax.set_title(f"4. Widest spread: {widest} (std {enough['std'].iloc[-1]:.2f}); "
                 f"only subjects with ≥{MIN_FOR_BOXPLOT} grades", fontsize=10, loc="left")
    ax.set_xlabel("Grade (1–6)")


def make_dashboard(df: pd.DataFrame, output_path: str | Path) -> Path:
    """Validate the input, create all four charts and save the PNG."""
    required = {"subject", "grade_raw", "grade_value", "counts_in_average",
                "correction_role", "position"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    if counted(df).empty:
        raise ValueError("no numeric grades to plot")

    summary = subject_summary(df)
    fig, axes = plt.subplots(2, 2, figsize=(16, 11))
    plot_averages(axes[0, 0], summary)
    plot_distribution(axes[0, 1], grade_distribution(df))
    plot_corrections(axes[1, 0], corrections(df))
    plot_consistency(axes[1, 1], df, summary)
    fig.suptitle("My Learning Analytics Dashboard — term 1", fontsize=16,
                 fontweight="bold")
    fig.text(0.5, 0.005, "Source: Librus grade export (term 1). Averages are unweighted "
             "because the export has no grade weights; marks +, T and bz are not grades "
             "and are excluded (not counted as 0).", ha="center", fontsize=8.5)
    fig.tight_layout(rect=[0, 0.02, 1, 0.96])
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


# ----------------------------------------------------------------------
def main(path: str = "oceny.csv") -> None:
    export = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    Path("work").mkdir(exist_ok=True)

    raw = build_raw(export)
    raw.to_csv("work/grades_raw.csv", index=False)
    df = clean(raw)
    df.to_csv("work/grades_clean.csv", index=False)
    print(f"{len(df)} marks read, {df['counts_in_average'].sum()} grades count "
          "towards averages\n")

    validate(df, export)

    summary = subject_summary(df)
    print("Task 1 - subject overview:\n", summary.round(2).to_string(), "\n")
    dist = grade_distribution(df)
    print("Task 2 - grade distribution:\n", dist.to_string(),
          f"\nMost frequent grade(s): {most_frequent(dist)}\n")
    print("Task 3 - corrections (no dates in the export):\n",
          corrections(df).to_string(index=False), "\n")
    print("Task 4 - consistency (std, subjects with "
          f"≥{MIN_FOR_BOXPLOT} grades):\n",
          summary.loc[summary["grade_count"] >= MIN_FOR_BOXPLOT, "std"]
          .sort_values().round(2).to_string(), "\n")
    print("Extension - grade alerts:\n",
          grade_alerts(summary, has_dates=df["date"].notna().any())
          .round(2).to_string(), "\n")

    out = make_dashboard(df, "output/my_academic_dashboard.png")
    print("Dashboard saved:", out)


if __name__ == "__main__":
    main(*sys.argv[1:2])
