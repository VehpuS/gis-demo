# Spec Delta

## Purpose

Vector sources let the demo show, filter and analyse feature data (points, lines, polygons) from
files and remote services next to raster layers, using the same catalog.

## ADDED Requirements

### Requirement: Vector layers in the catalog
The catalog SHALL hold vector layers with geometry type, attribute schema, bounds, feature count
(when known), licence and attribution, searchable like raster layers.

#### Scenario: Mixed listing
- **WHEN** a client lists catalog layers filtered by the current extent
- **THEN** raster and vector layers both appear, each with its kind and geometry or band info

### Requirement: Register vector sources
The layer server SHALL register vector layers from a remote URL (GeoJSON, GeoParquet, PMTiles, XYZ MVT,
WFS 2.0, OGC API Features) or an uploaded file (GeoJSON, GeoPackage, zipped Shapefile, GeoParquet,
FlatGeobuf) up to a configured size.

#### Scenario: Upload a GeoPackage
- **WHEN** a user uploads a GeoPackage with two layers
- **THEN** both are added to the catalog with their attribute schemas and are viewable on the map

#### Scenario: Unsupported or oversized file
- **WHEN** the upload has an unknown format or exceeds the size limit
- **THEN** it is rejected with a message naming the reason

### Requirement: Vector tiles for every vector layer
The layer server SHALL serve Mapbox Vector Tiles for any vector layer on the XYZ grid, simplifying
geometry by zoom so large layers stay responsive.

#### Scenario: Large building layer
- **WHEN** a client requests tiles of a million-feature building layer at zoom 15
- **THEN** each tile returns within the configured latency budget with only features in that tile

### Requirement: Attribute filtering
Vector tile and feature requests SHALL accept filters on attributes (equals, not-equals, numeric
range, in-list) combined with AND.

#### Scenario: Filter buildings by height
- **WHEN** a client requests tiles with `height >= 20`
- **THEN** only features with height of at least 20 are included

### Requirement: Zonal statistics
The layer server SHALL compute, for each feature of a polygon layer (or a selection), summary statistics
of a raster layer or expression and return them as feature attributes.

#### Scenario: Population per district
- **WHEN** a user requests mean and sum of a population raster over a district layer
- **THEN** each district is returned with its mean and sum values
