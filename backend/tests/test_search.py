import pytest

from layer_server.catalog import LayerQuery, search_layers
from layer_server.db import Layer, make_engine, make_sessionmaker


@pytest.fixture
def session(tmp_path):
    sessions = make_sessionmaker(make_engine(f"sqlite:///{tmp_path / 'c.sqlite'}"))
    rows = [
        Layer(
            id="tc:dem/nl",
            source_kind="terracotta",
            name="dem/nl",
            title="Elevation NL",
            abstract="Copernicus DEM over the Netherlands",
            west=3,
            south=50.5,
            east=7.5,
            north=54,
        ),
        Layer(
            id="gibs:truecolor",
            source_kind="wmts",
            name="truecolor",
            title="True colour",
            abstract="Daily MODIS imagery",
            west=-180,
            south=-85,
            east=180,
            north=85,
            time={"values": ["2000-01-01/2024-01-01/P1D"]},
        ),
        Layer(
            id="bathy:mean",
            source_kind="wms",
            name="mean",
            title="Mean depth",
            abstract="Bathymetry of European seas",
            west=-36,
            south=15,
            east=43,
            north=90,
        ),
        Layer(
            id="us:lidar",
            source_kind="wms",
            name="lidar",
            title="US LiDAR coverage",
            west=-125,
            south=24,
            east=-66,
            north=50,
        ),
    ]
    with sessions.begin() as s:
        s.add_all(rows)
    with sessions() as s:
        yield s


def ids(session, **kw):
    total, layers = search_layers(session, LayerQuery(**kw))
    assert total == len(layers)
    return sorted(layer.id for layer in layers)


def test_text_matches_title_and_abstract(session):
    assert ids(session, q="netherlands") == ["tc:dem/nl"]
    assert ids(session, q="DEPTH") == ["bathy:mean"]


def test_kind_filter(session):
    assert ids(session, kind="wms") == ["bathy:mean", "us:lidar"]


def test_bbox_over_netherlands(session):
    assert ids(session, bbox=(4.0, 51.5, 6.0, 53.0)) == [
        "bathy:mean",
        "gibs:truecolor",
        "tc:dem/nl",
    ]


def test_bbox_excludes_far_away(session):
    assert ids(session, bbox=(-100, 30, -90, 40)) == ["gibs:truecolor", "us:lidar"]


def test_has_time(session):
    assert ids(session, has_time=True) == ["gibs:truecolor"]
    assert "gibs:truecolor" not in ids(session, has_time=False)


def test_combined_filters_and_paging(session):
    assert ids(session, kind="wms", bbox=(4, 51.5, 6, 53)) == ["bathy:mean"]
    total, page = search_layers(session, LayerQuery(limit=2, offset=0))
    assert total == 4 and len(page) == 2


def test_api_list_and_get(client, app):
    with app.state.sessions.begin() as s:
        s.add(
            Layer(
                id="tc:dem/nl",
                source_kind="terracotta",
                name="dem/nl",
                title="DEM",
                west=3,
                south=50,
                east=7,
                north=54,
            )
        )
    body = client.get("/api/layers", params={"bbox": "4,51,6,53"}).json()
    assert body["total"] == 1 and body["layers"][0]["bounds"] == [3, 50, 7, 54]
    assert client.get("/api/layers/tc:dem/nl").json()["id"] == "tc:dem/nl"
    assert client.get("/api/layers/nope").status_code == 404
    assert client.get("/api/layers", params={"bbox": "1,2,3"}).status_code == 400
    assert client.get("/api/layers", params={"kind": "nope"}).status_code == 422
