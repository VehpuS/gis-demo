"""Catalog HTTP API, mounted under ``/api``."""

from __future__ import annotations

from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from . import bridge, catalog, ogc
from .db import Layer, Source
from .schemas import (
    ImportLayersIn,
    LayerOut,
    LayerPage,
    LayerPreview,
    LegendIn,
    RefreshOut,
    SourceIn,
    SourceKind,
    SourceOut,
)
from .tiles import TileOptions, TileRequestError, TileService

router = APIRouter()


def get_session(request: Request):
    with request.app.state.sessions() as session:
        yield session


def get_http(request: Request) -> httpx.AsyncClient:
    return request.app.state.http


SessionDep = Annotated[Session, Depends(get_session)]


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if bbox is None:
        return None
    try:
        west, south, east, north = (float(v) for v in bbox.split(","))
    except ValueError as exc:
        raise HTTPException(400, "bbox must be 'west,south,east,north' in degrees") from exc
    if west > east or south > north:
        raise HTTPException(400, "bbox must have west <= east and south <= north")
    return west, south, east, north


def _source_out(source: Source, parsed: ogc.ParsedService) -> SourceOut:
    imported = {layer.name for layer in source.layers}
    return SourceOut(
        id=source.id,
        kind=source.kind,  # type: ignore[arg-type]
        url=source.url,
        title=source.title,
        version=source.version,
        licence=source.licence,
        attribution=source.attribution,
        attribution_url=source.attribution_url,
        layers=[
            LayerPreview(
                name=layer.name,
                title=layer.title,
                abstract=layer.abstract,
                bounds=layer.bounds,
                has_time=layer.time is not None,
                imported=layer.name in imported,
            )
            for layer in parsed.layers.values()
        ],
    )


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/layers", response_model=LayerPage)
def list_layers(
    session: SessionDep,
    q: str | None = Query(None, description="Text search in title, abstract and name"),
    kind: SourceKind | None = None,
    bbox: str | None = Query(None, description="west,south,east,north in WGS84 degrees"),
    has_time: bool | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> LayerPage:
    total, layers = catalog.search_layers(
        session,
        catalog.LayerQuery(
            q=q, kind=kind, bbox=_parse_bbox(bbox), has_time=has_time, limit=limit, offset=offset
        ),
    )
    return LayerPage(total=total, layers=[LayerOut.model_validate(x) for x in layers])


@router.put("/layers/{layer_id:path}/legend", response_model=LayerOut)
def set_legend(layer_id: str, body: LegendIn, session: SessionDep) -> LayerOut:
    """Declare how a remote layer's colours map back to values, so compute can use it."""
    layer = session.get(Layer, layer_id)
    if layer is None:
        raise HTTPException(404, f"No layer '{layer_id}'")
    if layer.source_kind == "terracotta":
        raise HTTPException(409, "Terracotta layers carry values already")
    if not body.entries and not (body.colormap and body.range):
        raise HTTPException(422, "Give either 'entries' or both 'colormap' and 'range'")
    if body.colormap:
        from terracotta.cmaps import AVAILABLE_CMAPS

        if body.colormap not in AVAILABLE_CMAPS:
            raise HTTPException(422, f"Unknown colormap '{body.colormap}'")
    layer.legend = body.model_dump(exclude_none=True)
    if body.unit:
        layer.unit = body.unit
    session.commit()
    return LayerOut.model_validate(layer)


@router.get(
    "/tiles/{layer_id:path}/{z:int}/{x:int}/{y:int}.png",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
async def tile(
    layer_id: str,
    z: int,
    x: int,
    y: int,
    request: Request,
    session: SessionDep,
    time: str | None = Query(None, description="ISO 8601 time for time-enabled layers"),
    style: str | None = Query(None, description="WMS/WMTS style; defaults to the first"),
    colormap: str | None = Query(None, description="Terracotta layers: colormap name"),
    stretch_range: str | None = Query(None, description="Terracotta layers: 'min,max'"),
) -> Response:
    """A 256x256 Web Mercator PNG for any catalog layer."""
    layer = session.get(Layer, layer_id)
    if layer is None:
        raise HTTPException(404, f"No layer '{layer_id}'")
    stretch = None
    if stretch_range:
        try:
            lo, hi = (float(v) for v in stretch_range.split(","))
        except ValueError as exc:
            raise HTTPException(400, "stretch_range must be 'min,max'") from exc
        stretch = (lo, hi)
    options = TileOptions(time=time, style=style, colormap=colormap, stretch_range=stretch)
    service: TileService = request.app.state.tiles
    try:
        data = await service.png(layer, z, x, y, options)
    except TileRequestError as exc:
        raise HTTPException(400, str(exc)) from exc
    except bridge.UpstreamError as exc:
        raise HTTPException(502, str(exc)) from exc
    except bridge.BridgeError as exc:
        raise HTTPException(422, str(exc)) from exc
    return Response(data, media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})


@router.get("/layers/{layer_id:path}", response_model=LayerOut)
def get_layer(layer_id: str, session: SessionDep) -> LayerOut:
    layer = session.get(Layer, layer_id)
    if layer is None:
        raise HTTPException(404, f"No layer '{layer_id}'")
    return LayerOut.model_validate(layer)


@router.delete("/layers/{layer_id:path}", status_code=204)
def delete_layer(layer_id: str, session: SessionDep) -> None:
    layer = session.get(Layer, layer_id)
    if layer is None:
        raise HTTPException(404, f"No layer '{layer_id}'")
    if layer.source_kind == "terracotta":
        raise HTTPException(409, "Terracotta layers mirror its database; remove the dataset there")
    session.delete(layer)
    session.commit()


@router.get("/sources", response_model=list[SourceOut])
async def list_sources(session: SessionDep) -> list[SourceOut]:
    sources = session.scalars(select(Source).order_by(Source.id)).all()
    out = []
    for source in sources:
        parsed = await run_in_threadpool(catalog.parse_source, source)
        out.append(_source_out(source, parsed))
    return out


@router.post("/sources", response_model=SourceOut, status_code=201)
async def register_source(
    body: SourceIn,
    session: SessionDep,
    http: Annotated[httpx.AsyncClient, Depends(get_http)],
    request: Request,
) -> SourceOut:
    """Fetch a WMS/WMTS capabilities document and list its layers. Imports nothing yet."""
    url = str(body.url)
    try:
        xml = await ogc.fetch_capabilities(
            url, body.kind, client=http, timeout=request.app.state.settings.http_timeout
        )
        parsed = await run_in_threadpool(ogc.parse_capabilities, xml, body.kind, url)
        source = catalog.save_source(
            session,
            url=url,
            xml=xml,
            parsed=parsed,
            slug=body.slug,
            title=body.title,
            licence=body.licence,
            attribution=body.attribution,
            attribution_url=body.attribution_url,
            max_rps=body.max_rps,
            max_concurrency=body.max_concurrency,
        )
        session.commit()
    except (ogc.CapabilitiesError, catalog.CatalogError) as exc:
        session.rollback()
        raise HTTPException(exc.status_code, str(exc)) from exc
    return _source_out(source, parsed)


def _get_source(session: Session, source_id: str) -> Source:
    source = session.get(Source, source_id)
    if source is None:
        raise HTTPException(404, f"No source '{source_id}'")
    return source


@router.get("/sources/{source_id}", response_model=SourceOut)
async def get_source(source_id: str, session: SessionDep) -> SourceOut:
    source = _get_source(session, source_id)
    parsed = await run_in_threadpool(catalog.parse_source, source)
    return _source_out(source, parsed)


@router.post("/sources/{source_id}/layers", response_model=list[LayerOut], status_code=201)
async def import_source_layers(
    source_id: str, body: ImportLayersIn, session: SessionDep
) -> list[LayerOut]:
    source = _get_source(session, source_id)
    parsed = await run_in_threadpool(catalog.parse_source, source)
    try:
        layers = catalog.import_layers(session, source, parsed, body.layers)
        session.commit()
    except catalog.CatalogError as exc:
        session.rollback()
        raise HTTPException(exc.status_code, str(exc)) from exc
    return [LayerOut.model_validate(x) for x in layers]


@router.post("/sources/{source_id}/refresh", response_model=RefreshOut)
async def refresh_source(
    source_id: str,
    session: SessionDep,
    http: Annotated[httpx.AsyncClient, Depends(get_http)],
    request: Request,
) -> RefreshOut:
    """Refetch capabilities and update the metadata of layers imported from this source."""
    source = _get_source(session, source_id)
    try:
        xml = await ogc.fetch_capabilities(
            source.url, source.kind, client=http, timeout=request.app.state.settings.http_timeout
        )
        parsed = await run_in_threadpool(ogc.parse_capabilities, xml, source.kind, source.url)
    except ogc.CapabilitiesError as exc:
        raise HTTPException(exc.status_code, str(exc)) from exc
    source.capabilities_xml = xml
    kept = [layer.id for layer in source.layers if layer.name in parsed.layers]
    removed = catalog.reapply_source(session, source, parsed)
    session.commit()
    return RefreshOut(added=[], updated=kept, removed=removed)


@router.delete("/sources/{source_id}", status_code=204)
def delete_source(source_id: str, session: SessionDep) -> None:
    session.delete(_get_source(session, source_id))
    session.commit()


@router.post("/refresh", response_model=RefreshOut)
async def refresh_terracotta(request: Request) -> RefreshOut:
    """Re-read Terracotta's database and mirror its datasets into the catalog."""
    state = request.app.state

    def _sync() -> dict[str, list[str]]:
        with state.sessions.begin() as session:
            return catalog.sync_terracotta(session, state.terracotta)

    return RefreshOut(**await run_in_threadpool(_sync))
