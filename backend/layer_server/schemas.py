"""API request and response models."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

SourceKind = Literal["terracotta", "wms", "wmts"]


class LayerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_kind: SourceKind
    source_id: str | None
    name: str
    title: str
    abstract: str | None
    bounds: list[float] | None = Field(description="[west, south, east, north] in WGS84")
    crs: list[str]
    formats: list[str]
    styles: list[str]
    tile_matrix_sets: list[str]
    time: dict[str, Any] | None
    value_min: float | None
    value_max: float | None
    unit: str | None
    licence: str | None
    attribution: str | None
    attribution_url: str | None
    connection: dict[str, Any]
    legend: dict[str, Any] | None = None


class LegendEntry(BaseModel):
    rgb: tuple[int, int, int]
    value: float


class LegendIn(BaseModel):
    """Either explicit colour entries, or a Terracotta colormap name stretched over a range."""

    entries: list[LegendEntry] | None = None
    tolerance: int = Field(0, ge=0, le=64, description="Max per-channel colour difference")
    colormap: str | None = None
    range: tuple[float, float] | None = None
    unit: str | None = None


class LayerPage(BaseModel):
    total: int
    layers: list[LayerOut]


class SourceIn(BaseModel):
    url: HttpUrl = Field(description="GetCapabilities URL of a WMS or WMTS service")
    kind: Literal["wms", "wmts"] | None = Field(None, description="Detected when omitted")
    slug: str | None = Field(None, pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")
    title: str | None = None
    licence: str | None = None
    attribution: str | None = None
    attribution_url: str | None = None
    max_rps: float | None = Field(None, gt=0, le=100)
    max_concurrency: int | None = Field(None, ge=1, le=32)


class LayerPreview(BaseModel):
    name: str
    title: str
    abstract: str | None
    bounds: list[float] | None
    has_time: bool
    imported: bool


class SourceOut(BaseModel):
    id: str
    kind: Literal["wms", "wmts"]
    url: str
    title: str
    version: str
    licence: str | None
    attribution: str | None
    attribution_url: str | None
    layers: list[LayerPreview]


class ImportLayersIn(BaseModel):
    layers: list[str] = Field(min_length=1)


class RefreshOut(BaseModel):
    added: list[str]
    updated: list[str]
    removed: list[str]
