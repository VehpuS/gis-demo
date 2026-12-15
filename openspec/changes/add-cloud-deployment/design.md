# Design

## Platform

Checked 2026-12-15 (details and sources in `docs/deploy.md`):

- **Cloud Run** runs our images unchanged (GDAL, rasterio), supports sidecars so production has the
  same two-container shape as compose, scales to zero, and its always-free monthly allowance
  (180k vCPU-s, 360k GiB-s, 2M requests, 1 GiB North America egress) covers a quiet demo. It needs
  a billing account; a budget alert and `maxScale: 2` cap the risk.
- Hugging Face Spaces no longer offers free Docker Spaces to new projects (mid-2026). Render and
  Koyeb free instances sleep and are small; good for a later light Node backend, not for GDAL.
- The frontend stays behind Caddy on the same origin rather than on a separate static host, so it
  keeps reaching backends by path with no CORS or per-environment URLs.

## Service shape

`deploy/cloudrun/service.yaml`: `proxy` (Caddy, ingress, port 8080, 256 MiB) depends on
`layer-server` (sidecar, localhost:8000, 1 GiB, TCP startup probe). The Caddyfile already takes the
backend address from `LAYER_SERVER`, so the same image works in compose (`layer-server:8000`) and
Cloud Run (`localhost:8000`).

## State

Cloud Run's filesystem is in memory and per instance:

- Seed data is baked at image build time (`PREPARE_DATA=1` runs `layer-server prepare-data`, which
  runs the normal startup once). Startup then finds every seed "already present". Seeds that could
  not be reached during the build are retried at startup, as before.
- Visitor-added sources live until the instance stops. Acceptable for a demo; Postgres later if not.
- Tile cache capped (128 MB) because it counts against memory.

## Outbound request guard

The add-source dialog makes the server fetch a URL the visitor typed, and later tiles from that
service. On a cloud host that could reach the metadata server or other internal endpoints. An httpx
transport wrapper resolves each request's host (every redirect hop goes through it too) and refuses
non-global addresses. It is a setting, off by default so local development can still add a WMS on
localhost, and on in the Cloud Run service. A host that changes its DNS answer between our check and
httpx's connect could bypass it; acceptable for a demo, and the metadata server additionally
requires a `Metadata-Flavor` header we never send.

## CI/CD

GitHub Actions authenticates with Workload Identity Federation (no key file), builds and pushes
`layer-server:<sha>` and `proxy:<sha>`, substitutes them into the service YAML with `envsubst`,
runs `gcloud run services replace`, grants public invoke, and curls `/`, `/api/layers` and
`/tc/keys`. Every value comes from repository variables, so the job is skipped (green) until they
are set. Pull requests do not deploy; preview environments can come later if wanted.
