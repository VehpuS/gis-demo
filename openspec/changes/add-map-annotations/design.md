# Design

## Decisions

- **`@deck.gl-community/editable-layers` for drawing and editing.** It is the maintained
  successor to nebula.gl inside the vis.gl community repo. Checked 2026-12-14: version 9.4.10
  (released 2026-11-02) declares peer dependencies on `@deck.gl/*` `~9.4.1` and `@luma.gl/*`
  `~9.4.2`, so it supports deck.gl 9. The tilde range means the map workbench pins deck.gl to the
  same 9.4 minor and bumps both together.
- **Our own interaction modes on top of it.** The workbench never uses the library's modes
  directly. Each tool (point, line, polygon, rectangle, circle, measure, text) is a class in
  `frontend/src/annotations/modes/` that extends or composes a library mode, so bug fixes,
  snapping and custom interactions live in our code. If a fix belongs in the library, it goes
  upstream as a PR to deck.gl-community and our subclass carries it until a release includes it.
  Forking or patching the package (patch-package) is the last resort.
- **Alternative considered: Terra Draw.** Well maintained and framework-agnostic, but it renders
  through the map library adapter (MapLibre, Leaflet, Google Maps), not as deck.gl layers. Drawn
  features would sit outside the deck.gl layer stack, so picking, z-order with data layers, the
  3D view and image export would each need special handling. Rejected for that reason.
- **Annotations stored as GeoJSON features** (style in an `annotation:style` property) so storage,
  sharing and export are the same format. Alternative: custom schema; rejected to keep round-trip lossless.
- **Collections are vector layers** served through the vector-sources tile path, so they work in
  zonal stats and exports for free.
- **Text labels** rendered with TextLayer; Markdown notes rendered in popups, sanitised.

## Risks / Trade-offs

- [editable-layers lags a deck.gl release] → the deck.gl pin waits for it; our modes isolate the
  rest of the app from its API so a swap stays contained to `annotations/`.

- [No user accounts, anyone with the link can edit] → share links are read-only by default with a
  separate edit token.
