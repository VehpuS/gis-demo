# Design

## Decisions

- **Seed only key-less, openly licensed services.** Matches the project rule. Keyed or
  login-gated sources (Copernicus Data Space, NASA Earthdata) wait for an opt-in credentials
  design and never appear in the default catalog.
- **Polite defaults for volunteer-run services.** terrestris and GEBCO get `max_rps: 4`,
  `max_concurrency: 2` in the seed file; the government services use the server defaults.
- **Tolerant seeding.** Services rename layers; a missing layer is logged and skipped so one
  rename does not drop a whole source.
- **Recorded fixtures replace hand-written ones** once a session in the `gis-demo` environment can
  fetch them. Record the full document once, then trim to a few layers with a script kept next
  to the fixtures, so re-recording is repeatable.

## Open Questions

- Whether GovMap offers a public OGC endpoint with terms that allow this use.
- Whether data.europa.eu discovery belongs in the catalog or in its own "source discovery" change.
