# Proposal

## Why

Terracotta only knows about rasters it has ingested. The layer server needs a single catalog where a
Terracotta COG and a remote WMS/WMTS layer are peers: listed, searched, described and attributed
the same way, so every later feature (rendering, styling, cross-source compute) can treat
"a layer" uniformly.

## What Changes

- New `layer_server` Python package in `backend/`: a FastAPI app that mounts the Terracotta Flask app (installed from
  the VehpuS/terracotta fork as a pinned dependency) with the layer server API.
- Catalog store for layer records: id, title, source kind (`terracotta`, `wms`, `wmts`),
  connection details, bounds, CRS support, time dimension, value range, licence and attribution.
- Source registration from a WMS/WMTS GetCapabilities URL: parse and import selected layers.
- Auto-import of every Terracotta dataset as catalog layers.
- REST endpoints: list/search layers, get one layer, register a source, refresh a source, delete.
- Seed file with a curated set of free sources (NASA GIBS, EMODnet Bathymetry, Copernicus DEM,
  ESA WorldCover) loaded on first start.

## Capabilities

### New Capabilities
- `layer-catalog`: Unified registry of raster layers from Terracotta and OGC (WMS/WMTS) sources,
  including discovery from capabilities documents, search, metadata and attribution.

### Modified Capabilities

None.

## Impact

- New package `backend/layer_server/` and its tests; new dependencies FastAPI, uvicorn, a2wsgi, httpx and `OWSLib` (capabilities parsing).
- New catalog tables in the layer server database (separate from Terracotta's metadata store).
- No changes to Terracotta; its endpoints are served unchanged under `/tc`.
