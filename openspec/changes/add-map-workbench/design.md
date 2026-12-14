# Design

## Context

Backend APIs come from the three preceding changes. Terracotta's legacy preview client stays as is.

## Goals / Non-Goals

**Goals:**
- Fast, polished single-page app that shows off Deck.gl and the backend in one minute.

**Non-Goals:**
- Authentication, multi-user editing, mobile-first layout (should still be usable on tablets).
- 3D terrain and point clouds; covered by add-lidar-point-clouds.
- Full timeline playback; covered by add-timeseries-animation (this change ships a basic time slider).

## Decisions

- **deck.gl 9 (pinned to one minor, 9.4 as of 2026-12) with MapLibre basemap** (`@deck.gl/mapbox` interleaved mode) using a free basemap
  style (OpenFreeMap or similar) so labels sit above data layers. Alternative: pure Deck.gl with a
  raster basemap; rejected because vector labels look much better in a demo.
- **TileLayer + BitmapLayer** for every layer server tile URL, since the backend unifies all sources to XYZ.
- **State in one store (Zustand)** serialised to the URL hash (compressed JSON) for sharing.
- **Expression editor with CodeMirror 6** and a small language mode for the allowed functions.
- **Swipe** via two Deck.gl views sharing a view state with a draggable clip boundary.
- **Basemap groups via MapLibre style layer metadata.** Feature groups map to style layer id
  patterns per provider; colour themes adjust paint properties at runtime.
- **Reverse proxy in front of all services.** Compose runs Caddy, which serves the built `dist/`
  and routes `/api` and `/tc` to the layer server. The frontend reads backend base URLs from one
  config module, so adding another service (for example a Node backend) is a new proxy route and
  config entry, not a change to the layer server. Alternative: serve `dist/` from the layer
  server; rejected because it ties the UI to one backend.

## Risks / Trade-offs

- [Long URLs for complex stacks] → compress state; derived layers give short ids.
- [Basemap provider changes terms] → basemap URL is configurable; default to a key-less provider.
