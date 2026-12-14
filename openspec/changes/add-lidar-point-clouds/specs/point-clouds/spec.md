# Spec Delta

## Purpose

Point cloud support lets users find and view free LiDAR data in 3D alongside raster layers and
measure how point data and rasters agree.

## ADDED Requirements

### Requirement: Point cloud sources
The catalog SHALL hold point cloud layers from COPC files and EPT datasets with bounds, CRS, point
count, available dimensions (classification, intensity, returns, RGB), licence and attribution, and
SHALL find covering tiles for an area via STAC search.

#### Scenario: Find LiDAR for the view
- **WHEN** a user asks for point clouds in the current view over a US city
- **THEN** matching 3DEP tiles are listed and can be added to the map

### Requirement: Streamed 3D rendering
The UI SHALL stream point clouds with level of detail tied to the camera, keeping the browser within
a configurable point budget, and SHALL render them over DEM terrain with draped raster layers.

#### Scenario: Zoom into a dense area
- **WHEN** the user zooms in on a dense point cloud
- **THEN** more detail loads for the visible area while the total rendered points stay within the budget

### Requirement: Point colouring
Users SHALL colour points by elevation, classification, intensity, return number, RGB, or by the
value of any raster layer or expression sampled at the point, with a legend.

#### Scenario: Colour by land cover
- **WHEN** the user colours a point cloud by a land cover raster
- **THEN** each point takes the colour of the land cover class at its location

### Requirement: Profile view
Users SHALL draw a line and see a cross-section of points within a chosen corridor width together
with the values of selected raster layers along the same line.

#### Scenario: Levee profile
- **WHEN** the user draws a line across a river levee with a DEM selected
- **THEN** the profile shows LiDAR ground points and the DEM line on the same distance axis

### Requirement: LiDAR versus DEM comparison
The layer server SHALL compute, for an area, the difference between LiDAR ground-classified points and a
chosen DEM, returning summary statistics and a difference raster for display.

#### Scenario: Validate a global DEM
- **WHEN** the user compares Copernicus GLO-30 against 3DEP ground points over a polygon
- **THEN** they get mean error, RMSE and a coloured difference layer for the area
