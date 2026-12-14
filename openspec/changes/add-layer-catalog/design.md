# Design

## Context

Terracotta is a Flask app with its own metadata store (datasets, keys, metadata). It has no
notion of remote layers. See proposal.md for motivation.

## Goals / Non-Goals

**Goals:**
- One catalog model that later changes (raster bridge, compute, frontend) build on.
- No changes to Terracotta itself; it is a pinned dependency (see `docs/terracotta-fork.md`).

**Non-Goals:**
- Vector layers (WFS, MVT) and OGC API Tiles; can be added later as new source kinds.
- User accounts or per-user catalogs.

## Decisions

- **FastAPI for the layer server.** Async handlers suit the main workload (fanning out to remote
  WMS/WMTS servers with httpx), and Pydantic models give typed request/response schemas and a
  generated OpenAPI document for free. Alternative: Flask to match Terracotta; rejected because its
  sync model makes concurrent remote fetches awkward.
- **Mount Terracotta unmodified at `/tc`.** `layer_server.app.create_app()` mounts Terracotta's
  Flask `create_app()` with `a2wsgi.WSGIMiddleware` (Starlette's own WSGI adapter is deprecated in
  its favour). Terracotta keeps its config, error handlers and OpenAPI spec. Raster reads that the
  layer server needs itself (compute, bridge) call Terracotta's Python API in a thread pool, not
  over HTTP. Alternatives: run Terracotta as a separate container (cleaner isolation, one more
  service to run), or re-implement its routes in FastAPI (duplicates upstream code). Mounting keeps
  one process for the demo and can be split out later without changing URLs, since the reverse
  proxy routes by path.
- **One backend among possibly several.** Nothing in the frontend assumes the layer server is the
  only backend; see the reverse proxy decision in `add-map-workbench`.
- **Separate SQLite catalog via SQLAlchemy** (already a Terracotta dependency). Keeps Terracotta's
  schema and migrations untouched. Postgres works through the same URL setting.
- **OWSLib for capabilities parsing.** Mature, handles WMS 1.1.1/1.3.0 and WMTS quirks. Writing a
  parser ourselves is not worth it.
- **Seed file as YAML** in `backend/layer_server/seeds/sources.yaml`, idempotent by source URL + layer name.
- **Layer ids** are `<source-slug>:<layer-name>` for remote layers and `tc:<key1>/<key2>/...` for
  Terracotta datasets, so they are readable in URLs and expressions. Ids may contain `/` and `:`,
  so every route that takes a layer id in the path uses Starlette's `path` converter, and routes
  with segments after the id pin those to `int` converters (for example
  `/api/tiles/{layer_id:path}/{z:int}/{x:int}/{y:int}.png`). Clients put ids in paths unencoded;
  tests round-trip ids with `/` and `:` through every such route. Alternative: slash-free ids;
  rejected because Terracotta key paths and some WMTS identifiers naturally contain separators.

## Risks / Trade-offs

- [Capabilities documents are large and slow (GIBS is several MB)] → fetch with timeout, cache the
  parsed document per source, import only selected layers.
- [Remote metadata is sometimes wrong (bounds, time)] → allow manual overrides on the layer record.
- [Remote services disappear] → periodic health check flag on the layer, surfaced in the UI.

## Open Questions

- Exact seed list beyond the four named sources can be tuned during implementation.
