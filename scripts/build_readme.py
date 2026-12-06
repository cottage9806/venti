import csv
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

CSV_PATH = Path("catalogo.csv")
README_PATH = Path("README.md")

BADGE_STYLE = "for-the-badge"
BADGE_LABEL_COLOR = "0F172A"
BADGE_ACCENT = "6366F1"


# ───────────────────────── utilidades ─────────────────────────
def strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text)
    return "".join(c for c in normalized if unicodedata.category(c) != "Mn")


def sort_key(row: dict) -> tuple:
    # Orden sin acentos: "Ángel" queda junto a la A, no al final.
    return (strip_accents(row["pelicula"].strip()).lower(), row["anio"].strip())


def get_group(title: str) -> str:
    clean = title.strip()
    if not clean:
        return "#"
    base_char = strip_accents(clean[0].upper())[:1]
    return base_char if base_char.isalpha() else "#"


def get_anchor(group: str) -> str:
    return "grupo-num" if group == "#" else f"grupo-{group.lower()}"


def escape_md(text: str) -> str:
    return text.strip().replace("|", "\\|")


def plural(n: int, singular: str, plural_: str) -> str:
    return f"{n} {singular if n == 1 else plural_}"


def badge(label: str, value: str, color: str = BADGE_ACCENT) -> str:
    def enc(s: str) -> str:
        return s.replace("-", "--").replace("_", "__").replace(" ", "_")

    return (
        f"![{label}](https://img.shields.io/badge/{enc(label)}-{enc(value)}"
        f"-{color}?style={BADGE_STYLE}&labelColor={BADGE_LABEL_COLOR})"
    )


# ───────────────────────── render ─────────────────────────
def render_row(r: dict) -> str:
    title = f"**{escape_md(r['pelicula'])}**"
    anio = escape_md(r["anio"])
    if anio:
        title += f" <sub>({anio})</sub>"

    edicion = escape_md(r["edicion"]) or "—"

    audio_raw = f"{r['codec'].strip()} {r['canales'].strip()}".strip()
    audio = f"`{audio_raw}`" if audio_raw else "—"

    fps = r["fps"].strip()
    duracion = r["duracion"].strip()
    sync_parts = [p for p in (f"{fps} fps" if fps else "", duracion) if p]
    sync = f"`{' · '.join(sync_parts)}`" if sync_parts else "—"

    url = r["url"].strip()
    if url and url != "URL_AQUI":
        link = f"[⬇️ **Descargar**]({url})"
    else:
        link = "⏳ *Pendiente*"

    return f"| {title} | {edicion} | {audio} | {sync} | {link} |"


def main():
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if any(v.strip() for v in r.values())]

    rows.sort(key=sort_key)

    grouped = defaultdict(list)
    for row in rows:
        grouped[get_group(row["pelicula"])].append(row)

    letters = sorted(grouped.keys(), key=lambda x: (x == "#", x))
    total = len(rows)
    disponibles = sum(
        1 for r in rows if r["url"].strip() and r["url"].strip() != "URL_AQUI"
    )
    pendientes = total - disponibles
    codecs = Counter(r["codec"].strip() for r in rows if r["codec"].strip())
    codecs_txt = " · ".join(f"`{c}` ×{n}" for c, n in codecs.most_common())
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    nav_links = " ".join(
        f'[<kbd>&nbsp;{letter}&nbsp;</kbd>](#{get_anchor(letter)} '
        f'"{plural(len(grouped[letter]), "pista", "pistas")}")'
        for letter in letters
    )

    lines = [
        '<a id="top"></a>',
        "",
        '<div align="center">',
        "",
        "# 🎬 Catálogo de Doblajes Latino",
        "",
        "**Archivo personal de pistas de audio en Español Latino**",
        "",
        " ".join(
            [
                badge("Pistas", str(total)),
                badge("Idioma", "es-419"),
                badge("Actualizado", updated),
            ]
        ),
        "",
        "<br>",
        "",
        "### Ir a la letra",
        "",
        nav_links,
        "",
        "</div>",
        "",
        "<br>",
        "",
        '<table align="center">',
        "<tr>",
        f'<td align="center"><b>{total}</b><br><sub>Pistas</sub></td>',
        f'<td align="center"><b>{disponibles}</b><br><sub>✅ Disponibles</sub></td>',
        f'<td align="center"><b>{pendientes}</b><br><sub>⏳ Pendientes</sub></td>',
        f'<td align="center"><b>{len(letters)}</b><br><sub>Secciones</sub></td>',
        "</tr>",
        "</table>",
        "",
        "<details>",
        "<summary><b>📖 Cómo leer las tablas</b></summary>",
        "",
        "| Columna | Significado |",
        "| :--- | :--- |",
        "| **Película** | Título y año de estreno |",
        "| **Edición** | Versión del doblaje o del disco de origen |",
        "| **🔊 Audio** | Códec y distribución de canales |",
        "| **⏱️ Sync** | Cuadros por segundo y duración, para sincronizar con tu video |",
        "| **Archivo** | Enlace de descarga, o *Pendiente* si aún no está disponible |",
        "",
        f"**Códecs en el catálogo:** {codecs_txt or '—'}",
        "",
        "</details>",
        "",
        "---",
        "",
    ]

    for letter in letters:
        items = grouped[letter]
        anchor = get_anchor(letter)

        lines += [
            f'<a id="{anchor}"></a>',
            "",
            f"## {letter}",
            "",
            "| 🎞️ Película | Edición | 🔊 Audio | ⏱️ Sync | 📥 Archivo |",
            "| :--- | :--- | :---: | :---: | :---: |",
        ]
        lines += [render_row(r) for r in items]
        lines += [
            "",
            f'<div align="right"><sub>{plural(len(items), "pista", "pistas")} · '
            f'<a href="#top">↑ Volver arriba</a></sub></div>',
            "",
            "---",
            "",
        ]

    lines += [
        '<div align="center">',
        "",
        f"<sub>Generado automáticamente · Última actualización: {updated} (UTC)</sub>",
        "",
        "</div>",
        "",
    ]

    README_PATH.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
