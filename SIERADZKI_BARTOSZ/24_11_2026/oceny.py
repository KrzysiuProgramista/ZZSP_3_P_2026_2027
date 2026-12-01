import csv
import re
import matplotlib.pyplot as plt
import pandas as pd


def parse_grades(text):
    """Zwraca listę ocen liczbowych 1-6; pomija bz, +, T oraz nawiasy []."""
    return [int(x) for x in re.findall(r"\d", text) if 1 <= int(x) <= 6]


def parse_librus_avg(value):
    """Zamienia średnią z Librusa (np. '4,50') na float lub None."""
    cleaned = value.strip().replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def load_grades_df(path="oceny.csv"):
    """Wczytuje oceny.csv i buduje tabelę podsumowującą dla każdego przedmiotu."""
    records = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            grades = parse_grades(row["Oceny bieżące (okres 1)"])
            if not grades:
                continue
            librus_avg = parse_librus_avg(row["Śr.I"])
            my_avg = sum(grades) / len(grades)
            records.append(
                {
                    "Przedmiot": row["Przedmiot"].strip(),
                    "Liczba ocen": len(grades),
                    "Moja średnia": my_avg,
                    "Średnia Librus": librus_avg,
                }
            )
    return pd.DataFrame(records)


def build_finding_title(df):
    """Tworzy tytuł opisujący wniosek z danych, a nie tylko nazwy kolumn."""
    if df.empty:
        return "Brak ocen liczbowych do porównania"
    top_row = df.sort_values("Moja średnia", ascending=False).iloc[0]
    return f"Najwyższą średnią ({top_row['Moja średnia']:.2f}) ma przedmiot: {top_row['Przedmiot']}"


def plot_comparison(df, output_path="srednie_porownanie.png"):
    """Rysuje czytelny wykres słupkowy porównujący średnie i zapisuje go do PNG."""
    plot_df = df.set_index("Przedmiot")[["Moja średnia", "Średnia Librus"]].dropna(how="all")
    plot_df = plot_df.sort_values("Moja średnia", ascending=True)

    fig, ax = plt.subplots(figsize=(9, 5))
    # Poziome słupki ułatwiają odczyt nazw przedmiotów; skala zaczyna się od 0.
    plot_df.plot(
        kind="barh",
        ax=ax,
        color=["#168E98", "#E09F3E"],
        edgecolor="black",
        linewidth=0.6,
    )

    # Różne wzory wypełnienia wspierają czytelność także w czerni i bieli.
    hatches = ["", "//"]
    for container, hatch in zip(ax.containers, hatches):
        for bar in container:
            bar.set_hatch(hatch)

    ax.set_xlim(0, 6)
    ax.set_title(build_finding_title(df))
    ax.set_xlabel("Średnia ocen (skala 1–6)")
    ax.set_ylabel("Przedmiot")
    ax.legend(title="Źródło średniej")

    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.show()


def main():
    df = load_grades_df()
    if df.empty:
        print("Brak przedmiotów z ocenami liczbowymi.")
        return

    print(f"{'Przedmiot':<48}{'Oceny':<8}{'Moja śr.':<10}{'Librus':<8}")
    for _, row in df.iterrows():
        librus_str = f"{row['Średnia Librus']:.2f}" if pd.notna(row["Średnia Librus"]) else "-"
        print(
            f"{row['Przedmiot']:<48}"
            f"{int(row['Liczba ocen']):<8}"
            f"{row['Moja średnia']:<10.2f}"
            f"{librus_str:<8}"
        )

    plot_comparison(df)


if __name__ == "__main__":
    main()
