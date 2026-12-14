import type { StyleSpecification } from "maplibre-gl";

import { initialShared } from "../state/store";
import { customizeStyle, layerGroup, loadStyle, parseColor, themeColor } from "./basemaps";

const style: StyleSpecification = {
  version: 8,
  sources: { v: { type: "vector", url: "x" } },
  layers: [
    { id: "background", type: "background", paint: { "background-color": "#f8f4f0" } },
    { id: "water", type: "fill", source: "v", "source-layer": "water", paint: { "fill-color": "rgb(170, 211, 223)" } },
    { id: "highway-primary", type: "line", source: "v", "source-layer": "transportation", paint: { "line-color": ["get", "c"] } },
    { id: "boundary_2", type: "line", source: "v", "source-layer": "boundary" },
    { id: "building-3d", type: "fill-extrusion", source: "v", "source-layer": "building" },
    { id: "place-city", type: "symbol", source: "v", "source-layer": "place", paint: { "text-color": "hsl(0, 0%, 20%)" } },
  ],
};

test("groups by layer type and name", () => {
  expect(style.layers.map(layerGroup)).toEqual([null, null, "roads", "boundaries", "buildings", "labels"]);
});

test("hiding labels only hides symbol layers", () => {
  const out = customizeStyle(style, { ...initialShared.basemap, groups: { ...initialShared.basemap.groups, labels: false } });
  const hidden = out.layers.filter((l) => l.layout?.visibility === "none").map((l) => l.id);
  expect(hidden).toEqual(["place-city"]);
  expect(style.layers[5].layout).toBeUndefined(); // input untouched
});

test("themes literal colours and leaves expressions alone", () => {
  const out = customizeStyle(style, { ...initialShared.basemap, theme: "dark" });
  const bg = parseColor(out.layers[0].paint!["background-color" as never] as string)!;
  expect(bg[0] + bg[1] + bg[2]).toBeLessThan(200); // light background became dark
  expect((out.layers[2].paint as Record<string, unknown>)["line-color"]).toEqual(["get", "c"]);
  expect(themeColor("#123456", "default")).toBe("#123456");
  const muted = parseColor(themeColor("#ff0000", "muted"))!;
  expect(muted[0] - muted[1]).toBeLessThan(80); // desaturated
});

test("opacity scales numeric opacities", () => {
  const out = customizeStyle(style, { ...initialShared.basemap, opacity: 0.5 });
  expect((out.layers[1].paint as Record<string, unknown>)["fill-opacity"]).toBe(0.5);
  expect((out.layers[5].paint as Record<string, unknown>)["text-opacity"]).toBe(0.5);
});

test("parses colour formats", () => {
  expect(parseColor("#abc")).toEqual([170, 187, 204, 1]);
  expect(parseColor("rgba(1, 2, 3, 0.5)")).toEqual([1, 2, 3, 0.5]);
  expect(parseColor("hsl(0, 100%, 50%)")).toEqual([255, 0, 0, 1]);
  expect(parseColor("red")).toBeNull();
});

test("loadStyle rejects non-styles with a readable message", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => Response.json({ hello: "world" })));
  await expect(loadStyle("https://x.example/a.json")).rejects.toThrow(/not a MapLibre style/);
  vi.stubGlobal("fetch", vi.fn(async () => new Response("nope", { status: 404 })));
  await expect(loadStyle("https://x.example/b.json")).rejects.toThrow(/answered 404/);
});
