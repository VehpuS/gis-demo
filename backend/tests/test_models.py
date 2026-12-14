from sqlalchemy import select

from layer_server.db import Layer, Source, make_engine, make_sessionmaker


def test_layer_and_source_round_trip(tmp_path):
    sessions = make_sessionmaker(make_engine(f"sqlite:///{tmp_path / 'c.sqlite'}"))
    with sessions.begin() as s:
        source = Source(
            id="gibs",
            kind="wmts",
            url="https://gibs.example/caps.xml",
            title="GIBS",
            version="1.0.0",
            licence="open",
            attribution="NASA",
            capabilities_xml="<x/>",
        )
        s.add(source)
        s.add(
            Layer(
                id="gibs:A",
                source_kind="wmts",
                source=source,
                name="A",
                title="Layer A",
                abstract=None,
                west=-180,
                south=-85,
                east=180,
                north=85,
                crs=["EPSG:3857"],
                formats=["image/png"],
                styles=["default"],
                tile_matrix_sets=["GMC9"],
                time={"values": ["2000-01-01/2024-01-01/P1D"], "default": "2024-01-01"},
                licence="open",
                attribution="NASA",
                connection={"layer": "A"},
            )
        )
        s.add(
            Layer(
                id="tc:dem/x",
                source_kind="terracotta",
                name="dem/x",
                title="DEM",
                value_min=-3.5,
                value_max=120.0,
                unit="m",
                time=None,
            )
        )
    with sessions() as s:
        a = s.get(Layer, "gibs:A")
        assert a.bounds == [-180, -85, 180, 85]
        assert a.time["default"] == "2024-01-01"
        assert a.source.title == "GIBS"
        dem = s.get(Layer, "tc:dem/x")
        assert dem.time is None and dem.bounds is None and dem.unit == "m"
        # None is stored as SQL NULL, so "has time" filters can use IS NULL
        assert s.scalars(select(Layer.id).where(Layer.time.is_(None))).all() == ["tc:dem/x"]


def test_deleting_source_deletes_its_layers(tmp_path):
    sessions = make_sessionmaker(make_engine(f"sqlite:///{tmp_path / 'c.sqlite'}"))
    with sessions.begin() as s:
        src = Source(id="s", kind="wms", url="u", title="t", version="1.3.0", capabilities_xml="")
        s.add(src)
        s.add(Layer(id="s:a", source_kind="wms", source=src, name="a", title="a"))
    with sessions.begin() as s:
        s.delete(s.get(Source, "s"))
    with sessions() as s:
        assert s.get(Layer, "s:a") is None
