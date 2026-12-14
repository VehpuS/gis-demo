import re
import time

import httpx
import numpy as np
import pytest
import respx

from layer_server import bridge
from tests.bridge_helpers import (
    GeographicWmtsServer,
    WmsServer,
    add_wms_layer,
    add_wmts_source,
    gradient,
    image_response,
    mercator_pixel_lonlat,
)
from tests.conftest import write_test_raster

GIBS = "https://gibs.example/1.0.0/WMTSCapabilities.xml"
GIBS_TILE = re.compile(
    r"https://gibs\.example/wmts/epsg3857/best/(?P<layer>\w+)/default/"
    r"(?:(?P<time>[\d-]+)/)?(?P<tms>\w+)/(?P<z>\d+)/(?P<row>\d+)/(?P<col>\d+)\.(png|jpg)"
)


def decode(response) -> np.ndarray:
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "image/png"
    return bridge.decode_image(response.content)


def assert_georeferenced(rgba, z, x, y, tol=3):
    """Every opaque pixel's colour must match the gradient at its Mercator pixel centre."""
    assert rgba.shape == (256, 256, 4)
    expected = gradient(*mercator_pixel_lonlat(z, x, y)).astype(int)
    opaque = rgba[..., 3] > 0
    assert opaque.mean() > 0.95
    diff = np.abs(rgba[..., :2].astype(int) - expected[..., :2])[opaque]
    assert np.percentile(diff, 99) <= tol, diff.max()


# --- WMS -----------------------------------------------------------------------------------


def test_wms_mercator_tile_is_one_getmap_of_the_tile_bbox(client, app):
    add_wms_layer(app, crs=["EPSG:3857", "EPSG:4326"])
    server = WmsServer()
    with respx.mock:
        respx.get(url__startswith="https://wms.example/wms").mock(side_effect=server)
        rgba = decode(client.get("/api/tiles/w:grad/5/16/10.png"))
    (q,) = server.requests
    assert (q["CRS"], q["WIDTH"], q["HEIGHT"]) == ("EPSG:3857", "256", "256")
    assert [float(v) for v in q["BBOX"].split(",")] == pytest.approx(
        bridge.mercator_bounds(5, 16, 10)
    )
    assert q["LAYERS"] == "grad" and q["TRANSPARENT"] == "TRUE"
    assert_georeferenced(rgba, 5, 16, 10)


@pytest.mark.parametrize("version", ["1.3.0", "1.1.1"])
def test_wms_geographic_only_is_reprojected(client, app, version):
    add_wms_layer(app, crs=["EPSG:4326"], version=version)
    server = WmsServer()
    with respx.mock:
        respx.get(url__startswith="https://wms.example/wms").mock(side_effect=server)
        rgba = decode(client.get("/api/tiles/w:grad/4/9/5.png"))
    q = server.requests[0]
    assert q.get("CRS", q.get("SRS")) == "EPSG:4326"
    assert_georeferenced(rgba, 4, 9, 5)


def test_wms_without_usable_crs(client, app):
    add_wms_layer(app, crs=["EPSG:28992"])
    assert client.get("/api/tiles/w:grad/4/9/5.png").status_code == 422


def test_wms_exception_with_200_is_an_upstream_error(client, app):
    add_wms_layer(app, crs=["EPSG:3857"])
    with respx.mock:
        respx.get(url__startswith="https://wms.example").respond(
            200,
            text="<ServiceExceptionReport>LayerNotDefined</ServiceExceptionReport>",
            headers={"content-type": "application/vnd.ogc.se_xml"},
        )
        r = client.get("/api/tiles/w:grad/4/9/5.png")
    assert r.status_code == 502 and "LayerNotDefined" in r.json()["detail"]


# --- WMTS ----------------------------------------------------------------------------------


class GibsServer:
    def __init__(self):
        self.paths = []

    def __call__(self, request):
        m = GIBS_TILE.match(str(request.url))
        assert m, request.url
        self.paths.append(m.groupdict())
        z, row, col = int(m["z"]), int(m["row"]), int(m["col"])
        return image_response(gradient(*mercator_pixel_lonlat(z, col, row)))


def test_wmts_google_maps_compatible_maps_zxy_directly(client, app):
    add_wmts_source(app, "wmts_gibs_like.xml", GIBS, "gibs", ["Coastlines_15m"])
    server = GibsServer()
    with respx.mock:
        respx.get(url__startswith="https://gibs.example/wmts").mock(side_effect=server)
        rgba = decode(client.get("/api/tiles/gibs:Coastlines_15m/6/33/21.png"))
    assert server.paths == [
        {
            "layer": "Coastlines_15m",
            "time": None,
            "tms": "GoogleMapsCompatible_Level9",
            "z": "6",
            "row": "21",
            "col": "33",
        }
    ]
    assert_georeferenced(rgba, 6, 33, 21, tol=0)


def test_wmts_overzoom_beyond_matrix_set(client, app):
    add_wmts_source(app, "wmts_gibs_like.xml", GIBS, "gibs", ["Coastlines_15m"])
    server = GibsServer()
    with respx.mock:
        respx.get(url__startswith="https://gibs.example/wmts").mock(side_effect=server)
        rgba = decode(client.get("/api/tiles/gibs:Coastlines_15m/11/1050/680.png"))
    assert [p["z"] for p in server.paths] == ["9"]  # finest level, cropped and resampled
    assert (int(server.paths[0]["col"]), int(server.paths[0]["row"])) == (1050 // 4, 680 // 4)
    assert_georeferenced(rgba, 11, 1050, 680, tol=2)


def test_wmts_geographic_matrix_set_mosaic_warp_and_seam(client, app):
    add_wmts_source(app, "wmts_geographic.xml", "https://geo.example/caps.xml", "geo", ["gradient"])
    server = GeographicWmtsServer()
    with respx.mock:
        respx.get(url__startswith="https://geo.example/wmts").mock(side_effect=server)
        left = decode(client.get("/api/tiles/geo:gradient/3/3/2.png"))
        right = decode(client.get("/api/tiles/geo:gradient/3/4/2.png"))
        # A tile straddling the source tile boundary at lon 0 needs a mosaic
        straddle = decode(client.get("/api/tiles/geo:gradient/1/0/0.png"))
    for rgba, (z, x, y) in ((left, (3, 3, 2)), (right, (3, 4, 2)), (straddle, (1, 0, 0))):
        assert_georeferenced(rgba, z, x, y)
    # Seam: the columns either side of the shared edge differ by at most one gradient step
    seam = np.abs(left[:, -1, :3].astype(int) - right[:, 0, :3].astype(int))
    assert seam.max() <= 2


def test_wmts_time_goes_into_the_rest_template(client, app):
    add_wmts_source(
        app, "wmts_gibs_like.xml", GIBS, "gibs", ["MODIS_Terra_CorrectedReflectance_TrueColor"]
    )
    server = GibsServer()
    with respx.mock:
        respx.get(url__startswith="https://gibs.example/wmts").mock(side_effect=server)
        lid = "gibs:MODIS_Terra_CorrectedReflectance_TrueColor"
        decode(client.get(f"/api/tiles/{lid}/2/1/1.png", params={"time": "2024-10-01"}))
        decode(client.get(f"/api/tiles/{lid}/2/1/2.png"))
    assert [p["time"] for p in server.paths] == ["2024-10-01", "2024-10-30"]  # explicit, default


def test_out_of_range_time_is_400_with_valid_range(client, app):
    add_wmts_source(
        app, "wmts_gibs_like.xml", GIBS, "gibs", ["MODIS_Terra_CorrectedReflectance_TrueColor"]
    )
    r = client.get(
        "/api/tiles/gibs:MODIS_Terra_CorrectedReflectance_TrueColor/2/1/1.png",
        params={"time": "1999-01-01"},
    )
    assert r.status_code == 400
    assert "2000-02-24/2024-10-30/P1D" in r.json()["detail"]
    r = client.get("/api/tiles/gibs:Coastlines_15m/2/1/1.png", params={"time": "2024-01-01"})
    assert r.status_code == 404  # not imported
    add_wmts_source(app, "wmts_gibs_like.xml", GIBS, "gibs", ["Coastlines_15m"])
    r = client.get("/api/tiles/gibs:Coastlines_15m/2/1/1.png", params={"time": "2024-01-01"})
    assert r.status_code == 400 and "no time dimension" in r.json()["detail"]


# --- unified endpoint ----------------------------------------------------------------------


def test_terracotta_layer_ids_with_slashes_and_styling(client, app, tmp_path):
    from layer_server import terracotta_store

    terracotta_store.insert_dataset(
        app.state.terracotta,
        {"group": "dem", "name": "glo30"},
        str(write_test_raster(tmp_path / "dem.tif")),
    )
    client.post("/api/refresh")
    z, x, y = 7, 65, 41  # over the raster (4-5E, 52-53N)
    plain = decode(client.get(f"/api/tiles/tc:dem/glo30/{z}/{x}/{y}.png"))
    styled = decode(
        client.get(
            f"/api/tiles/tc:dem/glo30/{z}/{x}/{y}.png",
            params={"colormap": "viridis", "stretch_range": "0,100"},
        )
    )
    assert plain[..., 3].max() == 255 and not np.array_equal(plain, styled)
    outside = decode(client.get("/api/tiles/tc:dem/glo30/7/0/0.png"))
    assert outside[..., 3].max() == 0


def test_layer_id_with_colons_routes(client, app):
    lid = add_wms_layer(app, crs=["EPSG:3857"], layer_id="emodnet-bathymetry:emodnet:mean")
    server = WmsServer()
    with respx.mock:
        respx.get(url__startswith="https://wms.example").mock(side_effect=server)
        decode(client.get(f"/api/tiles/{lid}/3/4/2.png"))
    assert len(server.requests) == 1


def test_outside_bounds_is_transparent_without_upstream_calls(client, app):
    add_wms_layer(app, crs=["EPSG:3857"], west=3, south=50, east=8, north=54)
    with respx.mock:
        route = respx.get(url__startswith="https://wms.example")
        rgba = decode(client.get("/api/tiles/w:grad/6/10/40.png"))  # South America
    assert route.call_count == 0 and rgba[..., 3].max() == 0


def test_invalid_tile_index(client, app):
    add_wms_layer(app, crs=["EPSG:3857"])
    assert client.get("/api/tiles/w:grad/2/4/0.png").status_code == 400


# --- cache and limits ----------------------------------------------------------------------


def test_cache_hit_and_failures_not_cached(client, app):
    add_wms_layer(app, crs=["EPSG:3857"])
    server = WmsServer()
    with respx.mock:
        route = respx.get(url__startswith="https://wms.example")
        route.mock(side_effect=[httpx.Response(503), httpx.ConnectTimeout("slow"), server])
        assert client.get("/api/tiles/w:grad/3/4/2.png").status_code == 502
        r = client.get("/api/tiles/w:grad/3/4/2.png")
        assert r.status_code == 502 and "timed out" in r.json()["detail"]
        assert client.get("/api/tiles/w:grad/3/4/2.png").status_code == 200
        assert client.get("/api/tiles/w:grad/3/4/2.png").status_code == 200
    assert route.call_count == 3  # the last request came from the cache


async def test_host_limiter_caps_rate_and_concurrency():
    import asyncio

    limiter = bridge.HostLimiter(rps=20, concurrency=2)
    active = peak = 0
    starts = []

    async def job():
        nonlocal active, peak
        async with limiter:
            starts.append(time.monotonic())
            active += 1
            peak = max(peak, active)
            await asyncio.sleep(0.03)
            active -= 1

    await asyncio.gather(*(job() for _ in range(10)))
    assert peak <= 2
    gaps = np.diff(sorted(starts))
    assert gaps.min() >= 0.045  # 20 rps -> 50 ms apart, allow timer slack


def test_burst_through_endpoint_respects_source_rate(settings, tmp_path):
    from fastapi.testclient import TestClient

    from layer_server.app import create_app

    app = create_app(settings.model_copy(update={"upstream_rps": 10, "upstream_concurrency": 4}))
    with TestClient(app) as client:
        add_wms_layer(app, crs=["EPSG:3857"])
        server = WmsServer()
        stamps = []

        def timed(request):
            stamps.append(time.monotonic())
            return server(request)

        with respx.mock:
            respx.get(url__startswith="https://wms.example").mock(side_effect=timed)
            import concurrent.futures as cf

            with cf.ThreadPoolExecutor(8) as pool:
                codes = list(
                    pool.map(
                        lambda i: client.get(f"/api/tiles/w:grad/4/{i}/5.png").status_code, range(8)
                    )
                )
    assert codes == [200] * 8
    rate = (len(stamps) - 1) / (max(stamps) - min(stamps))
    assert rate <= 11, rate


# --- colour decoding -----------------------------------------------------------------------


def test_decode_legend_entries_tolerance_and_masking():
    rgba = np.zeros((2, 3, 4), dtype=np.uint8)
    rgba[0, 0] = (255, 0, 0, 255)
    rgba[0, 1] = (0, 0, 254, 255)  # within tolerance of blue
    rgba[0, 2] = (10, 200, 10, 255)  # unmatched
    rgba[1, 0] = (255, 0, 0, 0)  # transparent
    rgba[1, 1] = (0, 0, 255, 255)
    rgba[1, 2] = (255, 0, 0, 255)
    legend = {
        "entries": [{"rgb": [255, 0, 0], "value": 1}, {"rgb": [0, 0, 255], "value": 2}],
        "tolerance": 2,
    }
    out = bridge.decode_legend(rgba, legend)
    assert out.mask.tolist() == [[False, False, True], [True, False, False]]
    assert out.filled(-1).tolist() == [[1, 2, -1], [-1, 2, 1]]


def test_decode_with_terracotta_colormap():
    from terracotta.cmaps import get_cmap

    cmap = get_cmap("viridis")
    rgba = np.stack([cmap[0], cmap[127], cmap[254]])[None, :, :].astype(np.uint8)
    out = bridge.decode_legend(rgba, {"colormap": "viridis", "range": [0, 254]})
    assert out.tolist()[0] == pytest.approx([0, 127, 254])


def test_values_path_decodes_a_paletted_wms_layer(client, app):
    add_wms_layer(app, crs=["EPSG:3857"])
    legend = {"entries": [{"rgb": [255, 0, 0], "value": 10}, {"rgb": [0, 0, 255], "value": 20}]}
    assert client.put("/api/layers/w:grad/legend", json=legend).status_code == 200
    tile = np.zeros((256, 256, 4), dtype=np.uint8)
    tile[:, :128] = (255, 0, 0, 255)
    tile[:, 128:200] = (0, 0, 255, 255)
    tile[:, 200:] = (7, 7, 7, 255)  # not in legend
    with respx.mock:
        respx.get(url__startswith="https://wms.example").mock(return_value=image_response(tile))
        from layer_server.db import Layer

        with app.state.sessions() as s:
            layer = s.get(Layer, "w:grad")
            values = client.portal.call(app.state.tiles.values, layer, 3, 4, 2)
    assert values[0, 0] == 10 and values[0, 150] == 20
    assert values.mask[:, 200:].all() and not values.mask[:, :200].any()


def test_legend_validation(client, app):
    add_wms_layer(app, crs=["EPSG:3857"])
    assert client.put("/api/layers/w:grad/legend", json={}).status_code == 422
    assert (
        client.put(
            "/api/layers/w:grad/legend", json={"colormap": "nope", "range": [0, 1]}
        ).status_code
        == 422
    )
    r = client.put("/api/layers/w:grad/legend", json={"colormap": "viridis", "range": [0, 1]})
    assert r.json()["legend"]["colormap"] == "viridis"
