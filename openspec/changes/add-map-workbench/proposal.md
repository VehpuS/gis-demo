# Proposal

## Why

The demo is only as convincing as what people see. A Deck.gl map workbench turns the catalog, raster
bridge (and later cross-source compute) into something a visitor can explore in a minute: browse layers
from many servers, stack and style them, and compare them over time.

## What Changes

- New `frontend/` app (React + TypeScript + Vite + deck.gl 9) behind a reverse proxy that also
  routes to the layer server; Vite's dev server proxies the same paths in development.
- Catalog browser: search, filter by kind/area/time, layer details with licence and attribution,
  and "add a source" from a capabilities URL.
- Layer stack: add, reorder, toggle, opacity, per-layer styling (colormap, stretch) for value layers.
- Time slider for time-enabled layers; swipe comparison between two layers.
- Map state (view, layer stack, styles) encoded in the URL for sharing; attribution footer
  listing every visible source.
- Basemap customization: choose from key-less basemap styles (vector and raster, light/dark/satellite),
  toggle label, road and boundary groups, adjust colours and opacity, or load a custom MapLibre style URL.
- Docker Compose setup bringing up backend + built frontend with seed data.

## Capabilities

### New Capabilities
- `map-workbench`: The browser application for discovering, composing, styling, comparing and
  sharing map layers.

### Modified Capabilities

None. Depends on `layer-catalog` and `ogc-raster-bridge`. Expression editing and value inspection
are added to this capability by `add-cross-source-compute`, so the workbench ships in phase 1.

## Impact

- New Node toolchain under `frontend/`; CI job for lint, type check and build.
- A root `docker-compose.yml` runs the demo (Caddy serving the built frontend and routing to the layer server) on one port.
