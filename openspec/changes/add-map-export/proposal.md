# Proposal

## Why

A demo is shared through what people can take away: a crisp map image for a paper, a GIF of change
for a talk, and data (GeoJSON, GeoTIFF, CSV) for further analysis. Good exports also prove the
pipeline is real, not just pixels on screen.

## What Changes

- Static image export (PNG, JPEG) of the current map at a chosen size and DPI, with optional title,
  legend, scale bar, north arrow and attribution block.
- Animation export (GIF, MP4/WebM) of a timeline range or a camera fly-through, rendered frame by
  frame so every frame is complete.
- Data export: vector layers, annotations and query results as GeoJSON (also GeoPackage, CSV);
  raster layers and expression results for an area as Cloud Optimized GeoTIFF at a chosen resolution.
- Exports respect the current view, styles and time; long exports run as background jobs with progress.

## Capabilities

### New Capabilities
- `map-export`: Exporting the current map as images and animations, and layers and results as
  standard geospatial data files.

### Modified Capabilities

None.

## Impact

- Frontend: offscreen high-resolution rendering, GIF/video encoding (gifenc, WebCodecs/ffmpeg.wasm).
- Backend: job runner for raster/vector exports, rasterio/pyogrio writers.
