"""Runtime settings, read from environment variables prefixed with ``LAYER_SERVER_``."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DATA_DIR = Path("data")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LAYER_SERVER_")

    #: SQLAlchemy URL of the layer catalog database.
    catalog_url: str = f"sqlite:///{DEFAULT_DATA_DIR / 'catalog.sqlite'}"
    #: Path of Terracotta's SQLite metadata database. Created if missing.
    terracotta_db: Path = DEFAULT_DATA_DIR / "terracotta.sqlite"
    #: Key names used when a new Terracotta database is created.
    terracotta_keys: tuple[str, ...] = ("group", "name")
    #: Load the curated seed sources on startup.
    load_seeds: bool = True
    #: Seed file; defaults to the one shipped with the package.
    seeds_file: Path | None = None
    #: Timeout in seconds for fetching remote capabilities documents.
    http_timeout: float = 30.0
    #: Largest raster shape read when computing metadata for seeded Terracotta datasets.
    metadata_max_shape: tuple[int, int] = (1024, 1024)


@lru_cache
def get_settings() -> Settings:
    return Settings()
