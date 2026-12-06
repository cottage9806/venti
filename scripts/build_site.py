"""Genera site/catalog.js a partir de catalogo.csv + metadatos de TMDB (en español latino).

- Sin TMDB_API_KEY el sitio se genera igual, solo que sin portadas ni sinopsis.
- Los metadatos se guardan en data/tmdb_cache.json: cada película se consulta una sola vez.
- Para corregir una coincidencia errónea, agrega la columna opcional `tmdb_id` al CSV.
"""
import csv
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "catalogo.csv"
CACHE_PATH = ROOT / "data" / "tmdb_cache.json"
OUT_PATH = ROOT / "site" / "catalog.js"

API = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p"
KEY = os.environ.get("TMDB_API_KEY", "").strip()
LANG = "es-MX"
POSTER_SIZE = "w780"     # opciones: w342, w500, w780, original
BACKDROP_SIZE = "w1280"  # opciones: w780, w1280, original


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def tmdb(path: str, **params):
    headers = {"Accept": "application/json"}
    if KEY.startswith("eyJ"):  # token de acceso v4
        headers["Authorization"] = f"Bearer {KEY}"
    else:
        params["api_key"] = KEY
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return json.load(r)


def fetch_meta(title: str, year: str, forced_id: str = "") -> dict | None:
    movie_id = forced_id
    if not movie_id:
        for p in ({"year": year}, {}):
            res = tmdb("/search/movie", query=title, language=LANG, **p).get("results", [])
            if res:
                movie_id = str(res[0]["id"])
                break
    if not movie_id:
        return None

    d = tmdb(f"/movie/{movie_id}", language=LANG, append_to_response="credits")
    overview = d.get("overview") or ""
    if not overview:  # respaldo en otras variantes del español
        for alt in ("es-ES", "es"):
            overview = tmdb(f"/movie/{movie_id}", language=alt).get("overview") or ""
            if overview:
                break

    crew = d.get("credits", {}).get("crew", [])
    cast = d.get("credits", {}).get("cast", [])
    return {
        "tmdb_id": d["id"],
        "titulo": d.get("title") or title,
        "titulo_original": d.get("original_title") or title,
        "lema": d.get("tagline") or "",
        "sinopsis": overview,
        "generos": [g["name"] for g in d.get("genres", [])],
        "valoracion": round(d.get("vote_average") or 0, 1),
        "runtime": d.get("runtime") or 0,
        "estreno": d.get("release_date") or "",
        "director": next((c["name"] for c in crew if c.get("job") == "Director"), ""),
        "reparto": [c["name"] for c in cast[:5]],
        "poster_path": d.get("poster_path") or "",
        "fondo_path": d.get("backdrop_path") or "",
    }


def local_image(slug: str, kind: str, tmdb_path: str, size: str) -> str:
    """Descarga la imagen a site/img/<kind>/<slug>.jpg (solo si no existe) y devuelve su ruta.
    Si la descarga falla, devuelve la URL remota para que la página siga mostrándola."""
    if not tmdb_path:
        return ""
    remote = f"{IMG}/{size}{tmdb_path}"
    rel = f"img/{kind}/{slug}.jpg"
    dest = ROOT / "site" / rel
    if not dest.exists():
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(remote, timeout=30) as r:
                dest.write_bytes(r.read())
            print(f"Imagen: {rel}")
        except Exception as e:
            print(f"::warning::No se pudo descargar {remote}: {e}")
            return remote
    return rel


def main():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]

    cache = json.loads(CACHE_PATH.read_text("utf-8")) if CACHE_PATH.exists() else {}
    items = []

    for r in rows:
        title, year = r["pelicula"].strip(), r["anio"].strip()
        slug = f"{slugify(title)}-{year}"
        forced = (r.get("tmdb_id") or "").strip()

        meta = cache.get(slug)
        stale = meta is not None and forced and str(meta.get("tmdb_id")) != forced
        if KEY and (meta is None or stale):
            try:
                meta = fetch_meta(title, year, forced) or {}
                cache[slug] = meta
                print(f"TMDB: {title} ({year}) -> {meta.get('titulo', 'sin resultados')}")
                time.sleep(0.25)
            except Exception as e:  # la red no debe tumbar el build
                print(f"::warning::TMDB falló para '{title}': {e}")
                meta = meta or {}
        meta = meta or {}

        url = r["url"].strip()
        available = bool(url) and url != "URL_AQUI"
        items.append({
            "id": slug,
            "titulo": meta.get("titulo") or title,
            "titulo_original": meta.get("titulo_original") or title,
            "anio": int(year),
            "edicion": r["edicion"].strip(),
            "codec": r["codec"].strip(),
            "canales": r["canales"].strip(),
            "fps": r["fps"].strip(),
            "duracion": r["duracion"].strip(),
            "url": url if available else "",
            "archivo": url.rsplit("/", 1)[-1] if available else "",
            **{k: meta.get(k, d) for k, d in (
                ("lema", ""), ("sinopsis", ""), ("generos", []), ("valoracion", 0),
                ("director", ""), ("reparto", []))},
            "poster": local_image(slug, "posters", meta.get("poster_path", ""), POSTER_SIZE),
            "fondo": local_image(slug, "fondos", meta.get("fondo_path", ""), BACKDROP_SIZE),
        })

    CACHE_PATH.parent.mkdir(exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=1), "utf-8")

    payload = {"generado": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "items": items}
    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text(
        "window.CATALOGO = " + json.dumps(payload, ensure_ascii=False, indent=1) + ";\n", "utf-8")
    print(f"site/catalog.js: {len(items)} películas")


if __name__ == "__main__":
    main()
