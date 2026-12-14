"""Mock OGC servers that render images from the requested geometry, for georeferencing tests."""

from __future__ import annotations

import io
import math
from urllib.parse import parse_qs, urlsplit

import httpx
import numpy as np
from PIL import Image

from layer_server import catalog, ogc
from layer_server.bridge import ORIGIN, TILE_SIZE, mercator_bounds
from layer_server.db import Layer
from tests.conftest import fixture_text


def png(rgba: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(rgba.astype(np.uint8), "RGBA").save(buf, format="PNG")
    return buf.getvalue()


def image_response(rgba: np.ndarray) -> httpx.Response:
    return httpx.Response(200, content=png(rgba), headers={"content-type": "image/png"})


def gradient(lons: np.ndarray, lats: np.ndarray) -> np.ndarray:
    """Colour encodes position: red = longitude, green = latitude."""
    r = (lons + 180) / 360 * 255
    g = (lats + 90) / 180 * 255
    out = np.zeros(lons.shape + (4,), dtype=np.float64)
    out[..., 0], out[..., 1], out[..., 3] = r, g, 255
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def mercator_pixel_lonlat(z: int, x: int, y: int) -> tuple[np.ndarray, np.ndarray]:
    west, south, east, north = mercator_bounds(z, x, y)
    size = (east - west) / TILE_SIZE
    mx = west + (np.arange(TILE_SIZE) + 0.5) * size
    my = north - (np.arange(TILE_SIZE) + 0.5) * size
    mxx, myy = np.meshgrid(mx, my)
    lons = mxx / ORIGIN * 180
    lats = np.degrees(2 * np.arctan(np.exp(myy / ORIGIN * math.pi)) - math.pi / 2)
    return lons, lats


class WmsServer:
    """Answers GetMap in EPSG:3857 or EPSG:4326 (lat-first for 1.3.0) with the gradient."""

    def __init__(self) -> None:
        self.requests: list[dict[str, str]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        q = {k.upper(): v[0] for k, v in parse_qs(urlsplit(str(request.url)).query).items()}
        self.requests.append(q)
        width, height = int(q["WIDTH"]), int(q["HEIGHT"])
        bbox = [float(v) for v in q["BBOX"].split(",")]
        crs = q.get("CRS") or q.get("SRS")
        if crs == "EPSG:4326" and q["VERSION"] == "1.3.0":
            south, west, north, east = bbox
        else:
            west, south, east, north = bbox
        xs = west + (np.arange(width) + 0.5) * (east - west) / width
        ys = north - (np.arange(height) + 0.5) * (north - south) / height
        xx, yy = np.meshgrid(xs, ys)
        if crs == "EPSG:3857":
            lons = xx / ORIGIN * 180
            lats = np.degrees(2 * np.arctan(np.exp(yy / ORIGIN * math.pi)) - math.pi / 2)
        else:
            lons, lats = xx, yy
        return image_response(gradient(lons, lats))


class GeographicWmtsServer:
    """Serves the 'gradient' layer of wmts_geographic.xml (CRS84, 512 px tiles) by KVP."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        q = {k.upper(): v[0] for k, v in parse_qs(urlsplit(str(request.url)).query).items()}
        z, row, col = int(q["TILEMATRIX"]), int(q["TILEROW"]), int(q["TILECOL"])
        res = 0.5625 / 2**z
        west, north = -180 + col * 512 * res, 90 - row * 512 * res
        xs = west + (np.arange(512) + 0.5) * res
        ys = north - (np.arange(512) + 0.5) * res
        lons, lats = np.meshgrid(xs, ys)
        return image_response(gradient(lons, lats))


def add_wms_layer(app, *, crs: list[str], layer_id="w:grad", version="1.3.0", **extra) -> str:
    with app.state.sessions.begin() as s:
        s.add(
            Layer(
                id=layer_id,
                source_kind="wms",
                name="grad",
                title="Gradient",
                west=extra.pop("west", -180),
                south=extra.pop("south", -85),
                east=extra.pop("east", 180),
                north=extra.pop("north", 85),
                crs=crs,
                formats=["image/png"],
                styles=[],
                tile_matrix_sets=[],
                connection={"url": "https://wms.example/wms", "version": version, "layer": "grad"},
                **extra,
            )
        )
    return layer_id


def add_wmts_source(app, fixture: str, url: str, slug: str, layers: list[str]) -> None:
    xml = fixture_text(fixture)
    parsed = ogc.parse_capabilities(xml, "wmts", url)
    with app.state.sessions.begin() as s:
        src = catalog.save_source(
            s,
            url=url,
            xml=xml,
            parsed=parsed,
            slug=slug,
            title=None,
            licence="open",
            attribution="test",
            attribution_url=None,
        )
        catalog.import_layers(s, src, parsed, layers)
