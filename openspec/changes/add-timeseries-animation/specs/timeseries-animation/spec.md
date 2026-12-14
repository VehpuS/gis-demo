# Spec Delta

## Purpose

Time series animation lets users move through time across all time-enabled layers at once, play
change as an animation, and chart values over time at a location.

## ADDED Requirements

### Requirement: Shared timeline
The map workbench SHALL have one current map time that applies to every visible time-enabled layer,
expression and annotation, with the timeline range covering the union of their time extents.

#### Scenario: Two layers move together
- **WHEN** the user moves the timeline with two daily layers visible
- **THEN** both layers update to the same date

### Requirement: Playback
Users SHALL play, pause, step forward and back, loop, set speed and restrict the range, and playback
SHALL pre-fetch upcoming frames so frames are not shown until their visible tiles have loaded.

#### Scenario: Smooth playback
- **WHEN** the user plays 30 daily frames at 2 frames per second
- **THEN** each frame is shown complete, waiting for tiles rather than showing partial frames

### Requirement: Temporal alignment
Each layer SHALL use a configurable rule (nearest available time, or latest time not after the map
time) when the map time is not one of its available times, and SHALL indicate the time actually shown.

#### Scenario: Monthly layer with daily layer
- **WHEN** the map time is the 15th of a month and a layer has monthly times on the 1st
- **THEN** with "latest not after" the layer shows the 1st of that month and labels it

### Requirement: Relative-time bindings
Expression variables SHALL accept a time offset relative to the map time (days, months, years).

#### Scenario: Year-on-year change
- **WHEN** an expression is `ndvi_now - ndvi_prev` with `ndvi_prev` bound at `t-1y`
- **THEN** every frame shows the change from the same date one year earlier

### Requirement: Point time series
Users SHALL click a location to chart a layer's or expression's values over the timeline range, and
export the series as CSV.

#### Scenario: Chart a pixel
- **WHEN** the user clicks a location with a time-enabled layer selected
- **THEN** a chart shows its values at each available time in the range, and the current frame is marked
