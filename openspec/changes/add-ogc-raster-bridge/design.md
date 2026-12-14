# Design

## Context

Depends on the catalog from add-layer-catalog. Terracotta already produces XYZ tiles for COGs;
remote layers need an equivalent path. See proposal.md for motivation.

## Goals / Non-Goals

**Goals:**
- Remote layers behave like local rasters at tile level (RGBA, and values when decodable).

**Non-Goals:**
- Serving the layer server itself as a WMS/WMTS server (possible later).
- Decoding arbitrary styled maps without a declared legend.

## Decisions

- **Fetch per XYZ tile, not per viewport.** Matches Deck.gl TileLayer and Terracotta's grid, so
  caching and compute align. WMS GetMap is requested at 256px for the tile bbox, in EPSG:3857 if
  supported, else EPSG:4326 and reprojected with rasterio's `reproject`.
- **WMTS via tile matrix lookup.** If a GoogleMapsCompatible matrix set exists, map z/x/y directly;
  otherwise compute covering tiles, mosaic, and warp. Reuses rasterio, no new GIS dependency.
- **Legends declared in the catalog** (value-to-RGB table or Terracotta colormap name) rather than
  parsed from GetLegendGraphic images, which are unreliable.
- **diskcache** for a simple, process-safe on-disk cache keyed by `layer_id/time/z/x/y`.
- **Per-host token bucket** to cap requests per second; defaults conservative (e.g. 10 rps, 4
  concurrent), configurable per source.

## Risks / Trade-offs

- [Reprojection artifacts at tile seams] → fetch with a small buffer and crop after warping.
- [Lossy JPEG sources break colour decoding] → only allow decoding on PNG sources; flag JPEG.
- [Remote rate limits or terms of use] → respect per-source limits and cache aggressively.
