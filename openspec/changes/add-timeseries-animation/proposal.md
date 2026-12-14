# Proposal

## Why

Many of the best free datasets are time series (daily GIBS imagery, Sentinel-2 revisits, yearly
land cover, surface water history). Watching change unfold, and charting it at a point, is what
turns a map viewer into a research tool.

## What Changes

- A global map timeline that drives every time-enabled layer, expression and annotation together.
- Playback: play/pause, step, loop, speed, and a date range; frames pre-fetched so playback is smooth.
- Time handling per layer: snap to nearest available time, or hold last value, when layers have
  different cadences.
- Temporal expressions: bind a variable to a layer at a relative time (e.g. `t-1y`) so expressions
  like change between two dates work per frame.
- Time series chart: click a point to chart a layer's or expression's value over the time range.
- Terracotta datasets get a time dimension from a configurable key (e.g. a `date` key).

## Capabilities

### New Capabilities
- `timeseries-animation`: Shared timeline, playback, temporal alignment, relative-time bindings and
  point time series charts across layers.

### Modified Capabilities

None (extends `cross-source-compute` and `map-workbench`, not yet archived).

## Impact

- Frontend timeline component and prefetch logic; backend support for relative time bindings and a
  time series query endpoint.
