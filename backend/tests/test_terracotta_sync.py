from layer_server import terracotta_store
from tests.conftest import write_test_raster


def test_refresh_mirrors_terracotta_datasets(client, app, tmp_path):
    driver = app.state.terracotta
    assert client.get("/api/layers").json()["total"] == 0

    path = write_test_raster(tmp_path / "dem.tif")
    terracotta_store.insert_dataset(
        driver,
        {"group": "dem", "name": "test"},
        str(path),
        extra_metadata={"title": "Test DEM", "unit": "m", "licence": "CC0", "attribution": "me"},
    )
    r = client.post("/api/refresh").json()
    assert r == {"added": ["tc:dem/test"], "updated": [], "removed": []}

    layer = client.get("/api/layers/tc:dem/test").json()
    assert layer["source_kind"] == "terracotta"
    assert layer["title"] == "Test DEM"
    assert layer["bounds"] == [
        pytest_approx(4.0),
        pytest_approx(52.0),
        pytest_approx(5.0),
        pytest_approx(53.0),
    ]
    assert layer["value_min"] == 0 and layer["value_max"] == 100
    assert (layer["unit"], layer["licence"], layer["attribution"]) == ("m", "CC0", "me")
    assert layer["connection"] == {"keys": {"group": "dem", "name": "test"}, "path": "dem/test"}
    # Same fields as a remote layer
    assert set(layer) == set(
        client.get("/api/openapi.json").json()["components"]["schemas"]["LayerOut"]["properties"]
    )

    # Removal in Terracotta is reflected on the next refresh
    with driver.connect():
        driver.delete({"group": "dem", "name": "test"})
    assert client.post("/api/refresh").json()["removed"] == ["tc:dem/test"]
    assert client.get("/api/layers").json()["total"] == 0


def test_terracotta_layers_cannot_be_deleted_via_catalog(client, app, tmp_path):
    path = write_test_raster(tmp_path / "x.tif")
    terracotta_store.insert_dataset(app.state.terracotta, {"group": "a", "name": "b"}, str(path))
    client.post("/api/refresh")
    assert client.delete("/api/layers/tc:a/b").status_code == 409


def test_existing_datasets_are_synced_on_startup(settings, tmp_path):
    from fastapi.testclient import TestClient

    from layer_server.app import create_app

    driver = terracotta_store.configure(settings.terracotta_db, settings.terracotta_keys)
    path = write_test_raster(tmp_path / "pre.tif")
    terracotta_store.insert_dataset(driver, {"group": "pre", "name": "existing"}, str(path))
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/layers/tc:pre/existing").status_code == 200


def pytest_approx(v):
    import pytest

    return pytest.approx(v, abs=1e-6)
