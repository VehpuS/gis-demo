# Design

## Context

`terracotta.expressions.evaluate_expression` already does safe AST-checked numpy evaluation with
masks. The raster bridge (add-ogc-raster-bridge) supplies remote tiles and decoded values.

## Goals / Non-Goals

**Goals:**
- Same evaluator and semantics as Terracotta, inputs from anywhere.

**Non-Goals:**
- Focal/neighbourhood operations (slope, convolution) across tile edges; a later change can add
  buffered tile reads.
- Scheduled batch processing or exports to file (possible follow-up).

## Decisions

- **Resolve then evaluate.** A resolver fetches each variable's tile array (Terracotta raster read
  or bridge `values`) concurrently, aligns masks, then hands a dict to Terracotta's evaluator.
  Alternative: extend Terracotta `/compute` itself; rejected because it only sees ingested rasters.
  If evaluator changes are needed (new functions), make them on a fork branch and offer upstream.
- **Bindings in query params as JSON** (`vars={"dem":{"layer":"tc:dem/glo30"}}`) to keep URLs
  self-describing and cacheable; derived layers give short URLs.
- **Area stats by tiles at a chosen zoom** rather than a full-resolution read, so remote and local
  inputs follow one path; zoom caps the work.
- **Expression editor with CodeMirror 6** in the workbench, with a small language mode for the
  allowed functions.
- **Cycle detection** via DFS over derived-layer references at save time.

## Risks / Trade-offs

- [Many variables mean many upstream fetches per tile] → cap variables (default 6), rely on cache.
- [Inputs at different native resolutions] → everything is resampled to the requested tile; document
  that results are zoom-dependent.
