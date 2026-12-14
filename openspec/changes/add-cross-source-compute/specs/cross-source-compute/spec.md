# Spec Delta

## Purpose

Cross-source compute lets users write band-math expressions whose inputs are any catalog layers,
local or remote, and see the result as a styled map layer, save it, and query its values.

## ADDED Requirements

### Requirement: Expressions over any catalog layer
The layer server SHALL evaluate an expression for an XYZ tile where each variable is bound to a catalog
layer id, with an optional band index and time, and SHALL return a styled 256x256 PNG.

#### Scenario: COG combined with a remote layer
- **WHEN** a client requests `expr=where(dem < 5, 1, 0) * landcover_water` with `dem` bound to a Terracotta DEM and `landcover_water` bound to a decoded WMS layer
- **THEN** the tile shows the combined result, masked wherever either input is masked

#### Scenario: Variable bound to a non-decodable layer
- **WHEN** a variable is bound to a remote layer without a declared legend
- **THEN** the request fails with 400 explaining that the layer has no values, only imagery

### Requirement: Safe evaluation
Expressions SHALL be limited to the operators, functions and constants allowed by Terracotta's
expression evaluator, SHALL have a bounded length and number of variables, and SHALL time out.

#### Scenario: Disallowed code
- **WHEN** an expression contains an attribute access, import, or unknown function
- **THEN** it is rejected with 400 before any data is fetched

### Requirement: Result styling
The caller SHALL be able to choose a colormap, a stretch range, and optionally discrete class
breaks with colours for the result.

#### Scenario: Classified output
- **WHEN** a client supplies breaks `[0, 0.2, 0.5, 1]` with three colours
- **THEN** each pixel is coloured by the class its value falls in, and masked pixels are transparent

### Requirement: Derived layers
A valid expression with its bindings and styling SHALL be savable as a derived catalog layer with
its own id, usable in the tile endpoint and as a variable in other expressions, with cycles rejected.

#### Scenario: Chained derived layer
- **WHEN** derived layer A is saved and a new expression references A
- **THEN** the new expression evaluates using A's values

#### Scenario: Cycle
- **WHEN** saving a derived layer that would reference itself directly or indirectly
- **THEN** saving fails with an error naming the cycle

### Requirement: Value queries
The layer server SHALL return the expression value and each input's value at a lon/lat, and summary
statistics (count, min, max, mean, std, histogram) over a GeoJSON polygon at a caller-chosen zoom.

#### Scenario: Point query
- **WHEN** a client queries a point inside all inputs
- **THEN** the response lists each variable's value and the result value

#### Scenario: Area too large
- **WHEN** a polygon would need more tiles than the configured limit at the chosen zoom
- **THEN** the request fails with 400 suggesting a lower zoom
