import type { Page, Route } from "@playwright/test";
import { deflateSync } from "node:zlib";

/** A solid-colour 256x256 PNG, built by hand so the tests need no image library. */
export function solidPng(r: number, g: number, b: number, a = 255): Buffer {
  const size = 256;
  const row = Buffer.alloc(1 + size * 4);
  for (let x = 0; x < size; x++) row.set([r, g, b, a], 1 + x * 4);
  const raw = Buffer.concat(Array.from({ length: size }, () => row));
  const chunk = (type: string, data: Buffer) => {
    const len = Buffer.alloc(4);
    len.writeUInt32BE(data.length);
    const body = Buffer.concat([Buffer.from(type), data]);
    const crc = Buffer.alloc(4);
    crc.writeUInt32BE(crc32(body));
    return Buffer.concat([len, body, crc]);
  };
  const header = Buffer.alloc(13);
  header.writeUInt32BE(size, 0);
  header.writeUInt32BE(size, 4);
  header.set([8, 6, 0, 0, 0], 8);
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk("IHDR", header),
    chunk("IDAT", deflateSync(raw)),
    chunk("IEND", Buffer.alloc(0)),
  ]);
}

function crc32(buf: Buffer): number {
  let c = ~0;
  for (const byte of buf) {
    c ^= byte;
    for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xedb88320 : c >>> 1;
  }
  return ~c >>> 0;
}

export const layers = {
  dem: {
    id: "tc:dem/copernicus-glo30-n52-e004",
    source_kind: "terracotta",
    source_id: null,
    name: "dem/copernicus-glo30-n52-e004",
    title: "Copernicus DEM",
    abstract: "Elevation",
    bounds: [-180, -85, 180, 85],
    crs: ["EPSG:3857"],
    formats: ["image/png"],
    styles: [],
    tile_matrix_sets: [],
    time: null,
    value_min: -10,
    value_max: 60,
    unit: "m",
    licence: "Copernicus DEM licence",
    attribution: "© DLR e.V. and Airbus, Copernicus",
    attribution_url: null,
    connection: {},
  },
  gibs: {
    id: "nasa-gibs:MODIS_Terra_CorrectedReflectance_TrueColor",
    source_kind: "wmts",
    source_id: "nasa-gibs",
    name: "MODIS_Terra_CorrectedReflectance_TrueColor",
    title: "MODIS true colour",
    abstract: null,
    bounds: [-180, -85, 180, 85],
    crs: ["EPSG:3857"],
    formats: ["image/jpeg"],
    styles: ["default"],
    tile_matrix_sets: ["GoogleMapsCompatible_Level9"],
    time: { values: ["2024-10-25/2024-10-30/P1D"], default: "2024-10-30" },
    value_min: null,
    value_max: null,
    unit: null,
    licence: "NASA open data",
    attribution: "NASA GIBS",
    attribution_url: "https://earthdata.nasa.gov",
    connection: {},
  },
};

/** Minimal vector-less style with a background and a "labels" symbol layer (no glyphs needed). */
export const testStyle = {
  version: 8,
  sources: { empty: { type: "geojson", data: { type: "FeatureCollection", features: [] } } },
  layers: [
    { id: "background", type: "background", paint: { "background-color": "#eeeeee" } },
    { id: "roads", type: "line", source: "empty", paint: { "line-color": "#ffffff" } },
    { id: "place-labels", type: "symbol", source: "empty", layout: {} },
  ],
};

export interface Backend {
  tileRequests: string[];
}

export async function mockBackend(page: Page, opts: { colours?: Record<string, [number, number, number]> } = {}): Promise<Backend> {
  const backend: Backend = { tileRequests: [] };
  const colours = opts.colours ?? {};
  const all = Object.values(layers);
  await page.route("**/tiles.openfreemap.org/**", (route) => route.fulfill({ json: testStyle }));
  await page.route("**/gibs.earthdata.nasa.gov/**", (route) => route.fulfill({ body: solidPng(0, 0, 80), contentType: "image/png" }));
  await page.route(/\/api\/layers(\?|$)/, (route) => route.fulfill({ json: { total: all.length, layers: all } }));
  await page.route(/\/api\/layers\/.+/, (route: Route) => {
    const id = decodeURIComponent(new URL(route.request().url()).pathname.replace("/api/layers/", ""));
    const layer = all.find((l) => l.id === id);
    return layer ? route.fulfill({ json: layer }) : route.fulfill({ status: 404, json: { detail: "No layer" } });
  });
  await page.route(/\/api\/tiles\//, (route) => {
    const url = route.request().url();
    backend.tileRequests.push(url);
    const id = Object.keys(colours).find((k) => decodeURIComponent(url).includes(`/api/tiles/${k}/`));
    const [r, g, b] = id ? colours[id] : [200, 0, 0];
    return route.fulfill({ body: solidPng(r, g, b), contentType: "image/png" });
  });
  await page.route(/\/tc\/colormap/, (route) =>
    route.fulfill({
      json: { colormap: [0, 1, 2].map((i) => ({ value: i, rgba: [i * 120, 80, 200 - i * 90, 255] })) },
    }),
  );
  return backend;
}

/** Read one pixel of the map canvas (the map keeps its drawing buffer for exports). */
export async function mapPixel(page: Page, fx: number, fy: number): Promise<number[]> {
  return page.evaluate(
    ([x, y]) => {
      const canvas = (window as unknown as { __map: { getCanvas(): HTMLCanvasElement } }).__map.getCanvas();
      const copy = document.createElement("canvas");
      copy.width = canvas.width;
      copy.height = canvas.height;
      const ctx = copy.getContext("2d")!;
      ctx.drawImage(canvas, 0, 0);
      return Array.from(ctx.getImageData(Math.floor(canvas.width * x), Math.floor(canvas.height * y), 1, 1).data);
    },
    [fx, fy],
  );
}

export async function waitForMapIdle(page: Page) {
  await page.waitForFunction(() => {
    const map = (window as unknown as { __map?: { loaded(): boolean; areTilesLoaded(): boolean } }).__map;
    return map?.loaded();
  });
  await page.waitForTimeout(600);
}
