"""One tile path for every catalog layer: Terracotta datasets and remote WMS/WMTS layers."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import diskcache
import httpx
import numpy as np
from rasterio.warp import Resampling
from starlette.concurrency import run_in_threadpool

from . import bridge, ogc, timedim
from .config import Settings
from .db import Layer, Source


class TileRequestError(Exception):
    """Client error (bad time, bad tile index, layer cannot be decoded)."""


@dataclass
class TileOptions:
    time: str | None = None
    style: str | None = None
    # Terracotta-only styling, passed straight to its singleband handler
    colormap: str | None = None
    stretch_range: tuple[float, float] | None = None

    def cache_key(self) -> str:
        return f"{self.time}|{self.style}|{self.colormap}|{self.stretch_range}"


@lru_cache(maxsize=64)
def _parsed(source_id: str, fetched_at: str, xml: str, kind: str, url: str) -> ogc.ParsedService:
    return ogc.parse_capabilities(xml, kind, url)


def parsed_source(source: Source) -> ogc.ParsedService:
    return _parsed(
        source.id, str(source.fetched_at), source.capabilities_xml, source.kind, source.url
    )


@dataclass
class TileService:
    settings: Settings
    client: httpx.AsyncClient
    limiters: bridge.Limiters = field(init=False)
    cache: diskcache.Cache = field(init=False)

    def __post_init__(self) -> None:
        self.limiters = bridge.Limiters(
            self.settings.upstream_rps, self.settings.upstream_concurrency
        )
        self.settings.tile_cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache = diskcache.Cache(
            str(self.settings.tile_cache_dir),
            size_limit=self.settings.tile_cache_size_mb * 1024 * 1024,
        )

    def close(self) -> None:
        self.cache.close()

    # -- public ---------------------------------------------------------------------------

    async def png(self, layer: Layer, z: int, x: int, y: int, options: TileOptions) -> bytes:
        if not bridge.valid_tile(z, x, y):
            raise TileRequestError(f"No tile {z}/{x}/{y} on the Web Mercator grid")
        if layer.source_kind == "terracotta":
            if options.time:
                raise TileRequestError("This layer has no time dimension")
            return await self._terracotta_png(layer, z, x, y, options)

        when = self._resolve_time(layer, options.time)
        if not bridge.intersects(layer.bounds, z, x, y):
            return bridge.transparent_png()
        key = f"png|{layer.id}|{z}/{x}/{y}|{options.cache_key()}|{when}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        rgba = await self._remote_rgba(layer, z, x, y, when, options.style, Resampling.bilinear)
        data = bridge.encode_png(rgba)
        self.cache.set(key, data, expire=self.settings.tile_cache_ttl)
        return data

    async def values(
        self, layer: Layer, z: int, x: int, y: int, time: str | None = None
    ) -> np.ma.MaskedArray:
        """Legend values for a remote layer tile, for compute. Unmatched colours are masked."""
        if layer.source_kind == "terracotta":
            raise TileRequestError("Terracotta layers are read directly, not decoded")
        if not layer.legend:
            raise TileRequestError(f"Layer {layer.id} has no declared legend")
        fmt = bridge.pick_format(layer.formats)
        if "jpeg" in fmt or "jpg" in fmt:
            raise TileRequestError(f"Layer {layer.id} is only available as lossy {fmt}")
        when = self._resolve_time(layer, time)
        if not bridge.intersects(layer.bounds, z, x, y):
            return np.ma.masked_all((bridge.TILE_SIZE, bridge.TILE_SIZE))
        key = f"rgba-nearest|{layer.id}|{z}/{x}/{y}|{when}"
        rgba = self.cache.get(key)
        if rgba is None:
            rgba = await self._remote_rgba(layer, z, x, y, when, None, Resampling.nearest)
            self.cache.set(key, rgba, expire=self.settings.tile_cache_ttl)
        return bridge.decode_legend(rgba, layer.legend)

    # -- internals ------------------------------------------------------------------------

    @staticmethod
    def _resolve_time(layer: Layer, requested: str | None) -> str | None:
        try:
            return timedim.resolve(layer.time, requested)
        except timedim.TimeError as exc:
            raise TileRequestError(str(exc)) from exc

    async def _remote_rgba(
        self,
        layer: Layer,
        z: int,
        x: int,
        y: int,
        when: str | None,
        style: str | None,
        resampling: Resampling,
    ) -> np.ndarray:
        source = layer.source
        upstream = bridge.Upstream(
            client=self.client,
            limiters=self.limiters,
            timeout=self.settings.tile_timeout,
            max_rps=source.max_rps if source else None,
            max_concurrency=source.max_concurrency if source else None,
        )
        style = style or (layer.styles[0] if layer.styles else None)
        if layer.source_kind == "wms":
            return await bridge.wms_tile(
                upstream,
                layer.connection,
                layer.crs,
                layer.formats,
                style,
                when,
                z,
                x,
                y,
                resampling,
            )
        if layer.source_kind == "wmts":
            if source is None:
                raise bridge.BridgeError("WMTS layer has no source")
            sets = (await run_in_threadpool(parsed_source, source)).tile_matrix_sets
            return await bridge.wmts_tile(
                upstream,
                layer.connection,
                layer.tile_matrix_sets,
                sets,
                layer.formats,
                style,
                when,
                z,
                x,
                y,
                resampling,
                self.settings.max_source_tiles,
            )
        raise bridge.BridgeError(f"Unknown source kind {layer.source_kind}")

    async def _terracotta_png(
        self, layer: Layer, z: int, x: int, y: int, options: TileOptions
    ) -> bytes:
        from terracotta import exceptions
        from terracotta.handlers.singleband import singleband

        keys = layer.connection["keys"]

        def render() -> bytes:
            try:
                return singleband(
                    keys,
                    tile_xyz=(x, y, z),
                    colormap=options.colormap,
                    stretch_range=options.stretch_range,
                ).read()
            except exceptions.TileOutOfBoundsError:
                return bridge.transparent_png()
            except exceptions.InvalidArgumentsError as exc:
                raise TileRequestError(str(exc)) from exc

        return await run_in_threadpool(render)
