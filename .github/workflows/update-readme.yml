name: Actualizar catálogo

on:
  push:
    paths:
      - "catalogo.csv"
      - "scripts/**"
      - "site/index.html"
  workflow_dispatch:

permissions:
  contents: write

concurrency:
  group: catalogo
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Validar CSV
        run: python scripts/validate_csv.py

      - name: Generar README
        run: python scripts/build_readme.py

      - name: Generar sitio (portadas y sinopsis desde TMDB)
        env:
          TMDB_API_KEY: ${{ secrets.TMDB_API_KEY }}
        run: python scripts/build_site.py

      - name: Guardar cambios
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git add README.md site/catalog.js site/img data/tmdb_cache.json
          git diff --staged --quiet || git commit -m "chore: actualizar catálogo"
          git push
