"""Fetch and parse WMS / WMTS capabilities into source-neutral records."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from lxml import etree
from owslib.map.wms111 import WebMapService_1_1_1
from owslib.map.wms130 import WebMapService_1_3_0
from owslib.wmts import WebMapTileService


class CapabilitiesError(Exception):
    """The capabilities document could not be fetched or understood."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.status_code = status_code


@dataclass
class ParsedLayer:
    name: str
    title: str
    abstract: str | None
    bounds: list[float] | None
    crs: list[str]
    formats: list[str]
    styles: list[str]
    tile_matrix_sets: list[str]
    time: dict[str, Any] | None
    attribution: str | None
    attribution_url: str | None
    connection: dict[str, Any]


@dataclass
class TileMatrix:
    id: str
    scale_denominator: float
    top_left: tuple[float, float]  # (x, y) in the matrix set's CRS, easting/longitude first
    tile_width: int
    tile_height: int
    matrix_width: int
    matrix_height: int


@dataclass
class TileMatrixSet:
    id: str
    crs: str  # normalised, e.g. "EPSG:3857"
    matrices: list[TileMatrix]


@dataclass
class ParsedService:
    kind: str  # "wms" | "wmts"
    version: str
    title: str
    provider: str | None
    licence: str | None
    layers: dict[str, ParsedLayer] = field(default_factory=dict)
    tile_matrix_sets: dict[str, TileMatrixSet] = field(default_factory=dict)


_NONE_VALUES = {"", "none", "no conditions apply", "n/a", "unknown"}


def _meaningful(text: str | None) -> str | None:
    if text is None:
        return None
    text = text.strip()
    return None if text.lower() in _NONE_VALUES else text


def capabilities_url(url: str, kind: str | None) -> str:
    """Add GetCapabilities KVP parameters to a bare service URL.

    URLs that already point at a document (``...Capabilities.xml``) or carry a ``request``
    parameter are left alone.
    """
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query))
    if parts.path.lower().endswith(".xml") or any(k.lower() == "request" for k in query):
        return url
    service = (kind or "wms").upper()
    query.update({"service": service, "request": "GetCapabilities"})
    if service == "WMS":
        query.setdefault("version", "1.3.0")
    return urlunsplit(parts._replace(query=urlencode(query)))


async def fetch_capabilities(
    url: str, kind: str | None, *, client: httpx.AsyncClient, timeout: float
) -> str:
    target = capabilities_url(url, kind)
    try:
        response = await client.get(target, timeout=timeout, follow_redirects=True)
    except httpx.TimeoutException as exc:
        raise CapabilitiesError(f"Timed out after {timeout:g}s fetching {target}", 504) from exc
    except httpx.HTTPError as exc:
        raise CapabilitiesError(f"Could not reach {target}: {exc}", 502) from exc
    if response.status_code >= 400:
        raise CapabilitiesError(f"{target} answered HTTP {response.status_code}", 502)
    return response.text


def detect_kind(xml: str) -> str:
    try:
        root = etree.fromstring(xml.encode("utf-8"))
    except etree.XMLSyntaxError as exc:
        raise CapabilitiesError(f"Not a valid XML document: {exc}") from exc
    tag = etree.QName(root).localname
    if tag == "Capabilities" and "wmts" in (etree.QName(root).namespace or "").lower():
        return "wmts"
    if tag in ("WMS_Capabilities", "WMT_MS_Capabilities"):
        return "wms"
    if tag == "ServiceExceptionReport" or tag == "ExceptionReport":
        raise CapabilitiesError("The service returned an exception report instead of capabilities")
    raise CapabilitiesError(f"Unrecognised capabilities document (root element <{tag}>)")


def parse_capabilities(xml: str, kind: str | None, service_url: str) -> ParsedService:
    detected = detect_kind(xml)
    if kind and kind != detected:
        raise CapabilitiesError(f"Expected a {kind.upper()} document but got {detected.upper()}")
    try:
        if detected == "wmts":
            return _parse_wmts(xml, service_url)
        return _parse_wms(xml, service_url)
    except CapabilitiesError:
        raise
    except Exception as exc:  # OWSLib raises a variety of errors on malformed documents
        raise CapabilitiesError(f"Could not parse {detected.upper()} capabilities: {exc}") from exc


def _strip_kvp(url: str) -> str:
    parts = urlsplit(url)
    keep = [
        (k, v)
        for k, v in parse_qsl(parts.query)
        if k.lower() not in {"service", "request", "version"}
    ]
    return urlunsplit(parts._replace(query=urlencode(keep)))


def _bbox(raw: Any) -> list[float] | None:
    if not raw:
        return None
    west, south, east, north = (float(v) for v in raw[:4])
    return [west, south, east, north]


def _parse_wms(xml: str, service_url: str) -> ParsedService:
    version = "1.3.0" if "WMS_Capabilities" in xml[:2000] else "1.1.1"
    cls = WebMapService_1_3_0 if version == "1.3.0" else WebMapService_1_1_1
    wms = cls(service_url, version=version, xml=xml.encode("utf-8"))
    try:
        getmap = wms.getOperationByName("GetMap")
        formats = list(getmap.formatOptions)
        get_url = next(
            (m["url"] for m in getmap.methods if m.get("type", "").lower() == "get"),
            service_url,
        )
    except KeyError:
        formats, get_url = [], service_url

    service = ParsedService(
        kind="wms",
        version=version,
        title=wms.identification.title or service_url,
        provider=getattr(wms.provider, "name", None),
        licence=_meaningful(wms.identification.accessconstraints)
        or _meaningful(wms.identification.fees),
    )
    for name, layer in wms.contents.items():
        if not name:
            continue
        attribution = getattr(layer, "attribution", None) or {}
        time = None
        if getattr(layer, "timepositions", None):
            time = {
                "values": [t.strip() for t in layer.timepositions],
                "default": getattr(layer, "defaulttimeposition", None),
            }
        service.layers[name] = ParsedLayer(
            name=name,
            title=layer.title or name,
            abstract=layer.abstract,
            bounds=_bbox(layer.boundingBoxWGS84),
            crs=sorted(set(layer.crsOptions or [])),
            formats=formats,
            styles=list((layer.styles or {}).keys()),
            tile_matrix_sets=[],
            time=time,
            attribution=attribution.get("title"),
            attribution_url=attribution.get("url"),
            connection={"url": _strip_kvp(get_url), "version": version, "layer": name},
        )
    return service


_EPSG_URN = re.compile(r"(?:EPSG)(?::\d*)?:(\d+)$", re.I)


def _crs_code(crs: str | None) -> str | None:
    if not crs:
        return None
    match = _EPSG_URN.search(crs)
    return f"EPSG:{match.group(1)}" if match else crs


def _parse_wmts(xml: str, service_url: str) -> ParsedService:
    wmts = WebMapTileService(service_url, xml=xml.encode("utf-8"))
    ident = wmts.identification
    service = ParsedService(
        kind="wmts",
        version="1.0.0",
        title=ident.title or service_url,
        provider=getattr(wmts.provider, "name", None),
        licence=_meaningful(ident.accessconstraints) or _meaningful(ident.fees),
    )
    try:
        kvp_url = next(
            (
                m["url"]
                for m in wmts.getOperationByName("GetTile").methods
                if m.get("type", "").lower() == "get"
            ),
            None,
        )
    except KeyError:
        kvp_url = None

    for tms_id, tms in wmts.tilematrixsets.items():
        crs = _crs_code(tms.crs) or ""
        # URN EPSG:4326 means latitude first; CRS84 and projected CRSs are easting first.
        lat_first = crs == "EPSG:4326" and "EPSG" in (tms.crs or "").upper()
        matrices = []
        for m in tms.tilematrix.values():
            x0, y0 = m.topleftcorner
            matrices.append(
                TileMatrix(
                    id=m.identifier,
                    scale_denominator=float(m.scaledenominator),
                    top_left=(y0, x0) if lat_first else (x0, y0),
                    tile_width=int(m.tilewidth),
                    tile_height=int(m.tileheight),
                    matrix_width=int(m.matrixwidth),
                    matrix_height=int(m.matrixheight),
                )
            )
        if "CRS84" in (tms.crs or "").upper():
            crs = "EPSG:4326"
        service.tile_matrix_sets[tms_id] = TileMatrixSet(id=tms_id, crs=crs, matrices=matrices)

    for name, layer in wmts.contents.items():
        tms_ids = list(layer.tilematrixsetlinks.keys())
        crs = sorted(
            {
                code
                for tms in tms_ids
                if tms in wmts.tilematrixsets and (code := _crs_code(wmts.tilematrixsets[tms].crs))
            }
        )
        time = None
        for dim_name, dim in (layer.dimensions or {}).items():
            if dim_name.lower() == "time":
                time = {"values": dim.get("values", []), "default": dim.get("default")}
        rest = [
            {"format": r.get("format"), "template": r.get("template")}
            for r in layer.resourceURLs
            if r.get("resourceType") == "tile"
        ]
        service.layers[name] = ParsedLayer(
            name=name,
            title=layer.title or name,
            abstract=layer.abstract,
            bounds=_bbox(layer.boundingBoxWGS84),
            crs=crs,
            formats=list(layer.formats or []),
            styles=list((layer.styles or {}).keys()),
            tile_matrix_sets=tms_ids,
            time=time,
            attribution=None,
            attribution_url=None,
            connection={
                "url": _strip_kvp(kvp_url) if kvp_url else None,
                "version": "1.0.0",
                "layer": name,
                "rest_templates": rest,
            },
        )
    return service
