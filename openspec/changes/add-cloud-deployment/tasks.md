# Tasks

## 1. Layer server hardening

- [x] 1.1 Outbound guard (`block_private_networks`) as an httpx transport covering redirects; verify with unit tests for address classes, redirects and the add-source API
- [x] 1.2 Tile cache size setting; verify the cache gets the limit
- [x] 1.3 `layer-server prepare-data` and the `PREPARE_DATA` image build argument; verify a built image lists the seeded COG layers with seeds disabled at startup

## 2. Cloud Run

- [x] 2.1 `deploy/cloudrun/service.yaml` with Caddy ingress and layer-server sidecar, scale to zero, max 2 instances, guard and cache settings on
- [x] 2.2 `deploy.yml` workflow: WIF auth, build, push, deploy, public invoke, smoke test; skipped without variables
- [x] 2.3 `docs/deploy.md`: platform comparison, one-time setup, variables, state and cost notes
- [ ] 2.4 One-time Google Cloud setup and repository variables (Moshe); verify the first deploy run passes its smoke test and the URL serves the demo
- [ ] 2.5 Add the live URL to the README

## 3. Later (only if needed)

- [ ] 3.1 Persist visitor-added sources in Postgres (for example Neon free plan) via `LAYER_SERVER_CATALOG_URL`; verify the catalog works on Postgres in CI
