# My Learning Analytics Dashboard

Question: what does my academic performance look like, how has it changed, and which subjects may deserve more attention?

## How to run

```
pip install -r requirements.txt
python inspect_pdf.py        # Step A: look inside the Librus PDF
python conventer.py          # PDF -> grades.csv (one row per subject, all grades in one cell)
python analyse_grades.py     # clean, analyse (Tasks 1-4, alerts), save my_academic_dashboard.png
pytest                       # 8 tests
```

Files: `conventer.py` + `glyphs.npz` (reads the grade pictures), `analyse_grades.py` (analysis, `make_dashboard(df, output_path)`, `grade_alerts`), `test_analyse_grades.py`, `presentation.pptx` (2-3 minute talk, notes included), `my_academic_dashboard.png`.

## Data assumptions

- **Source:** one LibrusPro "Oceny" PDF export, period 1 only (period 2 and final grades were empty).
- **Extraction and validation:** the grades are pictures in the PDF, not text. `conventer.py` cuts each grey chip out of the rendered page and matches it to reference glyphs in `glyphs.npz` (labelled by me). I compared all 96 chips with the page by eye, subject by subject; every record matched. Subjects with no grades are left out.
- **Grade mapping:** only the digits `1`-`6` are grades (`GRADE_MAP`, value = the digit). `grade_raw` is kept unchanged. No plus/minus mapping was needed because the export shows no `4+`/`3-`.
- **Not grades (25 of 96 chips, never turned into 0):** `+` (22, standalone marks, meaning not given in the export), `bz` (no task), `np` (unprepared), `T` (unknown marker). Result: 71 numeric grades in 19 subjects.
- **Brackets:** Librus brackets such as `[1 5]` (probably a corrected grade) are dropped; both numbers count as grades.
- **Dates:** not in the export, so none were invented (`date` is empty/NaT). Because of that, chart 3 uses the order in which grades are listed (assumed oldest first). If a `date` column ever exists, `progress()` switches to monthly means.
- **Averages:** plain means of numeric grades, no weights (the export gives none per grade). They differ from Librus's weighted averages, e.g. Historia 3.67 here vs 2.60 in Librus, Język polski 3.00 vs 3.25.
- **Privacy:** `grades.pdf`, `grades.csv` and `grades_clean.csv` are git-ignored; do not upload or submit them.

## Analysis and interpretation

**Task 1 - subject overview.** Informatyka has the highest average (6.00, n=3); Język niemiecki and Język polski the lowest (3.00, n=5 each). Ten subjects average 5.00 or more, but five of those rest on only 2 grades. Only Język angielski (11 grades) and Wychowanie fizyczne (8) have enough grades for a reliable average.

**Task 2 - distribution.** Grade 5 is most frequent: 42 of 71 (59%); then 4 (11), 6 (9), 1 and 2 (4 each), 3 (1). Język angielski (one 2, three 4s, six 5s, one 6) and Wychowanie fizyczne (three 4s, five 5s) are both centred on 5, but English ranges from 2 to 6 while PE never goes below 4 or above 5.

**Task 3 - progress.** No dates, so no monthly view. By order of entry the mean goes 4.84 (1st grade, n=19), 4.89 (n=19), 4.14 (n=14), 4.20 (n=5), 3.80 (n=5); the 3-period moving average falls from 4.62 to 4.05. This is not meaningful evidence of decline: grades 4 and 5 come from only five subjects (languages, maths, PE) that also hold the 1s and 2s, so the change is partly which subjects are included, and n=5 is small.

**Task 4 - consistency.** Largest spread (std): Historia 2.31 (n=3), Język polski 2.00, Język niemiecki 1.87. Smallest: Informatyka, Programowanie aplikacji internetowych, Projektowanie i administrowanie bazami danych (std 0, every grade identical). A subject with 1-2 grades cannot be compared fairly: two equal grades give std 0 by chance, and one grade moves a 2-grade average by half a point or more. Subjects with fewer than 3 grades are therefore excluded from the box plot and spread ranking.

**Extension - grade alerts** (a flag means "look closer", not "failing"). Thresholds are my own assumptions to agree with the teacher: average below 3.5; last 2 grades at least 1.0 below the 2 before; std above 1.5 with at least 4 grades.

| Flag | Subjects |
|---|---|
| INSUFFICIENT DATA (<3 grades) | Programowanie aplikacji mobilnych, Projektowanie w języku Python, Fizyka, Geografia, Projektowanie oprogramowania |
| REVIEW AVERAGE + HIGH VARIABILITY | Język polski, Język niemiecki |
| RECENT DECLINE | Język angielski (last two grades 2 and 4, previous two 5 and 6) |

## Three observations

1. **Grade 5 dominates:** 42 of 71 grades (59%); grades 1-2 are 8 of 71 (11%).
2. **The weakest and least consistent results are in Polish and German:** both average 3.00 with stds of 2.00 and 1.87 and are flagged REVIEW AVERAGE and HIGH VARIABILITY; Historia is similar but has only 3 grades.
3. **The apparent decline by order of entry is not clear evidence:** 4.84 -> 3.80, but the later points come from few subjects and n=5.

## Limitation

Most subjects have only 2-3 grades, so averages and boxes are fragile, and without dates real progress over time cannot be measured.
