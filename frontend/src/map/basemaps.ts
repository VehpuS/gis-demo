import type { LayerSpecification, StyleSpecification } from "maplibre-gl";

import type { BasemapGroup, BasemapState, BasemapTheme } from "../state/store";

export interface BasemapProvider {
  id: string;
  label: string;
  /** A MapLibre style URL, or a style object for raster providers. */
  style: string | StyleSpecification;
  attribution: string;
}

const rasterStyle = (tiles: string, attribution: string, maxzoom: number): StyleSpecification => ({
  version: 8,
  sources: { basemap: { type: "raster", tiles: [tiles], tileSize: 256, maxzoom, attribution } },
  layers: [{ id: "basemap-raster", type: "raster", source: "basemap" }],
});

const OSM = "© OpenStreetMap contributors";

/** Key-less providers only. */
export const BASEMAPS: BasemapProvider[] = [
  {
    id: "openfreemap-positron",
    label: "Light (OpenFreeMap Positron)",
    style: "https://tiles.openfreemap.org/styles/positron",
    attribution: `OpenFreeMap, © OpenMapTiles, ${OSM}`,
  },
  {
    id: "openfreemap-liberty",
    label: "Streets (OpenFreeMap Liberty)",
    style: "https://tiles.openfreemap.org/styles/liberty",
    attribution: `OpenFreeMap, © OpenMapTiles, ${OSM}`,
  },
  {
    id: "openfreemap-bright",
    label: "Bright (OpenFreeMap Bright)",
    style: "https://tiles.openfreemap.org/styles/bright",
    attribution: `OpenFreeMap, © OpenMapTiles, ${OSM}`,
  },
  {
    id: "openfreemap-dark",
    label: "Dark (Positron, dark theme)",
    style: "https://tiles.openfreemap.org/styles/positron",
    attribution: `OpenFreeMap, © OpenMapTiles, ${OSM}`,
  },
  {
    id: "nasa-blue-marble",
    label: "Satellite (NASA Blue Marble)",
    style: rasterStyle(
      "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg",
      "NASA Blue Marble via GIBS",
      8,
    ),
    attribution: "Imagery: NASA Earth Observatory Blue Marble, served by NASA GIBS",
  },
];

/** Providers that imply a theme when picked. */
export const PROVIDER_THEME: Record<string, BasemapTheme> = { "openfreemap-dark": "dark" };

export function providerById(id: string): BasemapProvider | undefined {
  return BASEMAPS.find((b) => b.id === id);
}

/** Which basemap style layers belong to each toggleable feature group. */
export function layerGroup(layer: LayerSpecification): BasemapGroup | null {
  const id = layer.id.toLowerCase();
  const sourceLayer = ("source-layer" in layer ? layer["source-layer"] : "")?.toLowerCase() ?? "";
  const name = `${id} ${sourceLayer}`;
  if (layer.type === "symbol") return "labels";
  if (/building/.test(name)) return "buildings";
  if (/boundary|admin/.test(name)) return "boundaries";
  if (/road|highway|street|transportation|bridge|tunnel|railway|aeroway|path/.test(name)) {
    return "roads";
  }
  return null;
}

// --- colour themes --------------------------------------------------------------------------

type RGBA = [number, number, number, number];

export function parseColor(text: string): RGBA | null {
  const s = text.trim().toLowerCase();
  let m = /^#([0-9a-f]{3,8})$/.exec(s);
  if (m) {
    let hex = m[1];
    if (hex.length === 3 || hex.length === 4) hex = [...hex].map((c) => c + c).join("");
    const n = (i: number) => parseInt(hex.slice(i, i + 2), 16);
    return [n(0), n(2), n(4), hex.length === 8 ? n(6) / 255 : 1];
  }
  m = /^rgba?\(([^)]+)\)$/.exec(s);
  if (m) {
    const [r, g, b, a = "1"] = m[1].split(/[\s,/]+/).filter(Boolean);
    return [Number(r), Number(g), Number(b), Number(a)];
  }
  m = /^hsla?\(([^)]+)\)$/.exec(s);
  if (m) {
    const [h, sat, l, a = "1"] = m[1].split(/[\s,/]+/).filter(Boolean);
    return [...hslToRgb(Number(h), parseFloat(sat) / 100, parseFloat(l) / 100), Number(a)] as RGBA;
  }
  return null;
}

function hslToRgb(h: number, s: number, l: number): [number, number, number] {
  const k = (n: number) => (n + h / 30) % 12;
  const a = s * Math.min(l, 1 - l);
  const f = (n: number) => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)));
  return [Math.round(f(0) * 255), Math.round(f(8) * 255), Math.round(f(4) * 255)];
}

export function themeColor(color: string, theme: BasemapTheme): string {
  if (theme === "default") return color;
  const rgba = parseColor(color);
  if (!rgba) return color;
  let [r, g, b] = rgba;
  const a = rgba[3];
  const grey = 0.299 * r + 0.587 * g + 0.114 * b;
  if (theme === "muted") {
    [r, g, b] = [r, g, b].map((c) => Math.round(grey + (c - grey) * 0.25));
  } else {
    // Dark: invert lightness while keeping some hue, so light maps become dark maps.
    [r, g, b] = [r, g, b].map((c) => Math.round(Math.max(0, Math.min(255, 255 - grey + (c - grey) * 0.5) * 0.55 + 10)));
  }
  return `rgba(${r}, ${g}, ${b}, ${a})`;
}

const COLOR_PROPS = [
  "background-color",
  "fill-color",
  "fill-outline-color",
  "line-color",
  "text-color",
  "text-halo-color",
  "icon-color",
  "fill-extrusion-color",
] as const;

const OPACITY_PROPS: Record<string, string[]> = {
  background: ["background-opacity"],
  fill: ["fill-opacity"],
  line: ["line-opacity"],
  symbol: ["text-opacity", "icon-opacity"],
  raster: ["raster-opacity"],
  "fill-extrusion": ["fill-extrusion-opacity"],
  circle: ["circle-opacity"],
};

/**
 * Apply groups, theme and opacity to a style. Pure: returns a new style, so the original can be
 * kept and re-themed. Only literal colours are themed; data-driven expressions are left alone.
 */
export function customizeStyle(style: StyleSpecification, basemap: BasemapState): StyleSpecification {
  const layers = style.layers.map((layer) => {
    const out = { ...layer, layout: { ...(layer.layout ?? {}) }, paint: { ...(layer.paint ?? {}) } } as LayerSpecification & {
      layout: Record<string, unknown>;
      paint: Record<string, unknown>;
    };
    const group = layerGroup(layer);
    if (group && !basemap.groups[group]) out.layout.visibility = "none";
    for (const prop of COLOR_PROPS) {
      const value = out.paint[prop];
      if (typeof value === "string") out.paint[prop] = themeColor(value, basemap.theme);
    }
    if (basemap.opacity < 1) {
      for (const prop of OPACITY_PROPS[layer.type] ?? []) {
        const value = out.paint[prop];
        if (value === undefined || typeof value === "number") {
          out.paint[prop] = (typeof value === "number" ? value : 1) * basemap.opacity;
        }
      }
    }
    return out as LayerSpecification;
  });
  return { ...style, layers };
}

/** Fetch and validate a style URL. Throws with a readable message when it is not a style. */
export async function loadStyle(url: string, signal?: AbortSignal): Promise<StyleSpecification> {
  let response: Response;
  try {
    response = await fetch(url, { signal });
  } catch {
    throw new Error(`Could not load ${url}`);
  }
  if (!response.ok) throw new Error(`${url} answered ${response.status}`);
  let style: unknown;
  try {
    style = await response.json();
  } catch {
    throw new Error(`${url} is not JSON`);
  }
  const s = style as Partial<StyleSpecification>;
  if (s.version !== 8 || !Array.isArray(s.layers) || typeof s.sources !== "object") {
    throw new Error(`${url} is not a MapLibre style (version 8 with sources and layers)`);
  }
  return s as StyleSpecification;
}
