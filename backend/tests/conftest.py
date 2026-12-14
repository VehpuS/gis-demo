from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import rasterio
from fastapi.testclient import TestClient
from rasterio.transform import from_bounds

from layer_server.app import create_app
from layer_server.config import Settings

FIXTURES = Path(__file__).parent / "fixtures"


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text("utf-8")


def write_test_raster(path: Path, bounds=(4.0, 52.0, 5.0, 53.0), value_offset: float = 0.0) -> Path:
    """A small single-band float GeoTIFF in WGS84 with a west-east gradient."""
    data = np.tile(np.linspace(0, 100, 64, dtype="float32"), (64, 1)) + value_offset
    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "width": 64,
        "height": 64,
        "count": 1,
        "crs": "EPSG:4326",
        "transform": from_bounds(*bounds, 64, 64),
        "nodata": -9999,
        "tiled": True,
        "blockxsize": 32,
        "blockysize": 32,
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(data, 1)
    return path


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        catalog_url=f"sqlite:///{tmp_path / 'catalog.sqlite'}",
        terracotta_db=tmp_path / "terracotta.sqlite",
        load_seeds=False,
        http_timeout=2.0,
        tile_cache_dir=tmp_path / "tile-cache",
        tile_timeout=2.0,
        upstream_rps=1000,
        upstream_concurrency=16,
    )


@pytest.fixture
def app(settings: Settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c
