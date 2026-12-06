import csv
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

CSV_PATH = Path("catalogo.csv")
README_PATH = Path("README.md")


def get_group(title: str) -> str:
    clean = title.strip()
    if not clean:
        return "#"
    normalized = unicodedata.normalize("NFD", clean[0].upper())
    base_char = "".join(c for c in normalized if unicodedata.category(c) != "Mn")
    return base_char if base_char.isalpha() else "#"


def get_anchor(group: str) -> str:
    return "grupo-num" if group == "#" else f"grupo-{group.lower()}"


def escape_md(text: str) -> str:
    return text.strip().replace("|", "\\|")


def main():
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if any(v.strip() for v in r.values())]

    rows.sort(key=lambda r: (r["pelicula"].strip().lower(), r["anio"].strip()))

    grouped = defaultdict(list)
    for row in rows:
        grouped[get_group(row["pelicula"])].append(row)

    letters = sorted(grouped.keys(), key=lambda x: (x == "#", x))
    total = len(rows)
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    nav_links = " ".join(
        f'[<kbd> {letter} </kbd>](#{get_anchor(letter)})'
        for letter in letters
    )

    lines = [
        '<a id="top"></a>',
        "",
        '<div align="center">',
        "",
        "# Catálogo de Doblajes Latino",
        "",
        "<sub>Archivo personal de pistas de audio en Español Latino (es-419)</sub>",
        "",
        f"![Pistas](https://img.shields.io/badge/Pistas-{total}-1f2937?style=flat-square&labelColor=111827) "
        f"![Idioma](https://img.shields.io/badge/Idioma-es--419-1f2937?style=flat-square&labelColor=111827) "
        f"![Actualizado](https://img.shields.io/badge/Actualizado-{updated.replace('-', '--')}-1f2937?style=flat-square&labelColor=111827)",
        "",
        nav_links,
        "",
        "</div>",
        "",
        "---",
        "",
    ]

    for letter in letters:
        items = grouped[letter]
        anchor = get_anchor(letter)
        etiqueta = "pista" if len(items) == 1 else "pistas"

        lines.append(f'<a id="{anchor}"></a>')
        lines.append("")
        lines.append(f"## {letter}")
        lines.append("")
        lines.append("| Película | Año | Edición | Audio | Sync | Archivo |")
        lines.append("| :--- | :---: | :--- | :---: | :---: | :---: |")

        for r in items:
            title = f"**{escape_md(r['pelicula'])}**"
            anio = escape_md(r["anio"]) or "—"
            edicion = escape_md(r["edicion"]) or "—"

            audio_raw = f"{r['codec'].strip()} {r['canales'].strip()}".strip()
            audio = f"`{audio_raw}`" if audio_raw else "—"

            fps = r["fps"].strip()
            duracion = r["duracion"].strip()
            sync_parts = [p for p in (f"{fps} fps" if fps else "", duracion) if p]
            sync = f"`{' · '.join(sync_parts)}`" if sync_parts else "—"

            url = r["url"].strip()
            if url and url != "URL_AQUI":
                link = f"[**Descargar**]({url})"
            else:
                link = "*Pendiente*"

            lines.append(
                f"| {title} | {anio} | {edicion} | {audio} | {sync} | {link} |"
            )

        lines.append("")
        lines.append(
            f'<div align="right"><sub>{len(items)} {etiqueta} · <a href="#top">Volver arriba</a></sub></div>'
        )
        lines.append("")

    README_PATH.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
