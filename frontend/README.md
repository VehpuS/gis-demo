# Map workbench (frontend)

The browser app where you browse the layer catalog, add WMS/WMTS sources, stack and style layers,
compare two layers with a swipe, customize the basemap and share the whole view as a link.
React + TypeScript + Vite, deck.gl 9 interleaved into a MapLibre basemap.

## Run

```sh
cd frontend
npm install
npm run dev          # http://localhost:5173, proxies /api and /tc to http://127.0.0.1:8000
```

Start the layer server first (`layer-server serve`, see `../backend/README.md`). Point the dev proxy
elsewhere with `LAYER_SERVER_URL=http://host:port npm run dev`.

## Check

```sh
npm run lint && npm run typecheck
npm test                       # component and unit tests (vitest, jsdom)
npx playwright test            # browser tests against a mocked backend; starts its own dev server
```

The browser tests mock every backend and basemap request, so they run offline. They check that
deck.gl draws tiles, that styling and time reach tile URLs, swipe, basemap controls, URL sharing
and the demo tour.

## Notes

- deck.gl is pinned to one minor (`~9.4`) because the annotation work will use
  `@deck.gl-community/editable-layers`, which tracks deck.gl minors.
- maplibre-gl stays on 5.x: `@deck.gl/mapbox` 9.4 reads `map.transform`, which MapLibre 6 no
  longer exposes, so interleaved rendering fails on 6.
- The frontend only talks to `/api` and `/tc` on its own origin. In production Caddy routes them
  (`../deploy/Caddyfile`); in development the Vite proxy does.
- Basemap providers need no API key: OpenFreeMap vector styles (with a dark theme) and NASA GIBS
  Blue Marble imagery, or any custom MapLibre style URL.
