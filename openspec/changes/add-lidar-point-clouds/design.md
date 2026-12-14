# Design

## Context

Rendering is in the browser (deck.gl); heavy analysis (profiles over many tiles, DEM comparison)
is on the backend.

## Goals / Non-Goals

**Goals:** smooth 3D viewing of free LiDAR; meaningful raster correlation.
**Non-Goals:** LiDAR processing pipelines (classification, DTM generation) beyond ground filtering
already in the source data; hosting national-scale point clouds ourselves.

## Decisions

- **Read COPC directly in the browser** (copc.js + range requests) into deck.gl PointCloudLayer with
  our own octree LOD. Alternative: convert to 3D Tiles and use Tile3DLayer; rejected because it needs
  a preprocessing step per dataset. Revisit if performance is poor.
- **EPT (3DEP on AWS) via the same octree loader**, since EPT and COPC share the hierarchy concept.
- **Raster sampling for colouring done on the backend** per point-cloud node (returns a value array
  per node), reusing the compute resolver, so expressions and remote layers work.
- **PDAL** for profiles and DEM comparison, reading only the needed bounds from COPC/EPT.

## Risks / Trade-offs

- [3DEP vertical datums differ from Copernicus DEM (EGM2008)] → apply geoid conversion and state the
  datum in results.
- [Browser memory with large clouds] → hard point budget and node eviction.
- [Non-US coverage] → pick showcase regions with open LiDAR (US 3DEP, Netherlands AHN).
