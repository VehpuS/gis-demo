# Design

## Decisions

- **Timeline state in the global store**, layers derive their effective time from it plus their
  alignment rule. Keeps URL sharing and exports consistent.
- **Frame prefetch** by building the next N frames' deck.gl TileLayers off-screen (visible=false)
  and advancing only when their tiles report loaded.
- **Time series endpoint on the backend** that samples a point across times in parallel through the
  compute resolver, capped by a maximum number of times per request.
- **Terracotta time from keys**: a configured key with ISO dates becomes the layer's time dimension.

## Risks / Trade-offs

- [Many frames times many tiles overload remote servers] → frame count cap and cache; warn in UI.
