# Tasks

## 1. Backend

- [ ] 1.1 Collection storage and CRUD endpoints with read-only and edit tokens; verify with API tests
- [ ] 1.2 Expose collections as vector layers in the catalog; verify they tile through the vector path

## 2. Drawing and editing

- [ ] 2.1 Add `@deck.gl-community/editable-layers` at the workbench's deck.gl minor and our own mode classes in `frontend/src/annotations/modes/` wrapping it; verify the app builds and a mode renders in a component test
- [ ] 2.2 Drawing modes with measurement readouts; verify each mode in Playwright
- [ ] 2.3 Properties panel, styling, undo/redo, snapping; verify undo/redo sequence in component tests
- [ ] 2.4 Time-ranged visibility tied to the map time; verify with a scripted time change

## 3. Sharing and exchange

- [ ] 3.1 Share links and GeoJSON import/export round-trip; verify equality after round-trip
