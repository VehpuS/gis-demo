# Proposal

## Why

The demo is more convincing with more, and more varied, free sources: global bathymetry next to
OSM cartography, US topographic maps next to US LiDAR (phase 4), and COG collections that show
Terracotta reading data in place. Moshe collected a list of candidate sources (2026-12-14). Some
fit the current WMS/WMTS/COG paths directly; others need a key, a login, or a different kind of
integration, and should be planned rather than squeezed in.

## What Changes

- Seeded now (in `backend/layer_server/seeds/sources.yaml`, unverified until a session can reach
  the hosts): terrestris OSM WMS (OSM, topo, SRTM hillshade), GEBCO WMS (bathymetry and
  elevation), USGS The National Map US Topo WMTS, USGS 3DEP elevation hillshade WMS.
- Seeding tolerates renamed layers: it imports what a service still offers and logs the rest.
- Verify every seeded layer live and replace the hand-written capabilities fixtures with recorded,
  trimmed documents from the real services.
- Add more key-less COG datasets (more Copernicus DEM and WorldCover tiles, ESA WorldCover WMTS
  from Terrascope) chosen to line up with the demo tour areas.
- Investigate and plan, without seeding yet:
  - Copernicus Data Space Ecosystem: Sentinel imagery via its OGC/Sentinel Hub endpoints needs an
    account and instance id, so it can only be an opt-in source with user-supplied credentials.
  - NASA Earthdata COGs (for example HLS): most need an Earthdata login; same opt-in model.
  - USGS Landsat COGs on AWS: requester-pays bucket, not free to read; excluded unless that changes.
  - GovMap (Israel): check for a public WMS/WMTS or ArcGIS REST endpoint and its terms of use.
  - data.europa.eu: its catalogue API could power "discover sources" search (find WMS/WMTS
    endpoints by keyword) rather than being a single source.
  - freegisdata.rtwilson.com and cogeo.org: curated directories; mine them for further key-less
    WMS/WMTS/COG sources.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `layer-catalog`: seeded sources are verified against the live services (not yet archived).

## Impact

- Seed file grows; startup makes a few more capabilities requests (cached in the catalog).
- Hosts to allow in the `gis-demo` cloud environment for development and the network tests:
  `ows.terrestris.de`, `wms.gebco.net`, `basemap.nationalmap.gov`, `elevation.nationalmap.gov`,
  `services.terrascope.be` (besides the already allowed GIBS and EMODnet hosts).
- Opt-in keyed sources need a credentials design (per-source secrets, never in seeds or URLs
  shared from the workbench).
