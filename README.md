<picture><source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset=".github/header-narrow-dark.svg"><source media="(max-width: 700px)" srcset=".github/header-narrow-light.svg"><source media="(prefers-color-scheme: dark)" srcset=".github/header-wide-dark.svg"><img src=".github/header-wide-light.svg" width="100%" alt="Arquivo Nós. Everything Galicia knows about itself, on one map."></picture>

**[Open arquivonos.com](https://arquivonos.com)**

![The map of Galicia in Arquivo Nós, with the relief layer](.github/mapa.jpg)

Arquivo Nós is an interactive map that brings together public information about Galicia.

It includes place names, parish registers, heritage catalogues, historical maps, weather records, forest fires and fish markets, among other sources.

Select a municipality or a parish to see what is known about it, with a link to the source of each fact. It covers 313 municipalities, 3,785 parishes and more than 500,000 place names. The atlas is in Galician.

## Built with

A web app, a PostGIS database and a Python pipeline that collects the data from each source. Automatic checks make sure that every fact on screen shows its source and attribution.

## Run it

```bash
bash scripts/db-migrar.sh
cd packages/ingest && pip install -e ".[dev]" && cd ../..
cd apps/web && npm install && npm run dev
```

Then open http://localhost:3010. The full guide in Galician, with all the checks and the required attributions, is in [docs/LEEME.md](docs/LEEME.md).

## How it was made

I chose the sources, decided how each fact is shown with its attribution and designed the atlas. The code was written by AI coding agents working from my instructions. I reviewed what they produced, set the checks it has to pass and tested it before publishing. Code comments and documentation are in Galician.

This repository is a public snapshot. Development happens in a private repository, so the history here starts at the published version.

## Licence

No licence yet, so all rights are reserved. Each source keeps its own licence, and the attributions it requires are listed in [docs/LEEME.md](docs/LEEME.md).

Made by [Michael Cebral](https://mcebral.com) in Lugo, Galicia.
