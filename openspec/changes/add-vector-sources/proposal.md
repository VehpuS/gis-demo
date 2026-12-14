# Proposal

## Why

A GIS demo without vectors (buildings, admin boundaries, rivers, flood extents) cannot tell a full
story, and vectors are what users want to overlay on rasters, filter, and summarise rasters by.

## What Changes

- Vector layers become catalog peers of raster layers, with source kinds `geojson`, `geoparquet`,
  `pmtiles`, `mvt` (XYZ vector tiles), `wfs` and `ogc-api-features`.
- Register vector sources by URL or by uploading a file (GeoJSON, GeoPackage, Shapefile zip,
  GeoParquet, FlatGeobuf), converted server-side to a tiled form for fast display.
- Vector tiles served from `/api/vtiles/{layer_id}/{z}/{x}/{y}.mvt` for any vector layer.
- Attribute schema and simple filters (equals, range, in-list) evaluated server-side.
- Zonal statistics: summarise any raster or expression over each feature of a vector layer.
- Seed sources: Overture Maps buildings/places (GeoParquet), Natural Earth boundaries, HydroRIVERS.

## Capabilities

### New Capabilities
- `vector-sources`: Registering, serving, filtering and summarising vector layers from files and
  remote services alongside raster layers in the catalog.

### Modified Capabilities

None (builds on `layer-catalog`, `cross-source-compute`, not yet archived).

## Impact

- Backend deps: GeoPandas/pyogrio, DuckDB (spatial) for GeoParquet, a vector-tile encoder.
- Frontend: deck.gl MVTLayer / GeoJsonLayer with styling by attribute.
