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
    #: Directory of the on-disk tile cache.
    tile_cache_dir: Path = DEFAULT_DATA_DIR / "tile-cache"
    #: Seconds a fetched remote tile stays in the cache.
    tile_cache_ttl: int = 24 * 3600
    #: Default politeness limits per remote host (sources can override).
    upstream_rps: float = 10.0
    upstream_concurrency: int = 4
    #: Timeout in seconds for one upstream tile or map request.
    tile_timeout: float = 20.0
    #: Most source tiles one output tile may need (guards against huge mosaics).
    max_source_tiles: int = 16
    #: Most megabytes the tile cache may use; on hosts with an in-memory disk this is RAM.
    tile_cache_size_mb: int = 1024
    #: Refuse outbound requests to loopback, private and link-local addresses. Turn on for any
    #: public deployment, where users can make the server fetch URLs they choose.
    block_private_networks: bool = False
    #: Largest raster shape read when computing metadata for seeded Terracotta datasets.
    metadata_max_shape: tuple[int, int] = (1024, 1024)


@lru_cache
def get_settings() -> Settings:
    return Settings()
