# Layer Studio roadmap

Suggested order for applying the OpenSpec changes. Each phase is usable on its own.

| Phase | Change | Depends on |
|---|---|---|
| 1 | `add-layer-catalog` | none |
| 1 | `add-ogc-raster-bridge` | catalog |
| 1 | `add-map-workbench` (incl. basemap customization) | catalog, bridge |
| 1 | `add-cloud-deployment` (Cloud Run, deploy on every merge to main) | workbench |
| 2 | `add-cross-source-compute` (incl. expression editor and inspector UI) | catalog, bridge, workbench |
| 2 | `add-vector-sources` | catalog, compute (for zonal stats) |
| 3 | `add-timeseries-animation` | compute, frontend |
| 3 | `add-map-annotations` | vector sources, frontend |
| 3 | `add-map-export` | frontend, compute, vector sources, timeseries (for animations) |
| 4 | `add-lidar-point-clouds` | catalog, compute, frontend |
| any | `add-more-catalog-sources` (more seeds, verification, keyed-source investigations) | catalog, bridge |

Phase 1 is the first demoable milestone: browse free WMS/WMTS and COG layers and stack them on a
Deck.gl map with a custom basemap. It ends with the public deployment, so every later change goes
live as it merges.

## Terracotta changes

None of the changes above need edits to Terracotta. If one turns out to, follow
`docs/terracotta-fork.md`: branch the fork, pin the demo to that commit, open the upstream PR, and
note it in the change's design.md.
