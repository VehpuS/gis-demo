# Layer Studio

An open source GIS technical demo. It puts Cloud Optimized GeoTIFFs served by
[Terracotta](https://github.com/DHI/terracotta) next to free remote WMS/WMTS, vector and LiDAR
sources in one catalog, lets you style and combine them with band-math expressions across sources,
and renders everything on a deck.gl map with a customizable MapLibre basemap. Time series
animation, map annotations and export (PNG, GIF/MP4, GeoJSON, COG) round it out.

Status: phase 1. The layer catalog, the WMS/WMTS-to-XYZ bridge and the map workbench are built;
later features are specified as [OpenSpec](https://github.com/Fission-AI/OpenSpec) changes.

## Run it

```sh
docker compose up --build        # http://localhost:8080
```

Caddy (`deploy/Caddyfile`) serves the map workbench and routes `/api` and `/tc` to the layer
server, so everything is on one origin. Set `LAYER_SERVER_LOAD_SEEDS=false` to start offline, and
`LAYER_STUDIO_PORT` to use another port. For development, run the backend and frontend directly as
described in `backend/README.md` and `frontend/README.md`.

The public demo deploys to Google Cloud Run on every merge to `main`; see
[docs/deploy.md](docs/deploy.md).

## Layout

| Path | What lives there |
|---|---|
| `backend/` | **Layer server**, Python package `layer_server`: the layer catalog plus XYZ tile, compute, vector and LiDAR APIs over Terracotta and remote sources |
| `frontend/` | **Map workbench**: the React + TypeScript + Vite + deck.gl 9 app for browsing, stacking, styling and computing on layers |
| `openspec/` | Specs and change proposals; start with `openspec/ROADMAP.md` |
| `deploy/` | Reverse proxy (Caddy) image and config used by `docker-compose.yml` |
| `docs/` | Architecture notes, including how the Terracotta fork is used |

## Architecture in one paragraph

Terracotta is a dependency, not a fork we build inside. `backend/pyproject.toml` installs it from
[VehpuS/terracotta](https://github.com/VehpuS/terracotta), pinned to a commit. The layer server, a FastAPI app,
serves its own API under `/api` and mounts Terracotta's unmodified Flask app under `/tc` through a
WSGI adapter. The layer server is one backend among possibly several: the frontend reaches backends
through a reverse proxy by path, so a later service (Python, Node or other) can be added beside it
rather than growing this one. Anything that
needs a Terracotta core change is made on a fork branch and offered upstream to DHI/terracotta.
See [docs/terracotta-fork.md](docs/terracotta-fork.md).

## Roadmap

| Phase | Changes |
|---|---|
| 1 | Layer catalog, WMS/WMTS-on-XYZ bridge, deck.gl map workbench with basemap customization |
| 2 | Cross-source band math (with its expression editor and inspector UI), vector sources |
| 3 | Time series animation, annotations, export |
| 4 | LiDAR (USGS 3DEP) correlated with rasters |

Details and dependencies are in [openspec/ROADMAP.md](openspec/ROADMAP.md).

## Data sources

The default demo only uses free, openly licensed sources that need no API key. Each source records
its licence and attribution, and the UI shows them.
