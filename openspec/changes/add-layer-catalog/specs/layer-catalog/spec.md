# Spec Delta

## Purpose

The layer catalog is the single registry of every raster layer the layer server can show, whether
served by Terracotta or by a remote WMS/WMTS server, with the metadata needed to display,
attribute and compute on it.

## ADDED Requirements

### Requirement: Unified layer records
The catalog SHALL describe every layer with the same record shape regardless of source: a stable
id, title, abstract, source kind (`terracotta`, `wms` or `wmts`), geographic bounds in WGS84,
supported CRSs, optional time dimension (list or range of instants), optional value range and
unit, licence, and attribution text.

#### Scenario: Terracotta and WMTS layers side by side
- **WHEN** a client lists the catalog after a Terracotta dataset and a WMTS layer are registered
- **THEN** both appear with the same fields, distinguished only by `source_kind` and connection details

### Requirement: Register an OGC source from capabilities
The catalog SHALL accept a WMS (1.1.1 or 1.3.0) or WMTS (1.0.0) capabilities URL, list the layers
it offers, and import the layers the caller selects, filling title, bounds, CRSs, formats, styles,
tile matrix sets and time dimension from the document.

#### Scenario: Import selected WMTS layers
- **WHEN** a caller submits a valid WMTS capabilities URL and selects two of its layers
- **THEN** exactly those two layers are added to the catalog with metadata taken from the document

#### Scenario: Unreachable or invalid capabilities
- **WHEN** the capabilities URL times out, returns a non-2xx status, or is not a valid document
- **THEN** registration fails with a clear error naming the cause, and the catalog is unchanged

### Requirement: Terracotta datasets appear automatically
The catalog SHALL include every dataset in the connected Terracotta database as a layer, and SHALL
reflect datasets added or removed since the last refresh.

#### Scenario: New dataset ingested
- **WHEN** a dataset is ingested into Terracotta and the catalog is refreshed
- **THEN** a matching `terracotta` layer appears with bounds and value range from Terracotta metadata

### Requirement: Search and filter
The catalog SHALL support filtering layers by free-text (title and abstract), source kind, a
bounding box intersecting the layer bounds, and presence of a time dimension.

#### Scenario: Spatial filter
- **WHEN** a client searches with a bounding box over the Netherlands
- **THEN** only layers whose bounds intersect that box are returned

### Requirement: Attribution is mandatory
Every remote layer SHALL carry licence and attribution text; registration without them SHALL use
the capabilities document's values or fail if none are available and none are supplied.

#### Scenario: Missing attribution
- **WHEN** a source is registered whose capabilities lack attribution and the caller supplies none
- **THEN** registration is rejected with an error asking for licence and attribution

### Requirement: Curated default sources
On first start the layer server SHALL load a curated seed list of free, key-less sources so the demo is
useful without configuration, and SHALL not duplicate them on later starts.

#### Scenario: Fresh install
- **WHEN** the layer server starts against an empty catalog
- **THEN** the seed layers are present and each one resolves to a reachable source
