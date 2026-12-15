# Deploying the demo

The public demo runs on **Google Cloud Run** as one service with two containers, the same pair
`docker-compose.yml` runs locally: Caddy (serves the map workbench, routes `/api` and `/tc`) in
front of the layer server. `.github/workflows/deploy.yml` builds both images, pushes them to
Artifact Registry and deploys `deploy/cloudrun/service.yaml` on every push to `main`.

## Why Cloud Run

Checked December 2026; free tiers change, so re-check before relying on them.

| Option | Fit |
|---|---|
| **Cloud Run** (chosen) | Runs our Docker images as they are (GDAL, rasterio), sidecars mirror compose, scales to zero. Always-free each month: 180,000 vCPU-seconds, 360,000 GiB-seconds, 2 million requests, 1 GiB egress from North America; beyond that it is pay-as-you-go, so it needs a billing account. Set a budget alert. |
| Hugging Face Spaces | Since mid-2026, new Docker Spaces on free CPU hardware need a PRO subscription. |
| Render free | 750 hours a month, sleeps after 15 minutes, about a minute to wake, small instance; fine for a small Node backend later. |
| Koyeb free | One small instance; same use as Render. |
| Fly.io, Railway | No standing free tier. |

Egress is the cost to watch: map tiles are the traffic, and 1 GiB is roughly 30,000 tiles a month.
`maxScale: 2` and the budget alert keep a spike from becoming a large bill.

## State on Cloud Run

The container disk is memory and is wiped when an instance stops, so:

- The image is built with `PREPARE_DATA=1`: the seed catalog and Terracotta metadata are baked in,
  and a cold start needs no network. Seeds that failed at build time are retried at startup.
- Sources a visitor adds last until the instance scales to zero. That is fine for a demo; a later
  change can point `LAYER_SERVER_CATALOG_URL` at Postgres (for example Neon's free plan) if they
  should persist.
- The tile cache is capped at 128 MB (`LAYER_SERVER_TILE_CACHE_SIZE_MB`).
- `LAYER_SERVER_BLOCK_PRIVATE_NETWORKS=true` stops visitors from making the server fetch internal
  addresses (such as the metadata server) through the add-source dialog.

## One-time setup

Needs a Google Cloud project with billing enabled and the `gcloud` CLI. Replace the values in the
first block, then run the rest as is.

```sh
PROJECT_ID=my-layer-studio
REGION=us-central1            # free tier is priced on us-central1
GITHUB_REPO=VehpuS/gis-demo

gcloud config set project "$PROJECT_ID"
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  iamcredentials.googleapis.com sts.googleapis.com

gcloud artifacts repositories create layer-studio --repository-format=docker --location="$REGION"
# Keep only recent images: the layer server image is about 0.8 GB, the free storage 0.5 GB,
# so two kept versions cost roughly 0.15 USD a month.
gcloud artifacts repositories set-cleanup-policies layer-studio --location="$REGION" \
  --policy=<(echo '[{"name":"keep-recent","action":{"type":"Keep"},"mostRecentVersions":{"keepCount":2}},{"name":"delete-old","action":{"type":"Delete"},"condition":{"olderThan":"1d"}}]')

# Deployer identity for GitHub Actions, via Workload Identity Federation (no key file).
gcloud iam service-accounts create github-deployer
SA="github-deployer@$PROJECT_ID.iam.gserviceaccount.com"
for role in roles/run.admin roles/artifactregistry.writer roles/iam.serviceAccountUser; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$SA" --role="$role"
done
gcloud iam workload-identity-pools create github --location=global
gcloud iam workload-identity-pools providers create-oidc github --location=global \
  --workload-identity-pool=github --issuer-uri=https://token.actions.githubusercontent.com \
  --attribute-mapping=google.subject=assertion.sub,attribute.repository=assertion.repository \
  --attribute-condition="assertion.repository == '$GITHUB_REPO'"
POOL=$(gcloud iam workload-identity-pools describe github --location=global --format='value(name)')
gcloud iam service-accounts add-iam-policy-binding "$SA" --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/$POOL/attribute.repository/$GITHUB_REPO"

echo "GCP_WORKLOAD_IDENTITY_PROVIDER=$POOL/providers/github"
echo "GCP_DEPLOY_SERVICE_ACCOUNT=$SA"
```

Then add a budget alert (Billing → Budgets & alerts, for example 5 USD), and in GitHub, under
Settings → Secrets and variables → Actions → **Variables**, add:

| Variable | Value |
|---|---|
| `GCP_PROJECT_ID` | your project id |
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | printed above |
| `GCP_DEPLOY_SERVICE_ACCOUNT` | printed above |
| `GCP_REGION` | optional, default `us-central1` |
| `CLOUD_RUN_SERVICE`, `ARTIFACT_REPOSITORY` | optional, default `layer-studio` |

None of these are secrets. Run the **deploy** workflow from the Actions tab (or push to `main`);
its summary shows the service URL. Until `GCP_PROJECT_ID` is set the workflow is skipped.

## More backends

A second backend (for example a Node service) becomes another container in
`deploy/cloudrun/service.yaml` and another `handle` block in `deploy/Caddyfile`, exactly as in
compose. If it outgrows one service, give it its own Cloud Run service (or a Render/Koyeb free
instance) and point the Caddy route at its URL.
