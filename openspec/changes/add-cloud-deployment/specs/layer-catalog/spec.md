# Spec Delta

## Purpose

A public layer server must not become a way into the network it runs on.

## ADDED Requirements

### Requirement: Public-only outbound requests
When `block_private_networks` is enabled, the layer server SHALL refuse every outbound request,
including redirect targets, whose host resolves to a loopback, private, link-local, shared,
multicast or otherwise non-global address, and SHALL explain the refusal in the error.

#### Scenario: Metadata server
- **WHEN** a visitor registers a source at `http://169.254.169.254/...` on a guarded server
- **THEN** the request is refused with an error naming the non-public address, and nothing is fetched

#### Scenario: Redirect to an internal host
- **WHEN** a public service redirects to `http://127.0.0.1/...`
- **THEN** the redirect is not followed

#### Scenario: Local development
- **WHEN** the setting is off (the default)
- **THEN** sources on localhost or a private network can be added
