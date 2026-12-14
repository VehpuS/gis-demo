# Spec Delta

## Purpose

Map annotations let users draw, label and describe features on the map, keep them in named
collections, and share or export them.

## ADDED Requirements

### Requirement: Drawing tools
Users SHALL draw points, lines, polygons, rectangles, circles, freehand shapes and text labels, with
live length, area and bearing readouts.

#### Scenario: Draw a polygon
- **WHEN** the user draws a polygon around an area
- **THEN** the shape appears with its area shown, and is selected for editing

### Requirement: Annotation properties and editing
Each annotation SHALL have a title, Markdown note, style (colour, stroke, fill, icon) and optional
time, and users SHALL be able to edit geometry and properties, delete, and undo or redo changes.

#### Scenario: Undo a move
- **WHEN** the user moves a vertex and presses undo
- **THEN** the vertex returns to its previous position

### Requirement: Collections and persistence
Annotations SHALL belong to named collections stored by the backend, appear in the catalog as vector
layers, and survive page reloads.

#### Scenario: Reload
- **WHEN** the user reloads the page after creating annotations
- **THEN** the collection and its annotations are restored

### Requirement: Sharing and GeoJSON round-trip
Collections SHALL be shareable by link and exportable to and importable from GeoJSON, preserving
geometry, properties and style.

#### Scenario: Round-trip
- **WHEN** a collection is exported to GeoJSON and imported again
- **THEN** the imported annotations match the originals in geometry, properties and style

### Requirement: Time-aware annotations
Annotations with a time SHALL be shown only when the map's current time is within their time range.

#### Scenario: Animation playback
- **WHEN** a time series animation passes an annotation's time range
- **THEN** the annotation appears during that range and hides outside it
