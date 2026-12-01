# My Grades — Personal Learning Analytics Dashboard

**Question:** What does my academic performance look like, how has it changed, and which subjects may deserve more attention?

## How to run

```bash
python analyse_grades.py            # reads oceny.csv
python -m pytest test_analyse_grades.py
```

| File | What it is | Share? |
|---|---|---|
| Librus PDF (`(45) LibrusPro _ Oceny.pdf`) | original export, 01.12.2026; kept only in Downloads | **private** |
| `oceny.csv` | grades transcribed from the PDF, `;`-separated | **private** |
| `work/grades_raw.csv` | one row per mark, `grade_raw` exactly as in Librus | **private** |
| `work/grades_clean.csv` | + `grade_value`, `mark_type`, `counts_in_average` | **private** |
| `analyse_grades.py` | read → clean → validate → analyse → dashboard → alerts | yes |
| `test_analyse_grades.py` | 5 tests on synthetic data | yes |
| `output/my_academic_dashboard.png` | 2×2 dashboard | only if I'm comfortable |

## Data extraction and validation

**Inspecting the PDF.** The PDF is the Librus "Oceny" page, exported on 01.12.2026, 2 pages long. I ran pdfplumber on it as in Step A:
- `extract_tables()` finds the table, subject names and averages (`Śr.I`, `Śr.R`).
- **The grade cells come out empty**, apart from the `[ ]` brackets, because the grades are drawn as graphics, not text.
- So I used the handout's fallback: I rendered the pages as images (`page.to_image()`) and **transcribed the grades by hand** into `oceny.csv`.

**The old CSV was out of date.** Comparing with the PDF showed that the earlier `oceny.csv` was missing new grades. I kept it as a private backup (`oceny_2026-11-24_old.csv`) and corrected the data:

| Record checked against the PDF | Old CSV | PDF | Result |
|---|---|---|---|
| Chemia | `…+ + 4` | `…+ + 4 5` | added a 5 |
| Fizyka | `5 5` | `5 5 5 4` | added 5, 4 |
| Geografia | `4 5` | `4 5 2` | added a 2 |
| Język niemiecki | `[2 4 ]2 [1 5 ]` | `2 [2 4 ][1 5 ]3` | wrong order fixed, added a 3; predicted mid-year grade (I) = 1 |
| Prog. aplikacji internetowych | `2 3 5` | `2 3 5 5 2` | added 5, 2 |
| Historia | `4 4 4`, I = – | `4 4 4`, I = 4 | mid-year grade 4 added |
| Informatyka, Język polski, Matematyka, Edukacja obywatelska | — | — | grades match ✔ |

The other 6 subjects also match the PDF. The only differences there are extra `+` marks, which aren't grades.

**Checking against the Librus averages.** After the correction, 9 of 19 subjects match `Śr.I` exactly when computed as a simple mean, e.g. Chemia 4.75, Fizyka 4.75 and PAI 3.40. The rest differ by up to ±0.30 because Librus uses **grade weights**, and the export doesn't include them.

Each record is turned into **one row per mark**, with the original text kept in `grade_raw`.

## Assumptions

**How marks become numbers**

| Mark | Meaning | `grade_value` |
|---|---|---|
| `1`–`6` | grade | 1.0–6.0 |
| `+` | plus (activity) | empty, **not 0** |
| `T` | diagnostic test (formative) | empty, **not 0** |
| `bz` | missing work | empty, **not 0** |
| `[a b]` | corrected grade: `a` = original, `b` = retake | both kept, **only `b` counts** |

The bracket rule was checked against Librus. Język niemiecki `2 [2 4 ][1 5 ]3` gives (2 + 4 + 5 + 3) / 4 = **3.50**, exactly the Librus average. If every grade had counted, it would be 2.83.

There were no grades like `4+` or `3-` in the export, so no plus/minus mapping was needed.

**Missing data**
- Marks that aren't grades stay in the dataset but don't count in averages. There were 23 `+`, 2 `bz` and 1 `T`, out of 101 marks. 71 grades count.
- The mid-year grades (Historia I = 4, Język niemiecki (I) = 1) are recorded in `oceny.csv`, but they aren't counted with the current grades.
- The `Zachowanie` (behaviour) and `Średnia` (overall average) rows are skipped.
- `category`, `description` and `weight` are empty because the export doesn't contain them.

**Dates:** none of the 101 marks has a date. The only date in the PDF is for the Chemia diagnostic test `T` (2026-09-08), which is a formative mark, not a grade. So I didn't build a "progress over time" chart and didn't invent dates. Chart 3 shows **original grade → retake grade** instead, which is the only before/after information in the data. The RECENT DECLINE alert is also not checked.

## Dashboard

1. **Average by subject:** horizontal bars, sorted, with *n* on each bar. Light bars mean fewer than 3 grades.
2. **Grade frequency:** bars for grades 1–6, in order.
3. **Corrections:** a dot plot of each original grade and its retake.
4. **Consistency:** box plots, only for subjects with at least 4 grades.

## Three findings

1. **Most results are 4s and 5s:** 48 of 71 grades (68%) are a 4 or a 5, and 5 is the most frequent grade (25 times). Only 10 grades (14%) are a 1 or a 2.
2. **Matematyka needs the most attention.** It has the lowest average (2.80, n=5) and the widest spread (std 1.79, grades from 1 to 5). It's the only subject flagged REVIEW AVERAGE. The 5 in it shows I can do well there, but the results aren't consistent. Programowanie aplikacji internetowych is also flagged HIGH VARIABILITY (std 1.52: grades 2, 3, 5, 5, 2).
3. **Retakes worked:** all 4 corrected grades went up, by +2 to +4 (e.g. Język niemiecki 1 → 5). This is the clearest sign of improvement in the data.

## Limitations

- **Too few grades for most subjects:** 3 subjects have only 2 grades and 7 have 3. Their averages can change a lot with one new grade (e.g. one 2 lowered Geografia from 4.50 to 3.67), so comparing them with Język angielski (8 grades) isn't fair.
- **Hand-transcribed data:** the PDF has the grades as images, so they were copied by hand and a typo is possible. The check against the Librus averages reduces this risk.
- **Unweighted averages:** they differ from the official Librus averages by up to ±0.30.
- **One term, no dates:** we can't say whether results are getting better or worse over time.

## Grade alerts (extension)

| Rule | Flag |
|---|---|
| Fewer than 3 grades | INSUFFICIENT DATA |
| Average below 3.0 | REVIEW AVERAGE |
| Std above 1.5, with at least 4 grades | HIGH VARIABILITY |
| Latest period lower than the one before | RECENT DECLINE (not checked: no dates) |

A flag means "look more closely". It doesn't mean failing, and it isn't a prediction.
