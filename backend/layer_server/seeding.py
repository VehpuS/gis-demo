"""Curated default sources, loaded idempotently on startup."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import httpx
import yaml
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from starlette.concurrency import run_in_threadpool

from . import catalog, ogc, terracotta_store
from .db import Layer, Source

log = logging.getLogger(__name__)


@dataclass
class SeedReport:
    loaded: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)


def read_seed_file(path: Path | None) -> dict[str, Any]:
    if path is None:
        text = resources.files("layer_server").joinpath("seeds", "sources.yaml").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    return yaml.safe_load(text) or {}


async def load_ogc_seeds(
    seeds: list[dict[str, Any]],
    sessions: sessionmaker,
    client: httpx.AsyncClient,
    timeout: float,
    report: SeedReport,
) -> None:
    for seed in seeds:
        slug = seed["slug"]
        wanted = list(seed.get("layers", []))
        with sessions() as session:
            have = set(session.scalars(select(Layer.name).where(Layer.source_id == slug)).all())
            source_exists = session.scalar(select(Source.id).where(Source.url == seed["url"]))
        if source_exists and set(wanted) <= have:
            report.skipped.append(slug)
            continue
        try:
            xml = await ogc.fetch_capabilities(
                seed["url"], seed.get("kind"), client=client, timeout=timeout
            )
            parsed = await run_in_threadpool(
                ogc.parse_capabilities, xml, seed.get("kind"), seed["url"]
            )

            missing = [name for name in wanted if name not in parsed.layers]
            if missing:
                # Services rename layers over time; import what is still offered.
                log.warning("Seed source %s no longer offers %s", slug, ", ".join(missing))
                report.failed[f"{slug}:" + ",".join(missing)] = "layer not offered"
            wanted = [name for name in wanted if name in parsed.layers]

            def _store(xml=xml, parsed=parsed, seed=seed, wanted=wanted) -> None:
                with sessions.begin() as session:
                    source = catalog.save_source(
                        session,
                        url=seed["url"],
                        xml=xml,
                        parsed=parsed,
                        slug=seed["slug"],
                        title=seed.get("title"),
                        licence=seed.get("licence"),
                        attribution=seed.get("attribution"),
                        attribution_url=seed.get("attribution_url"),
                        max_rps=seed.get("max_rps"),
                        max_concurrency=seed.get("max_concurrency"),
                    )
                    for layer in catalog.import_layers(session, source, parsed, wanted):
                        if layer.name in seed.get("legends", {}):
                            layer.legend = seed["legends"][layer.name]

            await run_in_threadpool(_store)
            report.loaded.append(slug)
        except (ogc.CapabilitiesError, catalog.CatalogError) as exc:
            log.warning("Seed source %s not loaded: %s", slug, exc)
            report.failed[slug] = str(exc)


def load_terracotta_seeds(
    seeds: list[dict[str, Any]], driver, max_shape, report: SeedReport
) -> None:
    for seed in seeds:
        keys = seed["keys"]
        label = catalog.terracotta_layer_id(keys.values())
        if terracotta_store.has_dataset(driver, keys):
            report.skipped.append(label)
            continue
        extra = {
            k: seed[k]
            for k in ("title", "abstract", "unit", "licence", "attribution", "attribution_url")
            if seed.get(k)
        }
        path = seed["url"]
        try:
            terracotta_store.insert_dataset(
                driver, keys, path, extra_metadata=extra, max_shape=max_shape
            )
            report.loaded.append(label)
        except Exception as exc:  # rasterio / network errors
            log.warning("Seed dataset %s not loaded: %s", label, exc)
            report.failed[label] = str(exc)


async def load_seeds(
    path: Path | None,
    sessions: sessionmaker,
    driver,
    client: httpx.AsyncClient,
    *,
    timeout: float,
    max_shape,
) -> SeedReport:
    data = read_seed_file(path)
    report = SeedReport()
    await run_in_threadpool(
        load_terracotta_seeds, data.get("terracotta_datasets", []), driver, max_shape, report
    )
    await load_ogc_seeds(data.get("ogc_sources", []), sessions, client, timeout, report)

    def _sync() -> None:
        with sessions.begin() as session:
            catalog.sync_terracotta(session, driver)

    await run_in_threadpool(_sync)
    return report
