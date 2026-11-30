"""Find the LibrusPro grades PDF in this folder and convert it to grades.csv.

Usage: python conventer.py [folder]   (default: the folder of this script)

The PDF stores the individual grades as small pictures (grey chips), not as text, so they are
cut out of the rendered page and matched against the reference glyphs in glyphs.npz.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pdfplumber
from PIL import Image

HERE = Path(__file__).parent
GLYPHS = HERE / "glyphs.npz"
DPI = 200
LINE_PT = 12.5  # chips are 13pt high and wrapped lines overlap by ~0.5pt
MAX_DIST = 6.0  # shortcut: tuned by eye on one export, raise if good grades come out as '?'

NUM = re.compile(r"^\d+(\.\d+)?$")
clean = lambda s: re.sub(r"\s+", " ", (s or "").replace("[ ]", "")).strip()
avg = lambda s: float(s) if NUM.match(clean(s)) else None  # "-" or empty -> missing


def spans(mask, min_len):
    """(start, end) of each run of True in a 1-D mask, longer than min_len."""
    out, start = [], None
    for k, v in enumerate(list(mask) + [False]):
        if v and start is None:
            start = k
        elif not v and start is not None:
            if k - start >= min_len:
                out.append((start, k))
            start = None
    return out


def chips(page, cell):
    """Grey grade chips in a table cell, in reading order, as 2-D uint8 arrays."""
    box = (cell[0] + 2, cell[1] + 2, cell[2] - 2, cell[3] - 2)  # skip the black cell border
    im = np.asarray(page.crop(box).to_image(resolution=DPI).original.convert("L"))
    rows = np.where((im < 215).sum(1) > 2)[0]
    if rows.size == 0:
        return []
    top, bottom = rows.min(), rows.max() + 1
    n_lines = max(1, round((bottom - top) / (LINE_PT * DPI / 72)))
    step = (bottom - top) / n_lines
    out = []
    for n in range(n_lines):
        y0, y1 = round(top + n * step) + 2, round(top + (n + 1) * step) - 2
        strip = im[y0:y1]
        grey = ((strip > 110) & (strip < 200)).sum(0) > 0.15 * strip.shape[0]  # chip background
        out += [strip[:, a:b] for a, b in spans(grey, min_len=8)]  # thin brackets are not chips
    return out


def features(chip):
    ys, xs = np.where(chip < 90)  # the glyph is black on the grey chip
    if ys.size == 0:
        return np.zeros(12 * 16 + 1)
    g = Image.fromarray(chip[ys.min():ys.max() + 1, xs.min():xs.max() + 1]).resize((12, 16))
    ratio = (xs.max() - xs.min() + 1) / (ys.max() - ys.min() + 1)
    return np.append((255 - np.asarray(g, float)) / 255 * 3, ratio * 3)


def read_grades(page, cell, templates, labels):
    out = []
    for c in chips(page, cell):
        d = np.linalg.norm(templates - features(c), axis=1)
        out.append(str(labels[d.argmin()]) if d.min() < MAX_DIST else "?")
    return out


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    pdfs = sorted(folder.glob("*.pdf"))
    if len(pdfs) != 1:
        sys.exit(f"Expected exactly one .pdf in {folder}, found {len(pdfs)}: {[p.name for p in pdfs]}")
    ref = np.load(GLYPHS)
    templates, labels = ref["features"], ref["labels"]

    rows = []
    with pdfplumber.open(pdfs[0]) as pdf:
        for page in pdf.pages:
            for table in page.find_tables():
                data = table.extract()
                if len(data[0]) != 10:  # subject tables: subject, grades I, Sr.I, I, grades II, Sr.II, II, Sr.R, (merged), R
                    continue
                for r, row in zip(data, table.rows):
                    subject = clean(r[0])
                    if subject and subject not in ("Przedmiot", "Zachowanie", "Średnia") \
                            and not subject.startswith("Tymczasowa") \
                            and (avg(r[2]) is not None or avg(r[7]) is not None):
                        grades = read_grades(page, row.cells[1], templates, labels)
                        if not grades:  # no grades -> do not include the subject
                            continue
                        rows.append({
                            "subject": subject,
                            "grades_period_1": ",".join(grades),
                            "avg_period_1": avg(r[2]),
                            "avg_period_2": avg(r[5]),
                            "avg_year": avg(r[7]),
                        })

    if not rows:
        sys.exit(f"No grade rows found in {pdfs[0].name} - is it a LibrusPro 'Oceny' export?")

    out = folder / "grades.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    unknown = sum(r["grades_period_1"].split(",").count("?") for r in rows)
    print(f"{pdfs[0].name} -> {out.name}: {len(rows)} subjects" + (f", {unknown} unreadable grades marked '?'" if unknown else ""))


if __name__ == "__main__":
    main()
