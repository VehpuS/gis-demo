# Tasks

## 1. Layer server package skeleton

- [ ] 1.1 Create `backend/layer_server/app.py` with `create_app()` that builds the FastAPI app (router under `/api`, `/api/health` route) and mounts Terracotta's own Flask `create_app()` at `/tc` via `a2wsgi.WSGIMiddleware`; verify with pytest and FastAPI's `TestClient` that both `/api/health` and `/tc/datasets` respond
- [ ] 1.2 Add FastAPI, uvicorn, a2wsgi, httpx, OWSLib and PyYAML to `backend/pyproject.toml` and a `layer-server serve` CLI entry; verify `layer-server serve` starts and serves both `/tc/datasets` and `/api/health`

## 2. Catalog model and store

- [ ] 2.1 Define layer and source tables (SQLAlchemy) with the fields in the layer-catalog spec; verify with model round-trip tests on SQLite
- [ ] 2.2 Implement list, get, search (text, kind, bbox, has-time) queries; verify with tests covering each filter

## 3. OGC source registration

- [ ] 3.1 Implement capabilities fetch + parse for WMS 1.1.1/1.3.0 and WMTS 1.0.0 using recorded fixture documents; verify parsed bounds, CRSs, time dimension in tests
- [ ] 3.2 Add `POST /api/sources` (preview layers) and `POST /api/sources/{id}/layers` (import selected); verify error cases (timeout, bad XML, missing attribution) return 4xx with a message

## 4. Terracotta sync and seeds

- [ ] 4.1 Sync Terracotta datasets into the catalog on start and via `POST /api/refresh`; verify a newly ingested test raster appears
- [ ] 4.2 Add `backend/layer_server/seeds/sources.yaml` (NASA GIBS WMTS, EMODnet Bathymetry WMS, Copernicus DEM COG, ESA WorldCover COG) loaded idempotently; verify a second start does not duplicate layers

## 5. Docs

- [ ] 5.1 Document the catalog API in `backend/README.md` with example requests; verify examples run against a local server
