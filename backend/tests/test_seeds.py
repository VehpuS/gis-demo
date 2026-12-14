import pytest
import respx
import yaml
from fastapi.testclient import TestClient

from layer_server.app import create_app
from tests.conftest import fixture_text, write_test_raster

WMTS_URL = "https://gibs.example/1.0.0/WMTSCapabilities.xml"


@pytest.fixture
def seed_file(tmp_path):
    raster = write_test_raster(tmp_path / "dem.tif")
    path = tmp_path / "seeds.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "ogc_sources": [
                    {
                        "slug": "gibs",
                        "kind": "wmts",
                        "url": WMTS_URL,
                        "title": "GIBS",
                        "licence": "NASA open data",
                        "attribution": "NASA GIBS",
                        "layers": ["MODIS_Terra_CorrectedReflectance_TrueColor", "Coastlines_15m"],
                    }
                ],
                "terracotta_datasets": [
                    {
                        "keys": {"group": "dem", "name": "seed"},
                        "url": str(raster),
                        "title": "Seed DEM",
                        "licence": "CC0",
                        "attribution": "test",
                    }
                ],
            }
        )
    )
    return path


def test_seeds_load_once(settings, seed_file):
    settings = settings.model_copy(update={"load_seeds": True, "seeds_file": seed_file})
    with respx.mock(assert_all_called=False) as router:
        caps = router.get(WMTS_URL).respond(200, text=fixture_text("wmts_gibs_like.xml"))
        with TestClient(create_app(settings)) as client:
            ids = sorted(x["id"] for x in client.get("/api/layers").json()["layers"])
            assert ids == [
                "gibs:Coastlines_15m",
                "gibs:MODIS_Terra_CorrectedReflectance_TrueColor",
                "tc:dem/seed",
            ]
            assert client.get("/api/layers/tc:dem/seed").json()["licence"] == "CC0"
        assert caps.call_count == 1
        # Second start: nothing duplicated, no refetch
        with TestClient(create_app(settings)) as client:
            assert client.get("/api/layers").json()["total"] == 3
            assert len(client.get("/api/sources").json()) == 1
            with client.app.state.terracotta.connect():
                assert len(client.app.state.terracotta.get_datasets()) == 1
        assert caps.call_count == 1


def test_seed_layer_renamed_upstream_imports_the_rest(settings, tmp_path):
    path = tmp_path / "seeds.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "ogc_sources": [
                    {
                        "slug": "gibs",
                        "kind": "wmts",
                        "url": WMTS_URL,
                        "licence": "open",
                        "attribution": "NASA",
                        "layers": ["Coastlines_15m", "Renamed_Layer"],
                    }
                ]
            }
        )
    )
    settings = settings.model_copy(update={"load_seeds": True, "seeds_file": path})
    with respx.mock:
        respx.get(WMTS_URL).respond(200, text=fixture_text("wmts_gibs_like.xml"))
        with TestClient(create_app(settings)) as client:
            ids = [x["id"] for x in client.get("/api/layers").json()["layers"]]
    assert ids == ["gibs:Coastlines_15m"]


def test_unreachable_seed_does_not_block_startup(settings, seed_file):
    settings = settings.model_copy(update={"load_seeds": True, "seeds_file": seed_file})
    with respx.mock:
        respx.get(WMTS_URL).respond(503)
        with TestClient(create_app(settings)) as client:
            assert client.get("/api/health").status_code == 200
            assert [x["id"] for x in client.get("/api/layers").json()["layers"]] == ["tc:dem/seed"]


def test_shipped_seed_file_is_valid():
    from layer_server.seeding import read_seed_file

    data = read_seed_file(None)
    assert {"nasa-gibs", "emodnet-bathymetry"} <= {s["slug"] for s in data["ogc_sources"]}
    assert len({s["url"] for s in data["ogc_sources"]}) == len(data["ogc_sources"])
    for entry in data["ogc_sources"] + data["terracotta_datasets"]:
        assert entry["licence"] and entry["attribution"], entry
    assert all(set(d["keys"]) == {"group", "name"} for d in data["terracotta_datasets"])


@pytest.mark.network
def test_shipped_seeds_resolve(tmp_path):
    """Run with ``pytest -m network`` where the public services are reachable."""
    from layer_server.config import Settings

    settings = Settings(
        catalog_url=f"sqlite:///{tmp_path / 'c.sqlite'}", terracotta_db=tmp_path / "tc.sqlite"
    )
    with TestClient(create_app(settings)) as client:
        layers = client.get("/api/layers", params={"limit": 1000}).json()["layers"]
    data = __import__("layer_server.seeding", fromlist=["x"]).read_seed_file(None)
    expected = {f"{s['slug']}:{n}" for s in data["ogc_sources"] for n in s["layers"]}
    expected |= {"tc:" + "/".join(d["keys"].values()) for d in data["terracotta_datasets"]}
    assert expected <= {x["id"] for x in layers}
