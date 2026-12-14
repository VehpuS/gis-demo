# Spec Delta

## Purpose

Map export lets users take the map and its data out of the map workbench as print-quality images,
animations, and standard geospatial files.

## ADDED Requirements

### Requirement: Static image export
Users SHALL export the current map as PNG or JPEG at a chosen pixel size or print size and DPI, with
optional title, legend, scale bar, north arrow and attribution, matching what is on screen.

#### Scenario: High resolution PNG
- **WHEN** the user exports a 4000x3000 PNG with legend and scale bar
- **THEN** the file has that size, all tiles fully loaded, and includes the legend, scale bar and attributions

### Requirement: Animation export
Users SHALL export a timeline range or a camera path as GIF, MP4 or WebM at a chosen size and frame
rate, where each frame is rendered only after its tiles have loaded.

#### Scenario: GIF of flood change
- **WHEN** the user exports 20 daily frames as a GIF
- **THEN** the GIF has 20 complete frames with the date shown on each

### Requirement: Vector data export
Users SHALL export vector layers (filtered or full within the current view or a drawn area),
annotations and query results as GeoJSON, GeoPackage or CSV with coordinates, in WGS84 by default.

#### Scenario: Export filtered buildings
- **WHEN** the user exports a building layer filtered to height >= 20 within the view as GeoJSON
- **THEN** the file contains exactly the matching features in view with their attributes

### Requirement: Raster data export
Users SHALL export a raster layer or expression result for an area as a Cloud Optimized GeoTIFF with
a chosen resolution and CRS, containing values (not colours) where the inputs provide values.

#### Scenario: Export an expression result
- **WHEN** the user exports an NDWI expression over a drawn polygon at 10 m
- **THEN** they receive a COG with NDWI values, nodata outside the polygon, and correct georeferencing

### Requirement: Background jobs and limits
Exports that exceed a size threshold SHALL run as background jobs with progress and cancellation,
and SHALL be rejected with a reason when they exceed configured limits.

#### Scenario: Too large
- **WHEN** a raster export would exceed the maximum pixel count
- **THEN** the request is rejected, suggesting a coarser resolution or smaller area
