import { tileUrlTemplate } from "../api/layerServer";
import { makeLayer } from "../test-utils";
import { buildDataLayers } from "./dataLayers";

test("ids with slashes, colons and spaces keep their separators", () => {
  expect(tileUrlTemplate("tc:dem/glo30")).toBe("/api/tiles/tc:dem/glo30/{z}/{x}/{y}.png");
  expect(tileUrlTemplate("usgs-3dep:3DEPElevation:Hillshade Gray")).toBe(
    "/api/tiles/usgs-3dep:3DEPElevation:Hillshade%20Gray/{z}/{x}/{y}.png",
  );
});

test("stack order, visibility and swipe clipping", () => {
  const a = makeLayer({ id: "a" });
  const b = makeLayer({ id: "b" });
  const c = makeLayer({ id: "c" });
  const stack = [
    { id: "a", visible: true, opacity: 1 },
    { id: "b", visible: true, opacity: 0.5 },
    { id: "c", visible: false, opacity: 1 },
  ];
  const info = { a, b, c };
  const off = buildDataLayers(stack, info, { enabled: false, position: 0.5 }, null);
  expect(off.map((l) => l.id)).toEqual(["tiles:b", "tiles:a"]); // top of the list drawn last
  const on = buildDataLayers(stack, info, { enabled: true, left: "a", right: "b", position: 0.5 }, 4.5);
  const props = Object.fromEntries(on.map((l) => [l.id, l.props as unknown as { clipBounds?: number[] }]));
  expect(props["tiles:a"].clipBounds).toEqual([-180, -90, 4.5, 90]);
  expect(props["tiles:b"].clipBounds).toEqual([4.5, -90, 180, 90]);
});
