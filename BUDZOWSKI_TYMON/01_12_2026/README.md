# Insurance charges: final Pandas analysis project (Q1–Q9)

**Question:** What patterns explain medical insurance charges in `insurance.csv`, and what can
this data *not* tell us?

The answers to Q1–Q9 (finding, evidence, qualification and chart for each) are in
**[FINDINGS.md](FINDINGS.md)**.

## How to run

Tested with Python 3.14, pandas 3.1.1 and matplotlib 3.11.2.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python analysis.py
```

One run loads the raw CSV, audits it, cleans a working copy, answers Q1–Q9, saves all charts
to `charts/` and rewrites `FINDINGS.md`. Every number in `FINDINGS.md` comes from the code,
so if the data changes, re-run the script and the text updates too. The audit output
(`head()`, `info()`, `describe()`, missing values, duplicates, group tables) is printed to the terminal.

## Files

| File | What it is |
|---|---|
| `insurance.csv` | Source dataset (never modified; loaded into `raw`, cleaned into `clean`) |
| `analysis.py` | The full analysis, one block per question, marked `# Q1 - …` to `# Q9 - …` |
| `FINDINGS.md` | Generated report: Q1–Q9 answers with tables and charts |
| `charts/` | Generated PNG charts, named after the question (`q3_smokers_vs_non_smokers.png`, …) |
| `requirements.txt` | Pinned dependencies (pandas, matplotlib, numpy) |

## Defence notes

- **Trace a number:** each question's numbers are computed in its `# Qn` block in `analysis.py`
  and written into FINDINGS.md by the `section(...)` call at the end of that block.
- **Cleaning:** the only change is dropping one exact duplicate row. All checks and the
  reasoning are in the Q1 table.
- **What if outliers were removed?** Q2 computes it: the mean drops a lot, the median barely
  moves, and most of the removed records are smokers, so removing them would hide the main finding.
- **Why η² in Q8?** It puts categorical columns on the same "share of variation explained" scale
  as r² for numeric columns, so `smoker` and `age` can be compared fairly.
- **Units:** the dataset does not state the currency; charges are assumed to be US dollars per year.
