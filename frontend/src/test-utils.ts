import { vi } from "vitest";

import type { CatalogLayer } from "./api/layerServer";
import { initialShared, useWorkbench } from "./state/store";

export function makeLayer(overrides: Partial<CatalogLayer> = {}): CatalogLayer {
  return {
    id: "tc:dem/test",
    source_kind: "terracotta",
    source_id: null,
    name: "dem/test",
    title: "Test DEM",
    abstract: "A test elevation model",
    bounds: [4, 52, 5, 53],
    crs: ["EPSG:3857"],
    formats: ["image/png"],
    styles: [],
    tile_matrix_sets: [],
    time: null,
    value_min: 0,
    value_max: 100,
    unit: "m",
    licence: "CC0",
    attribution: "Test attribution",
    attribution_url: null,
    ...overrides,
  };
}

export function resetStore() {
  useWorkbench.setState({ ...initialShared, layerInfo: {}, viewBounds: null });
}

type Handler = (url: URL, init?: RequestInit) => unknown | Promise<unknown>;

/** Route fetch calls by path prefix to handlers returning JSON (or a Response). */
export function mockFetch(routes: Record<string, Handler>) {
  const calls: { url: URL; init?: RequestInit }[] = [];
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), "http://localhost");
    calls.push({ url, init });
    const key = Object.keys(routes)
      .sort((a, b) => b.length - a.length)
      .find((prefix) => `${init?.method ?? "GET"} ${url.pathname}`.startsWith(prefix));
    if (!key) return new Response("not found", { status: 404 });
    const result = await routes[key](url, init);
    return result instanceof Response ? result : Response.json(result);
  });
  vi.stubGlobal("fetch", fn);
  return calls;
}
