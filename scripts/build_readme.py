import csv
from collections import defaultdict
from pathlib import Path

CSV_PATH = Path("catalogo.csv")
README_PATH = Path("README.md")

def get_group(title: str) -> str:
    first = title.strip()[0].upper()
    return first if first.isalpha() else "#"

def main():
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    # Ordenar alfabéticamente por película y luego por año
    rows.sort(key=lambda r: (r["pelicula"].strip().lower(), r["anio"].strip()))

    grouped = defaultdict(list)
    for row in rows:
        grouped[get_group(row["pelicula"])].append(row)

    letters = sorted(grouped.keys())

    lines = [
        "# Catálogo de Doblajes Latino (Blu-ray)",
        "",
        f"**Total de pistas:** {len(rows)}",
        "",
        "## Índice rápido",
        " · ".join(f"[{letter}](#{letter.lower()})" for letter in letters),
        "",
    ]

    for letter in letters:
        lines.append(f"## {letter}")
        lines.append("")
        lines.append("| Película | Año | Edición | Audio | FPS / Duración | Enlace |")
        lines.append("| :--- | :---: | :--- | :---: | :---: | :---: |")
        for r in grouped[letter]:
            audio = f"{r['codec']} {r['canales']}".strip()
            sync = f"{r['fps']} / {r['duracion']}".strip(" /")
            link = f"[Descargar]({r['url']})" if r["url"].strip() else "Pendiente"
            lines.append(
                f"| {r['pelicula']} | {r['anio']} | {r['edicion']} | {audio} | {sync} | {link} |"
            )
        lines.append("")

    README_PATH.write_text("\n".join(lines), encoding="utf-8")

if __name__ == "__main__":
    main()
