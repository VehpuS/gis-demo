# Design

## Decisions

- **deck.gl-community editable layers** for drawing and editing, since they integrate with the
  existing deck.gl view and support all required modes.
- **Annotations stored as GeoJSON features** (style in an `annotation:style` property) so storage,
  sharing and export are the same format. Alternative: custom schema; rejected to keep round-trip lossless.
- **Collections are vector layers** served through the vector-sources tile path, so they work in
  zonal stats and exports for free.
- **Text labels** rendered with TextLayer; Markdown notes rendered in popups, sanitised.

## Risks / Trade-offs

- [No user accounts, anyone with the link can edit] → share links are read-only by default with a
  separate edit token.
