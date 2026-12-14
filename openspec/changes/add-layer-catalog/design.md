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

- **Compose Terracotta as a dependency.** `layer_server.app.create_app()` builds its own Flask app
  with a `layer_server` blueprint under `/api`, and mounts Terracotta's unmodified `create_app()` at
  `/tc` with Werkzeug `DispatcherMiddleware`. Terracotta keeps its own config, error handlers and
  OpenAPI spec, and the two apps never share Flask globals. Alternatives: registering Terracotta's
  blueprints on the layer server app (couples us to its internals), or a separate FastAPI service.
  The latter was rejected for now to keep one process and one port in the demo; revisit if async
  fan-out to remote servers becomes a bottleneck.
- **Separate SQLite catalog via SQLAlchemy** (already a Terracotta dependency). Keeps Terracotta's
  schema and migrations untouched. Postgres works through the same URL setting.
- **OWSLib for capabilities parsing.** Mature, handles WMS 1.1.1/1.3.0 and WMTS quirks. Writing a
  parser ourselves is not worth it.
- **Seed file as YAML** in `backend/layer_server/seeds/sources.yaml`, idempotent by source URL + layer name.
- **Layer ids** are `<source-slug>:<layer-name>` for remote layers and `tc:<key1>/<key2>/...` for
  Terracotta datasets, so they are readable in URLs and expressions.

## Risks / Trade-offs

- [Capabilities documents are large and slow (GIBS is several MB)] → fetch with timeout, cache the
  parsed document per source, import only selected layers.
- [Remote metadata is sometimes wrong (bounds, time)] → allow manual overrides on the layer record.
- [Remote services disappear] → periodic health check flag on the layer, surfaced in the UI.

## Open Questions

- Exact seed list beyond the four named sources can be tuned during implementation.
