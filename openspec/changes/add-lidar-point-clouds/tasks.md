# Tasks

## 1. Sources

- [ ] 1.1 Add point cloud layer kind to the catalog and STAC search for 3DEP COPC; verify search over a fixture bbox returns tiles
- [ ] 1.2 Register EPT datasets (USGS 3DEP on AWS); verify metadata parsing from a recorded `ept.json`

## 2. 3D rendering

- [ ] 2.1 Add 3D view with DEM TerrainLayer and draped raster layers; verify with a Playwright screenshot
- [ ] 2.2 COPC/EPT octree streaming into PointCloudLayer with point budget and eviction; verify budget holds in a scripted zoom test
- [ ] 2.3 Colouring by dimensions and by sampled raster values with legend; verify colours against fixture points

## 3. Analysis

- [ ] 3.1 Profile endpoint (PDAL corridor crop + raster sampling) and profile chart; verify against a fixture COPC
- [ ] 3.2 LiDAR vs DEM comparison with datum handling, stats and difference layer; verify RMSE on a synthetic case with known offset

## 4. Docs

- [ ] 4.1 Document sources, datums and limits in `backend/README.md`; verify the showcase example loads
