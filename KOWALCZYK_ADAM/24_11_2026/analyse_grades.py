"""Read grades.csv (made by conventer.py), analyse it and save my_academic_dashboard.png."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).parent
GRADE_MAP = {"1": 1.0, "2": 2.0, "3": 3.0, "4": 4.0, "5": 5.0, "6": 6.0}
MIN_GRADES = 3  # below this a subject is too thin to compare fairly or to draw a box for
MIN_SUBJECTS = 5  # a "grade number k" point on the progress chart needs this many subjects
MIN_PERIODS_MA = 5  # 3-period moving average only when there are at least this many periods
# Alert thresholds are my assumptions - agree them with the teacher before relying on them.
REVIEW_THRESHOLD = 3.5
DECLINE_DROP, DECLINE_WINDOW = 1.0, 2  # last 2 grades vs the 2 before, drop of 1.0 or more
VARIABILITY_STD, VARIABILITY_MIN = 1.5, 4
COLOR, EDGE = "#168E98", "#1d2b33"


def parse_dates(dates):
    """Day.month.year text -> datetime; anything else becomes NaT (never dropped silently)."""
    return pd.to_datetime(dates, format="%d.%m.%Y", errors="coerce")


def load_grades(csv_path):
    """One row per grade record. grade_value is NaN for non-grade marks ('+', 'bz', ...), never 0."""
    raw = pd.read_csv(csv_path, dtype={"grades_period_1": "string"})
    raw["subject"] = raw["subject"].str.strip()
    df = (raw.assign(grade_raw=raw["grades_period_1"].str.split(","))
             .explode("grade_raw")[["subject", "grade_raw"]].dropna())  # no grades -> no subject
    df["grade_raw"] = df["grade_raw"].str.strip()
    df = df[df["grade_raw"] != ""].reset_index(drop=True)
    df["date"] = parse_dates(pd.Series(pd.NA, index=df.index, dtype="string"))  # export has no dates
    df["grade_value"] = df["grade_raw"].map(GRADE_MAP)
    return df


def numeric(df):
    """Only records that are real grades; a subject with none disappears here."""
    return df.dropna(subset=["grade_value"])


def subject_summary(num):
    return num.groupby("subject")["grade_value"].agg(
        grade_count="count", average="mean", median="median", minimum="min", maximum="max", std="std"
    ).sort_values("average", ascending=False)


def grade_counts(num):
    return num["grade_value"].value_counts().reindex(list(GRADE_MAP.values()), fill_value=0)


def progress(num):
    """Monthly mean if the export has dates, else mean by order of entry. Returns (table, x label)."""
    dated = num.dropna(subset=["date"])
    if len(dated):
        t = dated.set_index("date")["grade_value"].resample("ME").agg(["mean", "count"])
        return t.rename(columns={"count": "n"}).query("n > 0"), "Month"
    k = num.groupby("subject").cumcount() + 1  # shortcut: assumes Librus lists grades oldest first
    t = num.assign(k=k).groupby("k")["grade_value"].agg(mean="mean", n="count")
    return t[t["n"] >= MIN_SUBJECTS], "Grade number within subject (1 = first entered)"


def grade_alerts(num):
    """Flags that mean 'look more closely', not 'failing'. Needs num in entry order."""
    rows = []
    for subject, r in subject_summary(num).iterrows():
        g = num.loc[num["subject"] == subject, "grade_value"].tolist()
        flags = []
        if r["grade_count"] < MIN_GRADES:
            flags.append("INSUFFICIENT DATA")
        else:
            if r["average"] < REVIEW_THRESHOLD:
                flags.append("REVIEW AVERAGE")
            w = DECLINE_WINDOW
            if len(g) >= 2 * w and sum(g[-w:]) / w <= sum(g[-2 * w:-w]) / w - DECLINE_DROP:
                flags.append("RECENT DECLINE")
            if r["grade_count"] >= VARIABILITY_MIN and r["std"] > VARIABILITY_STD:
                flags.append("HIGH VARIABILITY")
        rows.append({"subject": subject, "grade_count": int(r["grade_count"]),
                     "average": round(r["average"], 2), "flag": ", ".join(flags) or "NO FLAG"})
    return pd.DataFrame(rows)


def make_dashboard(df, output_path):
    """Validate the input, draw the four charts and save the 2x2 dashboard as PNG."""
    missing = {"subject", "grade_raw", "grade_value"} - set(df.columns)
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    num = numeric(df)
    if num.empty:
        raise ValueError("no numeric grades to plot")
    summary, counts = subject_summary(num), grade_counts(num)
    prog, prog_xlabel = progress(num)

    fig, axes = plt.subplots(2, 2, figsize=(15, 9.5))

    ax = axes[0, 0]
    s = summary.sort_values("average")
    ax.barh([f"{n} (n={c})" for n, c in zip(s.index, s["grade_count"])], s["average"], color=COLOR, edgecolor=EDGE)
    ax.set_xlim(0, 6)
    ax.set_title(f"{s.index[-1]} has the highest and {s.index[0]} the lowest average", fontsize=10)
    ax.set_xlabel("Average grade (1-6 scale, n = number of grades)")
    ax.set_ylabel("Subject")
    ax.tick_params(axis="y", labelsize=7)

    ax = axes[0, 1]
    ax.bar(counts.index.astype(int).astype(str), counts.values, color=COLOR, edgecolor=EDGE)
    for x, v in enumerate(counts.values):
        ax.text(x, v, str(v), ha="center", va="bottom", fontsize=9)
    ax.set_title(f"Grade {int(counts.idxmax())} is the most frequent ({counts.max()} of {counts.sum()} grades)", fontsize=10)
    ax.set_xlabel("Grade")
    ax.set_ylabel("Number of grades")

    ax = axes[1, 0]
    ax.plot(prog.index, prog["mean"], marker="o", color=COLOR, markeredgecolor=EDGE, label="Average grade")
    if len(prog) >= MIN_PERIODS_MA:
        ax.plot(prog.index, prog["mean"].rolling(3).mean(), marker="s", linestyle="--", color="black",
                label="3-period moving average")
    for k, r in prog.iterrows():
        ax.annotate(f"n={int(r['n'])}", (k, r["mean"]), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=8)
    ax.set_ylim(1, 6)
    if prog_xlabel != "Month":
        ax.set_xticks(prog.index)
    ax.set_title("Average grade by month" if prog_xlabel == "Month" else "Average grade by order of entry (export has no dates)",
                 fontsize=10)
    ax.set_xlabel(prog_xlabel)
    ax.set_ylabel("Average grade (1-6 scale)")
    ax.legend(loc="lower left", fontsize=8)

    ax = axes[1, 1]
    enough = summary[summary["grade_count"] >= MIN_GRADES].sort_values("median")
    ax.boxplot([num.loc[num["subject"] == n, "grade_value"] for n in enough.index], orientation="horizontal",
               tick_labels=enough.index, medianprops={"color": "black", "linewidth": 2})
    ax.set_xlim(0.5, 6.5)
    ax.set_title(f"Spread of grades (subjects with at least {MIN_GRADES} grades)", fontsize=10)
    ax.set_xlabel("Grade (1-6 scale)")
    ax.set_ylabel("Subject")
    ax.tick_params(axis="y", labelsize=7)

    fig.suptitle("My Learning Analytics Dashboard", fontsize=16)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def main():
    df = load_grades(HERE / "grades.csv")
    print("Not counted as grades:", df.loc[df["grade_value"].isna(), "grade_raw"].value_counts().to_dict())
    num = numeric(df)
    df.to_csv(HERE / "grades_clean.csv", index=False)  # private, git-ignored
    summary = subject_summary(num)
    show = lambda t: print(t.round(2).to_string(), "\n")

    print("\n== Task 1: subject overview (highest first, then lowest first)")
    show(summary.drop(columns="std"))
    show(summary.drop(columns="std").iloc[::-1])

    print("== Task 2: grade distribution")
    counts = grade_counts(num)
    print("counts:", counts.astype(int).to_dict(), "| most frequent:", int(counts.idxmax()), "\n")
    top2 = summary.sort_values("grade_count", ascending=False).index[:2]
    print(pd.crosstab(num.loc[num["subject"].isin(top2), "subject"], num["grade_value"]).to_string(), "\n")

    print("== Task 3: progress over time")
    prog, label = progress(num)
    print(f"({label})")
    show(prog)
    print(f"first period mean {prog['mean'].iloc[0]:.2f} (n={prog['n'].iloc[0]}) -> latest {prog['mean'].iloc[-1]:.2f} (n={prog['n'].iloc[-1]})\n")

    print("== Task 4: consistency (subjects with at least", MIN_GRADES, "grades)")
    spread = summary[summary["grade_count"] >= MIN_GRADES]["std"].sort_values(ascending=False)
    print(spread.round(2).to_string(), "\n")

    print("== Extension: grade alerts")
    print(grade_alerts(num).to_string(index=False), "\n")

    make_dashboard(df, HERE / "my_academic_dashboard.png")
    print("saved my_academic_dashboard.png")


if __name__ == "__main__":
    main()
