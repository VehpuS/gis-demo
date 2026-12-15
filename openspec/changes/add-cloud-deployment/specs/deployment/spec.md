# Deployment

## Purpose

The demo is publicly reachable and stays in step with `main`, at no cost for normal demo traffic.

## ADDED Requirements

### Requirement: Automatic deployment from main
Every push to `main` SHALL build the layer server and proxy images and deploy them as one public
service, then check that the UI, `/api` and `/tc` answer.

#### Scenario: Push to main
- **WHEN** a change is merged to `main` and the deployment variables are configured
- **THEN** the deploy workflow publishes the new images and the service URL serves the new version

#### Scenario: Not configured
- **WHEN** the deployment variables are not set (for example in a fork)
- **THEN** the deploy job is skipped and does not fail

### Requirement: Same shape as local
The deployed service SHALL run the same two images as `docker-compose.yml`, with the frontend
reaching backends only by path on its own origin.

#### Scenario: Paths
- **WHEN** a browser loads the deployed URL
- **THEN** the map workbench loads, and `/api/...` and `/tc/...` on the same origin reach the layer server

### Requirement: Fast cold start
A new instance SHALL serve the seeded catalog without fetching the seed sources first.

#### Scenario: Scaled from zero
- **WHEN** a request arrives and no instance is running
- **THEN** the seeded layers are listed from data baked into the image

### Requirement: Bounded cost
The service SHALL scale to zero when idle, run at most two instances, and cap the tile cache size.

#### Scenario: Traffic spike
- **WHEN** many visitors arrive at once
- **THEN** no more than two instances run
