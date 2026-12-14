import pytest

from layer_server import ogc
from tests.conftest import fixture_text


def test_wmts_layers_bounds_crs_and_time():
    svc = ogc.parse_capabilities(fixture_text("wmts_gibs_like.xml"), "wmts", "https://g.example")
    assert svc.kind == "wmts" and svc.version == "1.0.0"
    assert svc.provider == "National Aeronautics and Space Administration"
    assert svc.licence is None  # "none" is not a licence
    layer = svc.layers["MODIS_Terra_CorrectedReflectance_TrueColor"]
    assert layer.bounds == pytest.approx([-180, -85.051129, 180, 85.051129])
    assert layer.crs == ["EPSG:3857"]
    assert layer.tile_matrix_sets == ["GoogleMapsCompatible_Level9"]
    assert layer.time == {"values": ["2000-02-24/2024-10-30/P1D"], "default": "2024-10-30"}
    assert layer.connection["rest_templates"][0]["template"].endswith("{TileCol}.jpg")
    assert svc.layers["Coastlines_15m"].time is None


def test_wms130_layers_attribution_and_time():
    svc = ogc.parse_capabilities(fixture_text("wms130_emodnet_like.xml"), None, "https://b.example")
    assert (svc.kind, svc.version, svc.licence) == ("wms", "1.3.0", "CC BY 4.0")
    land = svc.layers["emodnet:mean_atlas_land"]
    assert land.bounds == [-36, 15, 43, 90]
    assert land.crs == ["EPSG:3857", "EPSG:4326"]
    assert land.formats == ["image/png", "image/jpeg"]
    assert land.attribution.startswith("EMODnet Bathymetry Consortium")
    assert land.connection == {
        "url": "https://bathy.example/wms",
        "version": "1.3.0",
        "layer": "emodnet:mean_atlas_land",
    }
    survey = svc.layers["emodnet:survey_coverage"]
    assert survey.time == {
        "values": ["2018-01-01", "2020-01-01", "2022-01-01"],
        "default": "2022-01-01",
    }


def test_wms111():
    svc = ogc.parse_capabilities(fixture_text("wms111_minimal.xml"), "wms", "https://l.example")
    assert svc.version == "1.1.1"
    assert svc.layers["relief"].bounds == [4, 51, 7, 54]
    assert svc.layers["relief"].crs == ["EPSG:4326"]


@pytest.mark.parametrize(
    "xml, message",
    [
        ("<not xml", "Not a valid XML document"),
        (fixture_text("exception.xml"), "exception report"),
        ("<html><body>hi</body></html>", "Unrecognised capabilities document"),
    ],
)
def test_bad_documents(xml, message):
    with pytest.raises(ogc.CapabilitiesError, match=message):
        ogc.parse_capabilities(xml, None, "https://x.example")


def test_kind_mismatch():
    with pytest.raises(ogc.CapabilitiesError, match="Expected a WMS document"):
        ogc.parse_capabilities(fixture_text("wmts_gibs_like.xml"), "wms", "https://x.example")


@pytest.mark.parametrize(
    "url, kind, expected",
    [
        (
            "https://a.example/wms",
            "wms",
            "https://a.example/wms?service=WMS&request=GetCapabilities&version=1.3.0",
        ),
        (
            "https://a.example/wmts",
            "wmts",
            "https://a.example/wmts?service=WMTS&request=GetCapabilities",
        ),
        (
            "https://a.example/1.0.0/WMTSCapabilities.xml",
            None,
            "https://a.example/1.0.0/WMTSCapabilities.xml",
        ),
        (
            "https://a.example/wms?REQUEST=GetCapabilities&SERVICE=WMS",
            "wms",
            "https://a.example/wms?REQUEST=GetCapabilities&SERVICE=WMS",
        ),
    ],
)
def test_capabilities_url(url, kind, expected):
    assert ogc.capabilities_url(url, kind) == expected
