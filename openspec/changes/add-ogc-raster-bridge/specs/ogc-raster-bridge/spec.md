# Spec Delta

## Purpose

The OGC raster bridge lets the layer server treat a remote WMS or WMTS layer as a raster source on the
standard Web Mercator XYZ grid, so it can be rendered, cached and computed on like a Terracotta COG.

## ADDED Requirements

### Requirement: Unified XYZ tile endpoint
The layer server SHALL serve 256x256 PNG tiles in Web Mercator for any catalog layer at
`/api/tiles/{layer_id}/{z}/{x}/{y}.png`, regardless of source kind. Layer ids may contain `/` and
`:` and SHALL be accepted unencoded in that position.

#### Scenario: WMS layer as XYZ tile
- **WHEN** a client requests a tile for a WMS layer
- **THEN** the layer server issues a GetMap for the tile's bounds in a CRS the server supports and returns a 256x256 PNG aligned to that tile

#### Scenario: WMTS layer with a non-Mercator tile matrix
- **WHEN** a client requests a tile for a WMTS layer whose only tile matrix set is EPSG:4326
- **THEN** the layer server fetches the covering source tiles, reprojects them, and returns the aligned Mercator tile

#### Scenario: Terracotta layer id with slashes
- **WHEN** a client requests `/api/tiles/tc:dem/glo30/10/524/337.png`
- **THEN** the layer server resolves layer `tc:dem/glo30` at z=10, x=524, y=337

#### Scenario: Tile outside layer bounds
- **WHEN** the requested tile does not intersect the layer bounds
- **THEN** the layer server returns a fully transparent tile without contacting the remote server

### Requirement: Time-aware requests
For layers with a time dimension the tile endpoint SHALL accept a `time` parameter, pass it to the
remote server, and default to the layer's default or latest time when it is omitted.

#### Scenario: Daily GIBS imagery
- **WHEN** a client requests a GIBS layer tile with `time=2024-10-30`
- **THEN** the returned tile shows that day's imagery

#### Scenario: Invalid time
- **WHEN** the requested time is outside the layer's time dimension
- **THEN** the layer server responds with 400 and lists the valid range

### Requirement: Colour-to-value decoding
For a remote layer with a declared colour legend, the bridge SHALL be able to return a value array
for a tile by mapping each pixel colour to its legend value, with unmatched colours masked.

#### Scenario: Decode a paletted product
- **WHEN** compute requests values for a tile of a layer with a declared legend
- **THEN** it receives a masked array of legend values, with no-data and unmatched colours masked

### Requirement: Caching and upstream protection
The bridge SHALL cache fetched tiles per layer, tile and time, SHALL limit concurrent and per-second
requests per remote host, and SHALL return a clearly marked error tile or status when the upstream
fails, without caching failures.

#### Scenario: Repeat request served from cache
- **WHEN** the same tile is requested twice within the cache TTL
- **THEN** the second response is served without contacting the remote server

#### Scenario: Upstream outage
- **WHEN** the remote server returns 5xx or times out
- **THEN** the layer server responds with 502 and a reason, and the next request retries upstream
