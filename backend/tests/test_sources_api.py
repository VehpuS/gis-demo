import httpx
import pytest
import respx

from tests.conftest import fixture_text

WMTS_URL = "https://gibs.example/1.0.0/WMTSCapabilities.xml"
WMS_URL = "https://bathy.example/wms"
WMS_CAPS = "https://bathy.example/wms?service=WMS&request=GetCapabilities&version=1.3.0"


@pytest.fixture
def mock_http():
    with respx.mock(assert_all_called=False) as router:
        router.get(WMTS_URL).respond(200, text=fixture_text("wmts_gibs_like.xml"))
        router.get(WMS_CAPS).respond(200, text=fixture_text("wms130_emodnet_like.xml"))
        yield router


def layer_count(client):
    return client.get("/api/layers").json()["total"]


def test_preview_then_import_selected_wmts_layers(client, mock_http):
    r = client.post(
        "/api/sources", json={"url": WMTS_URL, "slug": "gibs", "licence": "NASA open data"}
    )
    assert r.status_code == 201, r.text
    src = r.json()
    assert src["id"] == "gibs" and src["kind"] == "wmts"
    assert src["attribution"] == "National Aeronautics and Space Administration"
    assert {p["name"] for p in src["layers"]} == {
        "MODIS_Terra_CorrectedReflectance_TrueColor",
        "MODIS_Terra_Land_Surface_Temp_Day",
        "Coastlines_15m",
    }
    assert layer_count(client) == 0  # preview imports nothing

    r = client.post(
        "/api/sources/gibs/layers",
        json={"layers": ["MODIS_Terra_CorrectedReflectance_TrueColor", "Coastlines_15m"]},
    )
    assert r.status_code == 201, r.text
    assert sorted(x["id"] for x in r.json()) == [
        "gibs:Coastlines_15m",
        "gibs:MODIS_Terra_CorrectedReflectance_TrueColor",
    ]
    assert layer_count(client) == 2

    layer = client.get("/api/layers/gibs:MODIS_Terra_CorrectedReflectance_TrueColor").json()
    assert layer["source_kind"] == "wmts"
    assert layer["licence"] == "NASA open data"
    assert layer["time"]["default"] == "2024-10-30"
    assert layer["tile_matrix_sets"] == ["GoogleMapsCompatible_Level9"]
    preview = client.get("/api/sources/gibs").json()["layers"]
    assert {p["name"] for p in preview if p["imported"]} == {
        "MODIS_Terra_CorrectedReflectance_TrueColor",
        "Coastlines_15m",
    }


def test_wms_uses_document_licence_and_layer_attribution(client, mock_http):
    r = client.post("/api/sources", json={"url": WMS_URL, "kind": "wms"})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert sid == "emodnet-bathymetry-wms"
    client.post(
        f"/api/sources/{sid}/layers",
        json={"layers": ["emodnet:mean_atlas_land", "emodnet:mean_multicolour"]},
    )
    land = client.get(f"/api/layers/{sid}:emodnet:mean_atlas_land").json()
    assert land["licence"] == "CC BY 4.0"
    assert land["attribution"].startswith("EMODnet Bathymetry Consortium (2022)")
    other = client.get(f"/api/layers/{sid}:emodnet:mean_multicolour").json()
    assert other["attribution"] == "EMODnet Bathymetry Consortium"  # falls back to the provider


def test_missing_attribution_is_rejected(client):
    with respx.mock:
        respx.get(
            "https://legacy.example/wms?service=WMS&request=GetCapabilities&version=1.3.0"
        ).respond(200, text=fixture_text("wms111_minimal.xml"))
        r = client.post("/api/sources", json={"url": "https://legacy.example/wms", "kind": "wms"})
    assert r.status_code == 422
    assert "licence and attribution" in r.json()["detail"]
    assert client.get("/api/sources").json() == []


@pytest.mark.parametrize(
    "side_effect, status, message",
    [
        (httpx.ConnectTimeout("slow"), 504, "Timed out"),
        (httpx.ConnectError("refused"), 502, "Could not reach"),
        (httpx.Response(500, text="boom"), 502, "HTTP 500"),
        (httpx.Response(200, text="<oops"), 422, "Not a valid XML"),
        (httpx.Response(200, text=fixture_text("exception.xml")), 422, "exception report"),
    ],
)
def test_fetch_errors_leave_catalog_unchanged(client, side_effect, status, message):
    with respx.mock:
        route = respx.get(WMTS_URL)
        if isinstance(side_effect, httpx.Response):
            route.mock(return_value=side_effect)
        else:
            route.mock(side_effect=side_effect)
        r = client.post("/api/sources", json={"url": WMTS_URL, "licence": "x", "attribution": "y"})
    assert r.status_code == status
    assert message in r.json()["detail"]
    assert client.get("/api/sources").json() == []
    assert layer_count(client) == 0


def test_unknown_layer_and_unknown_source(client, mock_http):
    client.post("/api/sources", json={"url": WMTS_URL, "slug": "gibs", "licence": "open"})
    r = client.post("/api/sources/gibs/layers", json={"layers": ["Nope"]})
    assert r.status_code == 404 and "Nope" in r.json()["detail"]
    assert layer_count(client) == 0
    assert client.post("/api/sources/missing/layers", json={"layers": ["a"]}).status_code == 404


def test_reregistering_same_url_updates_not_duplicates(client, mock_http):
    a = client.post("/api/sources", json={"url": WMTS_URL, "licence": "open"}).json()
    b = client.post("/api/sources", json={"url": WMTS_URL, "licence": "open v2"}).json()
    assert a["id"] == b["id"] and b["licence"] == "open v2"
    assert len(client.get("/api/sources").json()) == 1


def test_refresh_and_delete_source(client, mock_http):
    client.post("/api/sources", json={"url": WMTS_URL, "slug": "gibs", "licence": "open"})
    client.post("/api/sources/gibs/layers", json={"layers": ["Coastlines_15m"]})
    # The service drops the layer: refresh removes it from the catalog.
    trimmed = fixture_text("wmts_gibs_like.xml").replace(
        "<ows:Identifier>Coastlines_15m</ows:Identifier>", "<ows:Identifier>Other</ows:Identifier>"
    )
    mock_http.get(WMTS_URL).respond(200, text=trimmed)
    r = client.post("/api/sources/gibs/refresh")
    assert r.json()["removed"] == ["gibs:Coastlines_15m"]
    client.post("/api/sources/gibs/layers", json={"layers": ["Other"]})
    assert layer_count(client) == 1
    assert client.delete("/api/sources/gibs").status_code == 204
    assert layer_count(client) == 0
