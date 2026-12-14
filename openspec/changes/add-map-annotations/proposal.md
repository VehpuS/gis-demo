# Proposal

## Why

Research and storytelling need people to mark things on the map: a burn scar outline, a note on a
suspicious DEM artefact, an arrow to a flooded road. Annotations also give the export and sharing
features something personal to carry.

## What Changes

- Drawing tools: point, line, polygon, rectangle, circle, freehand, and text labels.
- Annotation properties: title, note (Markdown), colour, stroke, fill, icon, and optional time.
- Edit, move, delete, undo/redo; snapping to visible vector features.
- Annotations stored as named collections in the layer server, listed in the catalog as vector
  layers, shareable by link and exportable as GeoJSON.
- Measurement readouts (length, area, bearing) while drawing.

## Capabilities

### New Capabilities
- `map-annotations`: Creating, editing, storing, sharing and measuring user annotations on the map.

### Modified Capabilities

None.

## Impact

- Frontend: `@deck.gl-community/editable-layers` (the nebula.gl successor) wrapped in our own
  interaction modes, plus a properties panel.
- Backend: annotation collection storage and endpoints.
