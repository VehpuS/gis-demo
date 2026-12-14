# Proposal

## Why

Terracotta's `/compute` evaluates safe numpy expressions, but only over datasets in its own store.
The demo's headline feature is band math across sources: a local COG minus a decoded WMTS
product, a DEM threshold masked by a land cover WMS, evaluated live per tile.

## What Changes

- Expression endpoint `/api/compute/{z}/{x}/{y}.png?expr=...&vars=...` where variables bind
  to any catalog layer id (Terracotta or remote via the raster bridge) plus optional band and time.
- Reuses Terracotta's safe expression evaluator unchanged; the layer server resolves variables to arrays
  on the tile grid first.
- Output styling: colormap, stretch range, and optional classification breaks.
- Saved expressions ("derived layers") stored in the catalog, so they can be listed, shared by id
  and used as inputs to further expressions.
- Point and area queries: value of an expression at a lon/lat, and summary statistics over a
  drawn polygon at a chosen zoom.
- Workbench UI for the above: expression editor, live result and derived layers, point inspector
  and polygon stats panel, expressions in shared URLs.

## Capabilities

### New Capabilities
- `cross-source-compute`: Evaluating user expressions over layers from any catalog source on the
  tile grid, styling the result, saving it as a derived layer, and querying values.

### Modified Capabilities
- `map-workbench`: adds expression editing, derived layers and value inspection (not yet archived).

Depends on `layer-catalog`, `ogc-raster-bridge` and `add-map-workbench`.

## Impact

- New `layer_server` module; imports `terracotta.expressions` (no edits to it).
- Load on remote servers grows with the number of variables per expression; covered by the
  bridge's cache and rate limits.
