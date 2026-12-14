# Tasks

## 1. Catalog and ingestion

- [ ] 1.1 Extend catalog records for vector layers (geometry type, schema, count); verify with model tests
- [ ] 1.2 Ingest uploads and remote files to GeoParquet with a spatial index; verify each listed format with fixtures, plus size/format rejections
- [ ] 1.3 Register WFS 2.0 and OGC API Features sources; verify against recorded responses

## 2. Serving

- [ ] 2.1 On-demand MVT tiles with per-zoom simplification and caching; verify tile contents and a latency benchmark on a 1M-feature fixture
- [ ] 2.2 PMTiles and XYZ MVT pass-through; verify tiles are byte-identical to the source
- [ ] 2.3 Attribute filters on tiles and features; verify each operator

## 3. Analysis

- [ ] 3.1 Zonal statistics endpoint over polygon layers with raster or expression inputs; verify against hand-computed fixture values

## 4. Seeds and docs

- [ ] 4.1 Seed Natural Earth boundaries, HydroRIVERS and an Overture buildings extract for a showcase region; verify they load idempotently
- [ ] 4.2 Document vector APIs in `backend/README.md`; verify examples run locally
