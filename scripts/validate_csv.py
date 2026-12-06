"""Valida catalogo.csv. Sale con código 1 si hay errores (los avisos no bloquean)."""
import csv
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "catalogo.csv"

REQUIRED = ["pelicula", "anio", "edicion", "codec", "canales", "fps", "duracion", "url"]
OPTIONAL = ["tmdb_id"]  # fuerza una película concreta de TMDB si la búsqueda falla
KNOWN_CODECS = {"AC3", "E-AC3", "DTS", "DTS-HD MA", "DTS-HD HRA", "DTS:X", "TRUEHD", "AAC", "FLAC", "OPUS", "PCM"}
KNOWN_FPS = {"23.976", "24", "25", "29.97", "30", "47.952", "48", "50", "59.94", "60"}
PLACEHOLDER_URL = "URL_AQUI"

errors, warnings = [], []


def err(line, msg):
    errors.append((line, msg))


def warn(line, msg):
    warnings.append((line, msg))


def check_row(n, r):
    for col in ("pelicula", "anio", "codec", "canales", "fps", "duracion"):
        if not (r.get(col) or "").strip():
            err(n, f"'{col}' está vacío")

    for col, val in r.items():
        if val and val != val.strip():
            warn(n, f"'{col}' tiene espacios al inicio o al final")

    anio = (r.get("anio") or "").strip()
    if anio:
        if not re.fullmatch(r"\d{4}", anio):
            err(n, f"año inválido: '{anio}' (usa 4 dígitos)")
        elif not 1920 <= int(anio) <= date.today().year + 3:
            warn(n, f"año fuera de rango esperado: {anio}")

    dur = (r.get("duracion") or "").strip()
    if dur:
        m = re.fullmatch(r"(\d{1,2}):([0-5]\d):([0-5]\d)", dur)
        if not m:
            err(n, f"duración inválida: '{dur}' (formato HH:MM:SS)")
        elif int(m[1]) * 60 + int(m[2]) < 20:
            warn(n, f"duración muy corta para una película: {dur}")

    fps = (r.get("fps") or "").strip()
    if fps and fps not in KNOWN_FPS:
        warn(n, f"fps poco habitual: '{fps}'")

    canales = (r.get("canales") or "").strip()
    if canales and not re.fullmatch(r"\d\.\d", canales):
        err(n, f"canales inválido: '{canales}' (ej. 2.0, 5.1, 7.1)")

    codec = (r.get("codec") or "").strip()
    if codec and codec.upper() not in KNOWN_CODECS:
        warn(n, f"códec no reconocido: '{codec}'")

    url = (r.get("url") or "").strip()
    if not url or url == PLACEHOLDER_URL:
        warn(n, "sin enlace de descarga (se mostrará como pendiente)")
    else:
        p = urlparse(url)
        if p.scheme != "https" or not p.netloc:
            err(n, f"URL inválida: '{url}' (debe ser https://...)")

    tid = (r.get("tmdb_id") or "").strip()
    if tid and not tid.isdigit():
        err(n, f"tmdb_id inválido: '{tid}'")


def main():
    if not CSV_PATH.exists():
        print(f"::error::No existe {CSV_PATH.name}")
        return 1

    with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        missing = [c for c in REQUIRED if c not in header]
        if missing:
            err(1, f"faltan columnas: {', '.join(missing)}")
            rows = []
        else:
            for extra in header:
                if extra not in REQUIRED + OPTIONAL:
                    warn(1, f"columna desconocida (se ignora): '{extra}'")
            rows = [(i, r) for i, r in enumerate(reader, start=2)
                    if any((v or "").strip() for v in r.values())]

    keys, urls = defaultdict(list), defaultdict(list)
    for n, r in rows:
        check_row(n, r)
        keys[(r["pelicula"].strip().lower(), r["anio"].strip(), r["edicion"].strip().lower())].append(n)
        u = r["url"].strip()
        if u and u != PLACEHOLDER_URL:
            urls[u].append(n)

    for (title, year, ed), lines in keys.items():
        if len(lines) > 1:
            err(lines[1], f"duplicado: '{title}' ({year}, {ed}) también en línea {lines[0]}")
    for u, lines in urls.items():
        if len(lines) > 1:
            err(lines[1], f"URL repetida (también en línea {lines[0]})")

    for n, m in warnings:
        print(f"::warning file=catalogo.csv,line={n}::{m}")
    for n, m in errors:
        print(f"::error file=catalogo.csv,line={n}::{m}")

    print(f"\n{len(rows)} filas · {len(errors)} errores · {len(warnings)} avisos")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
