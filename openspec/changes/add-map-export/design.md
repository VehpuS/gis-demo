# Design

## Decisions

- **Images and animations rendered in the browser** from deck.gl with an offscreen canvas at the
  target size, waiting on tile load events per frame. Server-side headless rendering is the
  alternative; rejected for now to avoid duplicating the renderer. Overlays (legend, scale bar) drawn
  onto the same canvas.
- **GIF via gifenc, video via WebCodecs** with ffmpeg.wasm fallback.
- **Data exports on the backend** as jobs: rasterio for COG (reusing the compute resolver at native
  or chosen resolution), pyogrio for GeoJSON/GeoPackage.
- **Simple in-process job queue** (thread pool + status table) for the demo; swappable later.

## Risks / Trade-offs

- [Browser canvas size limits] → cap image size per browser, tile the render if needed.
- [Remote WMS/WMTS licences may restrict redistribution] → include attribution in every export and
  warn when a source's licence restricts it.
