"""Step A: look inside the Librus PDF (pages, selectable text, tables, embedded images)."""
import sys
from pathlib import Path

import pdfplumber

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
pdfs = sorted(folder.glob("*.pdf"))
if len(pdfs) != 1:
    sys.exit(f"Expected exactly one .pdf in {folder}, found {len(pdfs)}")

with pdfplumber.open(pdfs[0]) as pdf:
    print("Pages:", len(pdf.pages))
    for page_number, page in enumerate(pdf.pages, start=1):
        print(f"\n--- PAGE {page_number} ---")
        print(page.extract_text() or "No selectable text found")
        tables = page.extract_tables()
        print("Tables found:", len(tables), "| images (grades are drawn as images):", len(page.images))
        for table in tables:
            for row in table:
                print(row)
