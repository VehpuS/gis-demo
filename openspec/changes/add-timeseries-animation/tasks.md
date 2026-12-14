# Tasks

## 1. Time model

- [ ] 1.1 Time dimension from Terracotta keys and alignment rules per layer; verify with unit tests over mixed cadences
- [ ] 1.2 Relative-time bindings in compute; verify a `t-1y` expression against fixtures

## 2. Timeline and playback

- [ ] 2.1 Shared timeline component driving all time-enabled layers; verify in Playwright
- [ ] 2.2 Playback with prefetch and complete-frame rule; verify no partial frames in a scripted run with delayed tiles

## 3. Time series

- [ ] 3.1 Point time series endpoint with time cap and CSV export; verify values against fixtures
- [ ] 3.2 Time series chart synced with the current frame; verify the marker follows playback
