# Spec Delta

## Purpose

The map workbench is the browser application where users discover layers from all catalog sources,
compose and style them on a map, compare them over time and side by side, and share what they built.

## ADDED Requirements

### Requirement: Catalog browsing
The UI SHALL let users search and filter catalog layers by text, source kind, current map extent
and time support, and show each layer's description, source, licence and attribution.

#### Scenario: Filter by map extent
- **WHEN** the user enables "only layers in view" and pans to another continent
- **THEN** the list updates to layers whose bounds intersect the new view

### Requirement: Add a remote source
The UI SHALL let users paste a WMS or WMTS capabilities URL, preview its layers, and import selected
ones, showing any registration error returned by the backend.

#### Scenario: Import from GIBS
- **WHEN** the user pastes the GIBS WMTS capabilities URL and selects a layer
- **THEN** the layer appears in the catalog and can be added to the map

### Requirement: Layer stack and styling
The UI SHALL let users add, remove, reorder, hide and set opacity on map layers, and for value
layers choose colormap and stretch with a visible legend.

#### Scenario: Restyle a DEM
- **WHEN** the user changes a DEM layer's colormap and stretch
- **THEN** the map and legend update without reloading the page

### Requirement: Time and comparison
The UI SHALL show a time slider for time-enabled layers and a swipe control to compare any two
layers side by side.

#### Scenario: Step through days
- **WHEN** the user moves the time slider on a daily layer
- **THEN** the layer shows imagery for the selected day

### Requirement: Shareable state and attribution
The UI SHALL encode view, layer stack and styles in the URL so that opening the URL
restores the same map, and SHALL always show attribution for every visible source.

#### Scenario: Open a shared link
- **WHEN** another person opens a copied workbench URL
- **THEN** they see the same view, layers and styles, with attributions shown

### Requirement: Basemap customization
Users SHALL choose a basemap from a list of key-less providers (including light, dark and satellite),
toggle groups of basemap features (labels, roads, boundaries, buildings), adjust basemap opacity and
colour theme, or supply a custom MapLibre style URL, and the choice SHALL be part of the shared URL state.

#### Scenario: Hide basemap labels
- **WHEN** the user turns off basemap labels
- **THEN** place labels disappear while data layers and the rest of the basemap stay visible

#### Scenario: Custom style URL
- **WHEN** the user enters a valid MapLibre style URL
- **THEN** the basemap switches to it, and an invalid URL shows an error and keeps the previous basemap
