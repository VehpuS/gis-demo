"""Catalog operations: search, OGC source registration and Terracotta sync."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from . import ogc, terracotta_store
from .db import Layer, Source

TC_PREFIX = "tc:"


class CatalogError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


# --- queries -------------------------------------------------------------------------------


@dataclass
class LayerQuery:
    q: str | None = None
    kind: str | None = None
    bbox: tuple[float, float, float, float] | None = None
    has_time: bool | None = None
    limit: int = 100
    offset: int = 0


def search_layers(session: Session, query: LayerQuery) -> tuple[int, list[Layer]]:
    stmt = select(Layer)
    if query.q:
        pattern = f"%{query.q.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Layer.title).like(pattern),
                func.lower(func.coalesce(Layer.abstract, "")).like(pattern),
                func.lower(Layer.name).like(pattern),
            )
        )
    if query.kind:
        stmt = stmt.where(Layer.source_kind == query.kind)
    if query.bbox:
        west, south, east, north = query.bbox
        stmt = stmt.where(
            Layer.west <= east, Layer.east >= west, Layer.south <= north, Layer.north >= south
        )
    if query.has_time is True:
        stmt = stmt.where(Layer.time.is_not(None))
    elif query.has_time is False:
        stmt = stmt.where(Layer.time.is_(None))
    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = session.scalars(
        stmt.order_by(Layer.source_kind, Layer.title).limit(query.limit).offset(query.offset)
    ).all()
    return total, list(rows)


# --- OGC sources ---------------------------------------------------------------------------


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:64] or "source"


def remote_layer_id(source_id: str, layer_name: str) -> str:
    return f"{source_id}:{layer_name}"


def _unique_slug(session: Session, base: str) -> str:
    slug, n = base, 2
    while session.get(Source, slug) is not None:
        slug = f"{base}-{n}"
        n += 1
    return slug


def save_source(
    session: Session,
    *,
    url: str,
    xml: str,
    parsed: ogc.ParsedService,
    slug: str | None,
    title: str | None,
    licence: str | None,
    attribution: str | None,
    attribution_url: str | None,
    max_rps: float | None = None,
    max_concurrency: int | None = None,
) -> Source:
    """Create or update a source after a successful capabilities fetch.

    Fails without touching the database when no licence or attribution can be determined.
    """
    licence = licence or parsed.licence
    attribution = attribution or parsed.provider
    if not licence or not attribution:
        missing = [n for n, v in (("licence", licence), ("attribution", attribution)) if not v]
        raise CatalogError(
            f"The capabilities document has no {' or '.join(missing)}; "
            f"supply {' and '.join(missing)} when registering this source",
            422,
        )

    source = session.scalar(select(Source).where(Source.url == url))
    if source is None:
        if slug and session.get(Source, slug) is not None:
            raise CatalogError(f"A source with id '{slug}' already exists", 409)
        source = Source(id=slug or _unique_slug(session, slugify(title or parsed.title)), url=url)
        session.add(source)
    source.kind = parsed.kind
    source.version = parsed.version
    source.title = title or parsed.title
    source.licence = licence
    source.attribution = attribution
    source.attribution_url = attribution_url or source.attribution_url
    source.capabilities_xml = xml
    if max_rps is not None:
        source.max_rps = max_rps
    if max_concurrency is not None:
        source.max_concurrency = max_concurrency
    return source


def _apply_parsed_layer(layer: Layer, source: Source, parsed: ogc.ParsedLayer) -> None:
    layer.source_kind = source.kind
    layer.source_id = source.id
    layer.name = parsed.name
    layer.title = parsed.title
    layer.abstract = parsed.abstract
    layer.west, layer.south, layer.east, layer.north = parsed.bounds or (None,) * 4
    layer.crs = parsed.crs
    layer.formats = parsed.formats
    layer.styles = parsed.styles
    layer.tile_matrix_sets = parsed.tile_matrix_sets
    layer.time = parsed.time
    layer.licence = source.licence
    # A layer-level attribution in the document wins over the source-level one.
    layer.attribution = parsed.attribution or source.attribution
    layer.attribution_url = parsed.attribution_url or source.attribution_url
    layer.connection = parsed.connection


def import_layers(
    session: Session, source: Source, parsed: ogc.ParsedService, names: Iterable[str]
) -> list[Layer]:
    names = list(dict.fromkeys(names))
    unknown = [n for n in names if n not in parsed.layers]
    if unknown:
        raise CatalogError(f"Not offered by this source: {', '.join(unknown)}", 404)
    imported = []
    for name in names:
        layer_id = remote_layer_id(source.id, name)
        layer = session.get(Layer, layer_id) or Layer(id=layer_id)
        _apply_parsed_layer(layer, source, parsed.layers[name])
        session.add(layer)
        imported.append(layer)
    return imported


def reapply_source(session: Session, source: Source, parsed: ogc.ParsedService) -> list[str]:
    """Refresh metadata of already imported layers; drop ones the service no longer offers."""
    removed = []
    for layer in list(source.layers):
        if layer.name in parsed.layers:
            _apply_parsed_layer(layer, source, parsed.layers[layer.name])
        else:
            removed.append(layer.id)
            session.delete(layer)
    return removed


def parse_source(source: Source) -> ogc.ParsedService:
    return ogc.parse_capabilities(source.capabilities_xml, source.kind, source.url)


# --- Terracotta ----------------------------------------------------------------------------


def terracotta_layer_id(keys: Iterable[str]) -> str:
    return TC_PREFIX + "/".join(keys)


def _tc_layer(layer: Layer, keys: tuple[str, ...], key_names: list[str], meta: dict) -> None:
    extra: dict[str, Any] = meta.get("metadata") or {}
    layer.source_kind = "terracotta"
    layer.source_id = None
    layer.name = "/".join(keys)
    layer.title = extra.get("title") or " / ".join(keys)
    layer.abstract = extra.get("abstract")
    layer.west, layer.south, layer.east, layer.north = meta["bounds"]
    layer.crs = ["EPSG:3857"]  # Terracotta serves Web Mercator XYZ tiles
    layer.formats = ["image/png"]
    layer.styles = []
    layer.tile_matrix_sets = []
    layer.time = extra.get("time")
    value_range = meta.get("range") or (None, None)
    layer.value_min, layer.value_max = value_range
    layer.unit = extra.get("unit")
    layer.licence = extra.get("licence")
    layer.attribution = extra.get("attribution")
    layer.attribution_url = extra.get("attribution_url")
    layer.connection = {"keys": dict(zip(key_names, keys, strict=True)), "path": "/".join(keys)}


def sync_terracotta(session: Session, driver) -> dict[str, list[str]]:
    """Mirror every Terracotta dataset as a catalog layer, adding, updating and removing."""
    datasets = terracotta_store.list_datasets(driver)
    key_names = list(driver.key_names)
    existing = {
        layer.id: layer
        for layer in session.scalars(select(Layer).where(Layer.source_kind == "terracotta"))
    }
    added, updated = [], []
    for keys, meta in datasets.items():
        layer_id = terracotta_layer_id(keys)
        layer = existing.pop(layer_id, None)
        if layer is None:
            layer = Layer(id=layer_id)
            session.add(layer)
            added.append(layer_id)
        else:
            updated.append(layer_id)
        _tc_layer(layer, keys, key_names, meta)
    for layer in existing.values():
        session.delete(layer)
    return {"added": added, "updated": updated, "removed": list(existing)}
