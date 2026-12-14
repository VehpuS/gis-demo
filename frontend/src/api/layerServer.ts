import { backends } from "../config";

export type SourceKind = "terracotta" | "wms" | "wmts";

export interface TimeDimension {
  values: string[];
  default?: string | null;
}

export interface CatalogLayer {
  id: string;
  source_kind: SourceKind;
  source_id: string | null;
  name: string;
  title: string;
  abstract: string | null;
  bounds: [number, number, number, number] | null;
  crs: string[];
  formats: string[];
  styles: string[];
  tile_matrix_sets: string[];
  time: TimeDimension | null;
  value_min: number | null;
  value_max: number | null;
  unit: string | null;
  licence: string | null;
  attribution: string | null;
  attribution_url: string | null;
}

export interface LayerPage {
  total: number;
  layers: CatalogLayer[];
}

export interface LayerQuery {
  q?: string;
  kind?: SourceKind | "";
  bbox?: [number, number, number, number] | null;
  hasTime?: boolean;
  limit?: number;
}

export interface LayerPreview {
  name: string;
  title: string;
  abstract: string | null;
  bounds: number[] | null;
  has_time: boolean;
  imported: boolean;
}

export interface SourceInfo {
  id: string;
  kind: "wms" | "wmts";
  url: string;
  title: string;
  licence: string | null;
  attribution: string | null;
  layers: LayerPreview[];
}

export interface RegisterSourceInput {
  url: string;
  kind?: "wms" | "wmts";
  licence?: string;
  attribution?: string;
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

const api = (path: string) => `${backends.layerServer}/api${path}`;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(api(path), {
    ...init,
    headers: { "content-type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) detail = body.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch {
      /* not JSON */
    }
    throw new ApiError(detail, response.status);
  }
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
}

/** Layer ids may contain "/" and ":"; the server takes them unencoded in paths. */
export function layerPath(id: string): string {
  return encodeURIComponent(id).replace(/%2F/gi, "/").replace(/%3A/gi, ":");
}

export function listLayers(query: LayerQuery = {}, signal?: AbortSignal): Promise<LayerPage> {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.kind) params.set("kind", query.kind);
  if (query.bbox) params.set("bbox", query.bbox.map((v) => v.toFixed(4)).join(","));
  if (query.hasTime) params.set("has_time", "true");
  params.set("limit", String(query.limit ?? 200));
  return request(`/layers?${params}`, { signal });
}

export const getLayer = (id: string) => request<CatalogLayer>(`/layers/${layerPath(id)}`);

export const registerSource = (input: RegisterSourceInput) =>
  request<SourceInfo>("/sources", { method: "POST", body: JSON.stringify(input) });

export const importLayers = (sourceId: string, layers: string[]) =>
  request<CatalogLayer[]>(`/sources/${encodeURIComponent(sourceId)}/layers`, {
    method: "POST",
    body: JSON.stringify({ layers }),
  });

export interface TileParams {
  time?: string;
  style?: string;
  colormap?: string;
  stretch?: [number, number];
}

export function tileUrlTemplate(id: string, params: TileParams = {}): string {
  const query = new URLSearchParams();
  if (params.time) query.set("time", params.time);
  if (params.style) query.set("style", params.style);
  if (params.colormap) query.set("colormap", params.colormap);
  if (params.stretch) query.set("stretch_range", params.stretch.join(","));
  const qs = query.toString();
  return api(`/tiles/${layerPath(id)}/{z}/{x}/{y}.png${qs ? `?${qs}` : ""}`);
}

export interface ColormapEntry {
  value: number;
  rgba: [number, number, number, number];
}

/** Colour ramp for a legend, from Terracotta's own colormap endpoint. */
export async function getColormap(
  name: string,
  stretch: [number, number],
  steps = 32,
): Promise<ColormapEntry[]> {
  const params = new URLSearchParams({
    colormap: name,
    stretch_range: JSON.stringify(stretch),
    num_values: String(steps),
  });
  const response = await fetch(`${backends.terracotta}/colormap?${params}`);
  if (!response.ok) throw new ApiError(`Colormap ${name}: ${response.status}`, response.status);
  return (await response.json()).colormap as ColormapEntry[];
}

export const COLORMAPS = [
  "viridis",
  "magma",
  "inferno",
  "cividis",
  "terrain",
  "gist_earth",
  "RdBu",
  "Spectral",
  "Greys_r",
] as const;
