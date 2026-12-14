# Proposal

## Why

LiDAR in 3D next to rasters is one of the most striking things a web GIS demo can show, and it opens
real research questions: how well does a 30 m global DEM match 1 m LiDAR ground, what does canopy
height look like against land cover, where do flood masks miss levees visible in the point cloud.

## What Changes

- Point cloud layers in the catalog, streamed from Cloud Optimized Point Cloud (COPC) and Entwine
  (EPT) sources, starting with USGS 3DEP (AWS Open Data, Planetary Computer COPC) and, where
  available, national programmes such as the Dutch AHN.
- 3D view mode in the map workbench: terrain from a DEM, raster layers draped on it, point clouds rendered
  with level of detail.
- Point colouring by elevation, classification, intensity, return number, or by sampling any raster
  layer or expression at each point.
- Correlation tools: elevation profile along a line showing points and raster values together, and
  a difference summary between LiDAR ground points and a chosen DEM over an area.
- STAC search for point cloud tiles covering the current view.

## Capabilities

### New Capabilities
- `point-clouds`: Discovering, streaming, rendering and analysing LiDAR point clouds together with
  raster layers in 2D and 3D.

### Modified Capabilities

None (extends `layer-catalog` and `map-workbench`, not yet archived).

## Impact

- Frontend: deck.gl PointCloudLayer and TerrainLayer, a COPC reader in the browser.
- Backend: PDAL (Python bindings) for profiles and DEM comparison; STAC client.
