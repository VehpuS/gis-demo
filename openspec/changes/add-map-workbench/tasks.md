# Tasks

## 1. App skeleton

- [ ] 1.1 Scaffold `frontend/` (Vite, React, TS, ESLint) with deck.gl + MapLibre basemap; verify `npm run build` and a Playwright smoke test that the map renders
- [ ] 1.2 Add a docker compose file with the layer server and a Caddy reverse proxy that serves the built app and routes `/api` and `/tc`; verify `docker compose up` serves the UI and both APIs on one port

## 2. Catalog and sources

- [ ] 2.1 Catalog browser with text, kind, extent and time filters and layer details; verify with component tests against mocked API
- [ ] 2.2 Add-source dialog (capabilities URL, preview, import, errors); verify import flow in a Playwright test against a mocked backend

## 3. Layer stack and styling

- [ ] 3.1 Layer stack with add, remove, reorder, visibility, opacity; verify with component tests
- [ ] 3.2 Colormap and stretch controls with legend for value layers; verify the tile URL changes and the legend renders

## 4. Expressions

- [ ] 4.1 CodeMirror expression editor with variable binding picker and backend validation messages; verify invalid input shows error and keeps prior result
- [ ] 4.2 Live result layer and save-as-derived-layer; verify saved layer appears in the catalog

## 5. Time, comparison, inspection

- [ ] 5.1 Time slider for time-enabled layers; verify tile URLs carry the selected time
- [ ] 5.2 Swipe comparison between two layers; verify visually with a Playwright screenshot
- [ ] 5.3 Point inspector and polygon stats with histogram; verify against mocked query responses

## 6. Basemap

- [ ] 6.1 Basemap picker with key-less providers, feature-group toggles, opacity and theme, and custom style URL; verify label toggle and invalid-URL handling in Playwright

## 7. Sharing and polish

- [ ] 7.1 URL state encoding and restore; verify round-trip in a Playwright test
- [ ] 7.2 Attribution footer for visible sources and a guided "demo tour" preset; verify every visible layer's attribution is listed
- [ ] 7.3 Add frontend lint, type check and build to CI; verify the workflow passes on the PR
