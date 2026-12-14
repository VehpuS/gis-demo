# Spec Delta

## Purpose

Seeded sources must actually work in the demo.

## ADDED Requirements

### Requirement: Verified seed sources
Every source in the shipped seed file SHALL be reachable without a key, SHALL offer every layer the
seed file names, and SHALL carry licence and attribution; a network test SHALL check this against
the live services.

#### Scenario: Network check
- **WHEN** the network test suite runs in an environment that allows the seed hosts
- **THEN** every seeded layer is present in the catalog after startup

#### Scenario: Layer renamed upstream
- **WHEN** a service stops offering one of its seeded layers
- **THEN** startup imports the source's other layers and logs the missing one
