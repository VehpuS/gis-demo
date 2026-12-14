"""Remote WMS/WMTS layers as georeferenced tiles on the Web Mercator XYZ grid."""

from __future__ import annotations

import asyncio
import io
import math
import time as _time
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlsplit

import httpx
import numpy as np
from affine import Affine
from PIL import Image
from rasterio.crs import CRS
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject, transform_bounds

from . import ogc

TILE_SIZE = 256
ORIGIN = 20037508.342789244  # half the Web Mercator world width in metres
METRES_PER_DEGREE = 2 * math.pi * 6378137 / 360
WEB_MERCATOR = CRS.from_epsg(3857)
_MERCATOR_CODES = {"EPSG:3857", "EPSG:900913", "EPSG:102100", "EPSG:102113"}


class UpstreamError(Exception):
    """The remote server failed (5xx, timeout, non-image answer)."""


class BridgeError(Exception):
    """The request cannot be served for this layer (bad configuration, too large)."""


# --- tile geometry -------------------------------------------------------------------------


def mercator_bounds(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    size = 2 * ORIGIN / 2**z
    west = -ORIGIN + x * size
    north = ORIGIN - y * size
    return west, north - size, west + size, north


def wgs84_bounds(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    west, south, east, north = mercator_bounds(z, x, y)

    def lon(mx: float) -> float:
        return mx / ORIGIN * 180

    def lat(my: float) -> float:
        return math.degrees(2 * math.atan(math.exp(my / ORIGIN * math.pi)) - math.pi / 2)

    return lon(west), lat(south), lon(east), lat(north)


def valid_tile(z: int, x: int, y: int) -> bool:
    return 0 <= z <= 30 and 0 <= x < 2**z and 0 <= y < 2**z


def intersects(layer_bounds: list[float] | None, z: int, x: int, y: int) -> bool:
    if layer_bounds is None:
        return True
    west, south, east, north = wgs84_bounds(z, x, y)
    lw, ls, le, ln = layer_bounds
    return west < le and east > lw and south < ln and north > ls


@lru_cache(maxsize=1)
def transparent_png() -> bytes:
    return encode_png(np.zeros((TILE_SIZE, TILE_SIZE, 4), dtype=np.uint8))


def encode_png(rgba: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(buf, format="PNG", optimize=False)
    return buf.getvalue()


def decode_image(data: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(data)) as img:
        return np.asarray(img.convert("RGBA"))


def warp_rgba(
    src: np.ndarray,
    src_transform: Affine,
    src_crs: CRS,
    z: int,
    x: int,
    y: int,
    resampling: Resampling,
) -> np.ndarray:
    """Reproject an RGBA array onto the Mercator tile. Areas without data become transparent."""
    dst = np.zeros((4, TILE_SIZE, TILE_SIZE), dtype=np.uint8)
    dst_transform = from_bounds(*mercator_bounds(z, x, y), TILE_SIZE, TILE_SIZE)
    reproject(
        np.moveaxis(src, -1, 0),
        dst,
        src_transform=src_transform,
        src_crs=src_crs,
        dst_transform=dst_transform,
        dst_crs=WEB_MERCATOR,
        resampling=resampling,
        dst_nodata=0,
    )
    return np.moveaxis(dst, 0, -1)


# --- upstream politeness -------------------------------------------------------------------


class HostLimiter:
    """Caps concurrent requests and spaces request starts to at most ``rps`` per second."""

    def __init__(self, rps: float, concurrency: int):
        self.interval = 1.0 / rps
        self.semaphore = asyncio.Semaphore(concurrency)
        self._next_start = 0.0
        self._lock = asyncio.Lock()

    async def __aenter__(self) -> None:
        await self.semaphore.acquire()
        async with self._lock:
            now = _time.monotonic()
            start = max(now, self._next_start)
            self._next_start = start + self.interval
        if start > now:
            await asyncio.sleep(start - now)

    async def __aexit__(self, *exc) -> None:
        self.semaphore.release()


class Limiters:
    def __init__(self, default_rps: float, default_concurrency: int):
        self.default_rps = default_rps
        self.default_concurrency = default_concurrency
        self._hosts: dict[str, HostLimiter] = {}

    def for_url(self, url: str, rps: float | None, concurrency: int | None) -> HostLimiter:
        host = urlsplit(url).netloc
        if host not in self._hosts:
            self._hosts[host] = HostLimiter(
                rps or self.default_rps, concurrency or self.default_concurrency
            )
        return self._hosts[host]


@dataclass
class Upstream:
    client: httpx.AsyncClient
    limiters: Limiters
    timeout: float
    max_rps: float | None = None
    max_concurrency: int | None = None

    async def get_image(
        self, url: str, params: dict[str, str] | None = None, *, missing_ok: bool = False
    ) -> np.ndarray | None:
        limiter = self.limiters.for_url(url, self.max_rps, self.max_concurrency)
        async with limiter:
            try:
                response = await self.client.get(url, params=params, timeout=self.timeout)
            except httpx.TimeoutException as exc:
                raise UpstreamError(f"{urlsplit(url).netloc} timed out") from exc
            except httpx.HTTPError as exc:
                raise UpstreamError(f"Could not reach {urlsplit(url).netloc}: {exc}") from exc
        if missing_ok and response.status_code in (204, 404):
            return None
        if response.status_code >= 400:
            raise UpstreamError(f"{urlsplit(url).netloc} answered HTTP {response.status_code}")
        ctype = response.headers.get("content-type", "")
        if not ctype.startswith("image/"):
            snippet = " ".join(response.text[:300].split())
            raise UpstreamError(f"{urlsplit(url).netloc} returned {ctype or 'no image'}: {snippet}")
        try:
            return decode_image(response.content)
        except Exception as exc:  # PIL raises several types
            raise UpstreamError(f"{urlsplit(url).netloc} returned an unreadable image") from exc


# --- WMS -----------------------------------------------------------------------------------


def pick_format(formats: list[str]) -> str:
    for preferred in ("image/png", "image/png8", "image/jpeg"):
        if preferred in formats:
            return preferred
    return next((f for f in formats if f.startswith("image/")), "image/png")


async def wms_tile(
    upstream: Upstream,
    connection: dict,
    crs_options: list[str],
    formats: list[str],
    style: str | None,
    when: str | None,
    z: int,
    x: int,
    y: int,
    resampling: Resampling,
) -> np.ndarray:
    version = connection.get("version", "1.3.0")
    params = {
        "SERVICE": "WMS",
        "REQUEST": "GetMap",
        "VERSION": version,
        "LAYERS": connection["layer"],
        "STYLES": style or "",
        "FORMAT": pick_format(formats),
        "TRANSPARENT": "TRUE",
    }
    if when:
        params["TIME"] = when
    crs_key = "CRS" if version == "1.3.0" else "SRS"
    mercator = next((c for c in crs_options if c.upper() in _MERCATOR_CODES), None)
    if mercator or not crs_options:
        west, south, east, north = mercator_bounds(z, x, y)
        params.update(
            {
                crs_key: mercator or "EPSG:3857",
                "BBOX": f"{west},{south},{east},{north}",
                "WIDTH": str(TILE_SIZE),
                "HEIGHT": str(TILE_SIZE),
            }
        )
        image = await upstream.get_image(connection["url"], params)
        assert image is not None
        if image.shape[:2] != (TILE_SIZE, TILE_SIZE):
            image = np.asarray(Image.fromarray(image).resize((TILE_SIZE, TILE_SIZE)))
        return image

    if "EPSG:4326" not in [c.upper() for c in crs_options] and "CRS:84" not in crs_options:
        raise BridgeError(
            f"Layer offers neither Web Mercator nor EPSG:4326 (has {', '.join(crs_options)})"
        )
    # Fetch a slightly larger geographic box and warp it onto the Mercator tile.
    west, south, east, north = wgs84_bounds(z, x, y)
    pad_x, pad_y = (east - west) / 16, (north - south) / 16
    west, east = west - pad_x, east + pad_x
    south, north = max(south - pad_y, -90.0), min(north + pad_y, 90.0)
    size = TILE_SIZE + TILE_SIZE // 8
    use_crs84 = "EPSG:4326" not in [c.upper() for c in crs_options]
    if version == "1.3.0" and not use_crs84:
        bbox = f"{south},{west},{north},{east}"  # EPSG:4326 is latitude-first in WMS 1.3.0
    else:
        bbox = f"{west},{south},{east},{north}"
    params.update(
        {
            crs_key: "CRS:84" if use_crs84 else "EPSG:4326",
            "BBOX": bbox,
            "WIDTH": str(size),
            "HEIGHT": str(size),
        }
    )
    image = await upstream.get_image(connection["url"], params)
    assert image is not None
    src_transform = from_bounds(west, south, east, north, image.shape[1], image.shape[0])
    return warp_rgba(image, src_transform, CRS.from_epsg(4326), z, x, y, resampling)


# --- WMTS ----------------------------------------------------------------------------------


def _metres_per_unit(crs: CRS) -> float:
    return METRES_PER_DEGREE if crs.is_geographic else 1.0


def choose_matrix(tms: ogc.TileMatrixSet, crs: CRS, target_res: float) -> ogc.TileMatrix:
    """The coarsest matrix at least as fine as ``target_res``, else the finest one."""
    mpu = _metres_per_unit(crs)
    by_res = sorted(tms.matrices, key=lambda m: m.scale_denominator, reverse=True)  # coarse to fine
    for matrix in by_res:
        if matrix.scale_denominator * 0.00028 / mpu <= target_res * 1.001:
            return matrix
    return by_res[-1]


def _fill_template(template: str, values: dict[str, str]) -> str:
    for key, value in values.items():
        template = template.replace("{" + key + "}", value)
    return template


def pick_tile_matrix_set(
    layer_tms: list[str], sets: dict[str, ogc.TileMatrixSet]
) -> ogc.TileMatrixSet:
    available = [sets[t] for t in layer_tms if t in sets]
    if not available:
        raise BridgeError("Layer has no usable tile matrix set")
    # Prefer Web Mercator (no warping), then anything else.
    return sorted(available, key=lambda t: t.crs.upper() not in _MERCATOR_CODES)[0]


async def wmts_tile(
    upstream: Upstream,
    connection: dict,
    layer_tms: list[str],
    sets: dict[str, ogc.TileMatrixSet],
    formats: list[str],
    style: str | None,
    when: str | None,
    z: int,
    x: int,
    y: int,
    resampling: Resampling,
    max_source_tiles: int,
) -> np.ndarray:
    tms = pick_tile_matrix_set(layer_tms, sets)
    tms_crs = WEB_MERCATOR if tms.crs.upper() in _MERCATOR_CODES else CRS.from_user_input(tms.crs)
    target = mercator_bounds(z, x, y)
    if tms_crs == WEB_MERCATOR:
        bounds = target
        target_res = (target[2] - target[0]) / TILE_SIZE
    else:
        bounds = transform_bounds(WEB_MERCATOR, tms_crs, *target, densify_pts=21)
        target_res = (bounds[2] - bounds[0]) / TILE_SIZE
    matrix = choose_matrix(tms, tms_crs, target_res)
    res = matrix.scale_denominator * 0.00028 / _metres_per_unit(tms_crs)
    span_x, span_y = matrix.tile_width * res, matrix.tile_height * res
    tlx, tly = matrix.top_left
    eps = 1e-9
    col0 = max(0, math.floor((bounds[0] - tlx) / span_x + eps))
    col1 = min(matrix.matrix_width - 1, math.floor((bounds[2] - tlx) / span_x - eps))
    row0 = max(0, math.floor((tly - bounds[3]) / span_y + eps))
    row1 = min(matrix.matrix_height - 1, math.floor((tly - bounds[1]) / span_y - eps))
    if col1 < col0 or row1 < row0:
        return np.zeros((TILE_SIZE, TILE_SIZE, 4), dtype=np.uint8)
    count = (col1 - col0 + 1) * (row1 - row0 + 1)
    if count > max_source_tiles:
        raise BridgeError(f"Tile needs {count} source tiles (limit {max_source_tiles})")

    fmt = pick_format(formats)
    rest = [t for t in connection.get("rest_templates", []) if t.get("template")]
    template = next((t["template"] for t in rest if t.get("format") == fmt), None) or (
        rest[0]["template"] if rest else None
    )
    style = style or "default"

    async def fetch(col: int, row: int) -> np.ndarray | None:
        if template:
            values = {
                "TileMatrixSet": tms.id,
                "TileMatrix": matrix.id,
                "TileRow": str(row),
                "TileCol": str(col),
                "Style": style,
                "style": style,
            }
            if when:
                values.update({"Time": when, "time": when, "TIME": when})
            return await upstream.get_image(_fill_template(template, values), missing_ok=True)
        if not connection.get("url"):
            raise BridgeError("Layer has neither a REST template nor a KVP GetTile URL")
        params = {
            "SERVICE": "WMTS",
            "REQUEST": "GetTile",
            "VERSION": "1.0.0",
            "LAYER": connection["layer"],
            "STYLE": style,
            "FORMAT": fmt,
            "TILEMATRIXSET": tms.id,
            "TILEMATRIX": matrix.id,
            "TILEROW": str(row),
            "TILECOL": str(col),
        }
        if when:
            params["TIME"] = when
        return await upstream.get_image(connection["url"], params, missing_ok=True)

    cells = [(c, r) for r in range(row0, row1 + 1) for c in range(col0, col1 + 1)]
    images = await asyncio.gather(*(fetch(c, r) for c, r in cells))

    th, tw = matrix.tile_height, matrix.tile_width
    mosaic = np.zeros(((row1 - row0 + 1) * th, (col1 - col0 + 1) * tw, 4), dtype=np.uint8)
    for (c, r), img in zip(cells, images, strict=True):
        if img is None:
            continue
        h, w = min(img.shape[0], th), min(img.shape[1], tw)
        oy, ox = (r - row0) * th, (c - col0) * tw
        mosaic[oy : oy + h, ox : ox + w] = img[:h, :w]

    src_transform = Affine(res, 0, tlx + col0 * span_x, 0, -res, tly - row0 * span_y)
    exact = (
        tms_crs == WEB_MERCATOR
        and count == 1
        and (tw, th) == (TILE_SIZE, TILE_SIZE)
        and abs(res - target_res) <= target_res * 1e-6
        and abs(src_transform.c - target[0]) <= res * 1e-3
        and abs(src_transform.f - target[3]) <= res * 1e-3
    )
    if exact:
        return mosaic
    return warp_rgba(mosaic, src_transform, tms_crs, z, x, y, resampling)


# --- colour decoding -----------------------------------------------------------------------


def decode_legend(rgba: np.ndarray, legend: dict) -> np.ma.MaskedArray:
    """Map pixel colours to legend values. Transparent and unmatched pixels are masked."""
    rgb = rgba[..., :3].astype(np.int32)
    transparent = rgba[..., 3] == 0
    if legend.get("entries"):
        colours = np.array([e["rgb"] for e in legend["entries"]], dtype=np.int32)
        values = np.array([e["value"] for e in legend["entries"]], dtype="float64")
    elif legend.get("colormap"):
        from terracotta.cmaps import get_cmap

        lo, hi = legend["range"]
        colours = get_cmap(legend["colormap"])[:, :3].astype(np.int32)
        values = np.linspace(lo, hi, len(colours))
    else:
        raise BridgeError("Legend needs either 'entries' or 'colormap' and 'range'")
    tolerance = int(legend.get("tolerance", 0))
    # Max per-channel distance from every pixel to every legend colour: (H, W, N)
    diff = np.abs(rgb[..., None, :] - colours[None, None, :, :]).max(axis=-1)
    best = diff.argmin(axis=-1)
    matched = np.take_along_axis(diff, best[..., None], axis=-1)[..., 0] <= tolerance
    return np.ma.MaskedArray(values[best], mask=transparent | ~matched)
