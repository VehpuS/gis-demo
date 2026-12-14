# Proposal

## Why

Remote WMS/WMTS layers are only pictures to a browser. To style them consistently, cache them,
and use them as inputs to band math next to Terracotta COGs, the backend must fetch them as
georeferenced rasters on the same XYZ tile grid Terracotta uses.

## What Changes

- Server-side bridge that fetches a catalog layer's data for any Web Mercator XYZ tile: WMTS by
  matrix/tile lookup and resampling, WMS by GetMap with the tile's bbox.
- Unified tile endpoint `/api/tiles/{layer_id}/{z}/{x}/{y}.png` that serves both
  Terracotta and remote layers, with optional `time` parameter.
- Optional decoding of a remote layer's colours back to values via a declared legend/colormap
  (e.g. GIBS products with published palettes), so remote layers can feed compute.
- Disk tile cache with TTL, per-source concurrency and rate limits, and upstream error handling.

## Capabilities

### New Capabilities
- `ogc-raster-bridge`: Fetching remote WMS/WMTS layers as georeferenced tiles on the XYZ grid,
  caching them, and optionally decoding colours to values.

### Modified Capabilities

None. Depends on `layer-catalog` (add-layer-catalog).

## Impact

- New module in `backend/layer_server/`; uses rasterio/numpy already present plus `httpx` (async) and `diskcache`.
- Outbound traffic to remote OGC servers; needs rate limiting to be a good citizen.
