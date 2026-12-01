import pandas as pd
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextContainer

def parse_librus_pdf_grouped_quotes(pdf_path, output_csv_path):
    subjects_list = [
        "Administrowanie serwerowymi systemami operacyjnymi",
        "Biologia",
        "Chemia",
        "Edukacja obywatelska",
        "Edukacja zdrowotna",
        "Eksploatacja urządzeń peryferyjnych",
        "Eksploatacja Urządzeń sieciowych",
        "Fizyka",
        "Geografia",
        "Godzina wychowawcza",
        "Godzina z wychowawcą",
        "Historia",
        "Informatyka",
        "Język angielski",
        "Język angielski zawodowy",
        "Język niemiecki",
        "Język polski",
        "Matematyka",
        "Montaż i eksploatacja lokalnej sieci komputerowej",
        "Naprawa urządzeń techniki komputerowej",
        "Programowanie aplikacji internetowych",
        "Programowanie aplikacji mobilnych",
        "Programowanie obiektowe",
        "Projektowanie i administrowanie bazami danych",
        "Projektowanie oprogramowania",
        "Projektowanie stron internetowych",
        "Projektowanie w języku Python",
        "Tworzenie i testowanie aplikacji",
        "Wychowanie fizyczne"
    ]

    rows_data = []

    for page_layout in extract_pages(pdf_path):
        items = []
        for element in page_layout:
            if isinstance(element, LTTextContainer):
                y = round(page_layout.bbox[3] - element.bbox[3], 1)
                x = round(element.bbox[0], 1)
                text = element.get_text().strip().replace('\n', ' ')
                items.append((y, x, text))
        
        items.sort(key=lambda item: (item[0], item[1]))
        
        # Group items by vertical position y (within 4 points)
        lines = {}
        for y, x, text in items:
            matched_y = None
            for existing_y in lines:
                if abs(y - existing_y) <= 4:
                    matched_y = existing_y
                    break
            if matched_y is not None:
                lines[matched_y].append((x, text))
            else:
                lines[y] = [(x, text)]

        sorted_ys = sorted(lines.keys())
        
        for i, y in enumerate(sorted_ys):
            row_items = lines[y]
            row_items.sort(key=lambda item: item[0])
            
            subject = None
            for x, text in row_items:
                if x < 100 and text in subjects_list:
                    subject = text
                    break
            
            if subject:
                grades = []
                for x, text in row_items:
                    if x > 150:
                        grades.append(text)
                
                if not grades and i + 1 < len(sorted_ys):
                    next_y = sorted_ys[i + 1]
                    if next_y - y <= 15:
                        next_items = lines[next_y]
                        for nx, ntext in next_items:
                            if nx > 150 and not any(kw in ntext for kw in ["Koniec", "Okres", "Oceny"]):
                                grades.append(ntext)
                
                # Format grades as a single group enclosed in quotes e.g. "5,4,3"
                raw_text = " ".join(grades).strip()
                if raw_text and raw_text != "Brak ocen":
                    tokens = raw_text.split()
                    quoted_grades = '"' + ",".join(tokens) + '"'
                else:
                    quoted_grades = '"Brak ocen"'
                
                rows_data.append([subject, quoted_grades, "-", "Brak ocen", "-", "-", "-"])

    columns = [
        "Przedmiot",
        "Okres 1 - Oceny bieżące",
        "Okres 1 - Śr.I",
        "Okres 1 - I",
        "Okres 2 - Oceny bieżące",
        "Okres 2 - Śr.II",
        "Okres 2 - II"
    ]
    
    df = pd.DataFrame(rows_data, columns=columns)
    df.to_csv(output_csv_path, index=False, encoding="utf-8-sig")
    print(f"Successfully exported {len(df)} subjects to {output_csv_path}")

if __name__ == "__main__":
    parse_librus_pdf_grouped_quotes("LIBRUS Synergia.pdf", "librus_grades_complete.csv")