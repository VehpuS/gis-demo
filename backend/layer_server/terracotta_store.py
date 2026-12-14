"""Thin access layer over Terracotta's Python API (never its HTTP API)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import terracotta
from terracotta.drivers import TerracottaDriver


def configure(db_path: Path, key_names: Sequence[str]) -> TerracottaDriver:
    """Point Terracotta at ``db_path``, creating the database if it does not exist."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # Tiles are rendered from FastAPI's thread pool; forking a process pool from a
    # multi-threaded server risks deadlocks, so Terracotta reads in-process.
    terracotta.update_settings(
        DRIVER_PATH=str(db_path), DRIVER_PROVIDER="sqlite", USE_MULTIPROCESSING=False
    )
    driver = terracotta.get_driver(str(db_path), provider="sqlite")
    if not db_path.exists():
        driver.create(list(key_names))
    return driver


def dataset_path(keys: Sequence[str]) -> str:
    return "/".join(keys)


def list_datasets(driver: TerracottaDriver) -> dict[tuple[str, ...], dict[str, Any]]:
    """All datasets with their metadata, keyed by key tuple."""
    with driver.connect():
        datasets = driver.get_datasets()
        return {tuple(keys): driver.get_metadata(keys) for keys in datasets}


def insert_dataset(
    driver: TerracottaDriver,
    keys: Mapping[str, str],
    path: str,
    *,
    extra_metadata: Mapping[str, Any] | None = None,
    max_shape: Sequence[int] | None = None,
) -> None:
    """Compute metadata (from overviews when ``max_shape`` is given) and insert a dataset."""
    metadata = driver.compute_metadata(
        path, extra_metadata=dict(extra_metadata or {}), max_shape=max_shape
    )
    with driver.connect():
        driver.insert(dict(keys), path, metadata=metadata)


def has_dataset(driver: TerracottaDriver, keys: Mapping[str, str]) -> bool:
    with driver.connect():
        return bool(driver.get_datasets(where=dict(keys)))
