# Proposal

## Why

A demo is only convincing if people can open it. Moshe asked (2026-12-15) to bring deployment
into the roadmap as early as possible, on a free tier. Phase 1 (catalog, bridge, workbench) is the
first thing worth showing, so deployment lands right after it, and every later change ships to the
live demo as it merges.

## What Changes

- Deploy to Google Cloud Run: one service, Caddy as the ingress container and the layer server as
  a sidecar, mirroring `docker-compose.yml`. Scale to zero, at most 2 instances.
- `deploy.yml` workflow: on push to `main` (and on demand) build both images, push to Artifact
  Registry, deploy, smoke-test. Keyless auth via Workload Identity Federation; skipped until the
  repository variables exist.
- Harden the layer server for public use:
  - `LAYER_SERVER_BLOCK_PRIVATE_NETWORKS`: refuse outbound requests (redirects included) to
    loopback, private, link-local and other non-public addresses.
  - `LAYER_SERVER_TILE_CACHE_SIZE_MB`: cap the tile cache, since Cloud Run's disk is memory.
- `layer-server prepare-data` and the `PREPARE_DATA=1` image build argument bake the seeded catalog
  into the image, so cold starts need no network.
- `docs/deploy.md`: platform comparison, one-time Google Cloud setup, repository variables.

## Capabilities

### New Capabilities
- `deployment`: the public demo is built and deployed from `main` automatically.

### Modified Capabilities
- `layer-catalog`: optional guard against fetching non-public addresses.

## Impact

- Needs a Google Cloud project with billing (free tier covers a quiet demo; set a budget alert)
  and four repository variables. Nothing secret is stored in GitHub.
- Visitor-added sources are lost when the instance scales to zero. Persisting them (Postgres, for
  example Neon's free plan) is left for later, when there is a reason to keep them.
