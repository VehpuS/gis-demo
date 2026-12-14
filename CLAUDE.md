# Layer Studio

- Plans live in `openspec/`. Read `openspec/ROADMAP.md` and the relevant change under
  `openspec/changes/` before implementing; use the openspec skills to apply and archive changes.
- Terracotta is a pinned dependency from the VehpuS/terracotta fork. Do not copy Terracotta code
  here. If a change needs Terracotta core, follow `docs/terracotta-fork.md`.
- The layer server (`backend/`, package `layer_server`) is a FastAPI app; its endpoints live under
  `/api` and Terracotta's unmodified Flask app is mounted at `/tc` via a2wsgi.
- Don't couple the frontend to one backend: it reaches backends through the reverse proxy by path.
- Default data sources must be free, openly licensed and need no API key, with attribution recorded.
