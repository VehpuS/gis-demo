# Studio backend

Python package `studio`. It serves the studio API under `/api` and mounts Terracotta's own app
under `/tc`. Terracotta comes from the VehpuS/terracotta fork, pinned in `pyproject.toml`
(see `../docs/terracotta-fork.md`).

```sh
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
```

API documentation is added here as each OpenSpec change lands.
