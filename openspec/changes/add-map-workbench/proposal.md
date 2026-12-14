# Proposal

## Why

The demo is only as convincing as what people see. A Deck.gl map workbench turns the catalog, raster
bridge and cross-source compute into something a visitor can explore in a minute: browse layers
from many servers, stack and style them, write an expression, and watch the map update.

## What Changes

- New `frontend/` app (React + TypeScript + Vite + deck.gl 9) behind a reverse proxy that also routes to the layer server
  in production and by Vite in development.
- Catalog browser: search, filter by kind/area/time, layer details with licence and attribution,
  and "add a source" from a capabilities URL.
- Layer stack: add, reorder, toggle, opacity, per-layer styling (colormap, stretch) for value layers.
- Expression editor: variable bindings picked from the catalog, syntax help, live preview layer,
  save as derived layer.
- Time slider for time-enabled layers; swipe comparison between two layers.
- Point inspector and polygon stats panel using the compute query endpoints.
- Map state (view, layer stack, expressions) encoded in the URL for sharing; attribution footer
  listing every visible source.
- Basemap customization: choose from key-less basemap styles (vector and raster, light/dark/satellite),
  toggle label, road and boundary groups, adjust colours and opacity, or load a custom MapLibre style URL.
- Docker Compose setup bringing up backend + built frontend with seed data.

## Capabilities

### New Capabilities
- `map-workbench`: The browser application for discovering, composing, styling, computing on and
  sharing map layers.

### Modified Capabilities

None. Depends on `layer-catalog`, `ogc-raster-bridge` and `cross-source-compute`.

## Impact

- New Node toolchain under `frontend/`; CI job for lint, type check and build.
- A root `docker-compose.yml` runs the demo (Caddy serving the built frontend and routing to the layer server) on one port.
