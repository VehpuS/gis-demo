# Layer server (backend)

Python package `layer_server`, a FastAPI app. It serves the layer catalog API under `/api` and
mounts Terracotta's own, unmodified Flask app under `/tc`. Terracotta comes from the
VehpuS/terracotta fork, pinned in `pyproject.toml` (see `../docs/terracotta-fork.md`).

## Run

```sh
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
layer-server serve            # http://127.0.0.1:8000, API docs at /api/docs
pytest                        # offline tests; `pytest -m network` also checks the live seed sources
```

On startup the server creates its databases under `data/`, mirrors every Terracotta dataset into
the catalog and loads the curated seed sources from `layer_server/seeds/sources.yaml`. A seed that
cannot be reached is logged and skipped; the next start tries again.

## Settings

Environment variables, all optional:

| Variable | Default | Meaning |
|---|---|---|
| `LAYER_SERVER_CATALOG_URL` | `sqlite:///data/catalog.sqlite` | SQLAlchemy URL of the catalog database |
| `LAYER_SERVER_TERRACOTTA_DB` | `data/terracotta.sqlite` | Terracotta's SQLite database (created with keys `group`, `name`) |
| `LAYER_SERVER_LOAD_SEEDS` | `true` | Load the seed sources on startup |
| `LAYER_SERVER_SEEDS_FILE` | packaged file | Alternative seed file |
| `LAYER_SERVER_HTTP_TIMEOUT` | `30` | Seconds to wait for a remote capabilities document |
| `LAYER_SERVER_TILE_CACHE_SIZE_MB` | `1024` | Size cap of the on-disk tile cache |
| `LAYER_SERVER_BLOCK_PRIVATE_NETWORKS` | `false` | Refuse to fetch from loopback, private and link-local addresses; turn on for public deployments |

`layer-server prepare-data` runs the startup steps (databases, Terracotta sync, seeds) once and
exits; the Docker image runs it at build time when built with `--build-arg PREPARE_DATA=1`.

## Catalog API

Every layer, whether a Terracotta dataset or a remote WMS/WMTS layer, has the same record shape:
`id`, `source_kind` (`terracotta`, `wms`, `wmts`), `title`, `abstract`, `bounds`
(`[west, south, east, north]`, WGS84), `crs`, `formats`, `styles`, `tile_matrix_sets`, `time`
(`{"values": [...], "default": ...}` or `null`), `value_min`/`value_max`/`unit`, `licence`,
`attribution`, `attribution_url` and `connection` (how to reach the data).

Layer ids are `<source-id>:<layer-name>` for remote layers and `tc:<key>/<key>` for Terracotta
datasets. They can contain `/` and `:` and go into URL paths unencoded.

### Search layers

```sh
curl 'http://127.0.0.1:8000/api/layers?q=copernicus'
curl 'http://127.0.0.1:8000/api/layers?kind=terracotta&bbox=4,51.5,6,53'
curl 'http://127.0.0.1:8000/api/layers?has_time=true&limit=20&offset=0'
```

Filters combine: `q` (title, abstract, name), `kind`, `bbox` (`west,south,east,north`, matches
layers whose bounds intersect it) and `has_time`. The response is `{"total": n, "layers": [...]}`.

### Get one layer

```sh
curl 'http://127.0.0.1:8000/api/layers/tc:dem/copernicus-glo30-n52-e004'
```

### Register a WMS or WMTS source

Registering is two steps: preview, then import the layers you want.

```sh
# 1. Fetch capabilities and list the layers it offers. Nothing is added to the catalog yet.
curl -X POST http://127.0.0.1:8000/api/sources -H 'content-type: application/json' -d '{
  "url": "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/1.0.0/WMTSCapabilities.xml",
  "slug": "my-gibs",
  "licence": "NASA open data",
  "attribution": "NASA GIBS"
}'

# 2. Import selected layers; they become catalog layers `my-gibs:<name>`.
curl -X POST http://127.0.0.1:8000/api/sources/my-gibs/layers -H 'content-type: application/json' \
  -d '{"layers": ["MODIS_Terra_CorrectedReflectance_TrueColor"]}'
```

`url` can be a service endpoint (`kind` then says `wms` or `wmts`, default WMS 1.3.0) or a full
capabilities URL. Licence and attribution are taken from the document when it has them; when it
does not and you supply none, registration fails with `422`. Fetch failures answer `502` (or
`504` on timeout) and invalid documents `422`, always with a `detail` message, and leave the
catalog unchanged.

Other source routes: `GET /api/sources`, `GET /api/sources/{id}` (preview, marks imported layers),
`POST /api/sources/{id}/refresh` (refetch, update imported layers, drop ones no longer offered),
`DELETE /api/sources/{id}` (removes its layers too) and `DELETE /api/layers/{id}` for one remote
layer.

### Terracotta datasets

Ingest rasters with Terracotta as usual, against the same database, then refresh:

```sh
terracotta ingest /data/{group}_{name}.tif -o data/terracotta.sqlite
curl -X POST http://127.0.0.1:8000/api/refresh   # {"added": [...], "updated": [...], "removed": [...]}
```

Terracotta's own endpoints stay available under `/tc`, for example
`/tc/datasets` and `/tc/singleband/dem/copernicus-glo30-n52-e004/10/524/336.png`.

## Tiles

Every catalog layer, whatever its source, is served as 256x256 Web Mercator PNG tiles:

```sh
curl -o tile.png 'http://127.0.0.1:8000/api/tiles/tc:dem/copernicus-glo30-n52-e004/10/524/336.png?colormap=terrain&stretch_range=-5,60'
curl -o tile.png 'http://127.0.0.1:8000/api/tiles/nasa-gibs:MODIS_Terra_CorrectedReflectance_TrueColor/3/4/2.png?time=2024-10-30'
curl -o tile.png 'http://127.0.0.1:8000/api/tiles/emodnet-bathymetry:emodnet:mean_atlas_land/5/16/10.png'
```

Layer ids go into the path as they are, `/` and `:` included.

- **Terracotta layers** are rendered by Terracotta's singleband handler; `colormap` and
  `stretch_range=min,max` are passed through.
- **WMS layers** are one GetMap per tile in EPSG:3857 when the layer offers it, otherwise a
  slightly padded EPSG:4326 GetMap (latitude-first in WMS 1.3.0) warped onto the tile.
- **WMTS layers** use the layer's Web Mercator tile matrix set directly when it has one. Otherwise,
  and when zooming past the finest matrix, the covering source tiles are fetched, mosaicked and
  warped. `style` picks a style (default: the first).
- **Time**: `time=` is validated against the layer's time dimension (`400` with the valid range
  when outside it) and defaults to the layer's default or latest time.
- Tiles outside a layer's bounds come back transparent without contacting the remote server.

Upstream failures (5xx, timeouts, a non-image answer such as a WMS exception) return `502` with
the reason and are never cached; the next request retries.

### Cache and rate limits

Fetched remote tiles are cached on disk (`diskcache`) per layer, tile, time and style.

| Variable | Default | Meaning |
|---|---|---|
| `LAYER_SERVER_TILE_CACHE_DIR` | `data/tile-cache` | Cache directory |
| `LAYER_SERVER_TILE_CACHE_TTL` | `86400` | Seconds a cached tile stays valid |
| `LAYER_SERVER_UPSTREAM_RPS` | `10` | Requests per second per remote host |
| `LAYER_SERVER_UPSTREAM_CONCURRENCY` | `4` | Concurrent requests per remote host |
| `LAYER_SERVER_TILE_TIMEOUT` | `20` | Seconds per upstream request |
| `LAYER_SERVER_MAX_SOURCE_TILES` | `16` | Most source tiles one output tile may need |

A source can set its own `max_rps` and `max_concurrency` when registered (or in the seed file).
Limits apply per host; the first source registered for a host sets them for this process.

### Colour legends

Remote layers are pictures. To use one as numbers (for band math), declare how its colours map
back to values:

```sh
curl -X PUT 'http://127.0.0.1:8000/api/layers/<layer-id>/legend' -H 'content-type: application/json' \
  -d '{"entries": [{"rgb": [0, 97, 0], "value": 10}, {"rgb": [255, 187, 34], "value": 20}], "tolerance": 2}'
# or a Terracotta colormap stretched over a range:
  -d '{"colormap": "viridis", "range": [0, 50], "unit": "°C"}'
```

Decoding needs a lossless (PNG) source; transparent and unmatched colours are masked.
