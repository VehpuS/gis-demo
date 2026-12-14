"""Catalog tables. Kept in their own database, separate from Terracotta's metadata store."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Float, ForeignKey, String, Text, create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    type_annotation_map = {dict[str, Any]: JSON, list[str]: JSON}


class Source(Base):
    """A remote OGC service whose capabilities were fetched."""

    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)  # slug
    kind: Mapped[str] = mapped_column(String(16))  # "wms" | "wmts"
    url: Mapped[str] = mapped_column(Text, unique=True)
    title: Mapped[str] = mapped_column(Text)
    version: Mapped[str] = mapped_column(String(16))
    licence: Mapped[str | None] = mapped_column(Text)
    attribution: Mapped[str | None] = mapped_column(Text)
    attribution_url: Mapped[str | None] = mapped_column(Text)
    #: Upstream politeness limits; None means the server-wide defaults.
    max_rps: Mapped[float | None] = mapped_column(Float)
    max_concurrency: Mapped[int | None] = mapped_column()
    #: Raw capabilities document, kept so layers can be imported without refetching.
    capabilities_xml: Mapped[str] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(default=_now)

    layers: Mapped[list[Layer]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class Layer(Base):
    """One catalog entry. Same shape for Terracotta datasets and remote OGC layers."""

    __tablename__ = "layers"

    id: Mapped[str] = mapped_column(String(300), primary_key=True)
    source_kind: Mapped[str] = mapped_column(String(16), index=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"))
    #: Layer name in the remote service, or the Terracotta key path.
    name: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    abstract: Mapped[str | None] = mapped_column(Text)
    west: Mapped[float | None] = mapped_column(Float)
    south: Mapped[float | None] = mapped_column(Float)
    east: Mapped[float | None] = mapped_column(Float)
    north: Mapped[float | None] = mapped_column(Float)
    crs: Mapped[list[str]] = mapped_column(default=list)
    formats: Mapped[list[str]] = mapped_column(default=list)
    styles: Mapped[list[str]] = mapped_column(default=list)
    tile_matrix_sets: Mapped[list[str]] = mapped_column(default=list)
    #: ``{"values": [...ISO instants or start/end/period intervals], "default": ...}`` or None.
    time: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    value_min: Mapped[float | None] = mapped_column(Float)
    value_max: Mapped[float | None] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(Text)
    licence: Mapped[str | None] = mapped_column(Text)
    attribution: Mapped[str | None] = mapped_column(Text)
    attribution_url: Mapped[str | None] = mapped_column(Text)
    #: Colour legend for decoding rendered colours back to values (see ``bridge.Legend``).
    legend: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    #: How to reach the data: service URL and version, KVP or REST templates, Terracotta keys.
    connection: Mapped[dict[str, Any]] = mapped_column(default=dict)
    updated_at: Mapped[datetime] = mapped_column(default=_now, onupdate=_now)

    source: Mapped[Source | None] = relationship(back_populates="layers")

    @property
    def bounds(self) -> list[float] | None:
        if None in (self.west, self.south, self.east, self.north):
            return None
        return [self.west, self.south, self.east, self.north]  # type: ignore[list-item]


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite:///"):
        from pathlib import Path

        db_path = url.removeprefix("sqlite:///")
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        url, connect_args={"check_same_thread": False} if "sqlite" in url else {}
    )
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _record):  # pragma: no cover - trivial
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    add_missing_columns(engine)
    return engine


def add_missing_columns(engine: Engine) -> list[str]:
    """Additive schema upgrade: add nullable columns that newer code defines.

    The catalog only ever gains optional columns, so this stands in for a migration tool. A
    change that renames or drops columns should introduce Alembic instead.
    """
    inspector = inspect(engine)
    added = []
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            existing = {c["name"] for c in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in existing:
                    continue
                if not column.nullable:
                    raise RuntimeError(
                        f"Cannot add required column {table.name}.{column.name} automatically"
                    )
                ddl = column.type.compile(dialect=engine.dialect)
                conn.execute(text(f'ALTER TABLE {table.name} ADD COLUMN "{column.name}" {ddl}'))
                added.append(f"{table.name}.{column.name}")
    return added


def make_sessionmaker(engine: Engine) -> sessionmaker:
    return sessionmaker(engine, expire_on_commit=False)
