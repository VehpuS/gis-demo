# Design

## Context

Catalog and compute come from earlier changes. Deck.gl renders MVT and GeoJSON natively.

## Goals / Non-Goals

**Goals:** fast display of large vector layers; vectors usable in analysis.
**Non-Goals:** editing remote vector features in place; topology tools.

## Decisions

- **Everything to MVT at serve time.** Remote GeoJSON/GeoParquet/WFS are ingested into a local
  GeoParquet + spatial index; tiles are cut on demand and cached. PMTiles and XYZ MVT pass through.
  Alternative: send GeoJSON to the browser; rejected for large layers.
- **DuckDB spatial** to query GeoParquet (including Overture on S3 by bbox) without a database server.
  PostGIS stays an option later via the same interface.
- **Zonal stats via rasterio masks at a chosen resolution**, reusing the compute resolver so
  expressions and remote layers work as inputs.

## Risks / Trade-offs

- [Overture extracts are huge] → only fetch the bbox of a showcase region; cache locally.
- [WFS servers vary widely] → support GeoJSON output first, GML via pyogrio as fallback.
