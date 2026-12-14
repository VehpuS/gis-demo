import { initialShared, type SharedState } from "./store";
import { decodeState, encodeState } from "./urlState";

const state: SharedState = {
  view: { longitude: 4.123456789, latitude: 51.9, zoom: 9.3333 },
  stack: [
    { id: "tc:dem/copernicus-glo30-n52-e004", visible: true, opacity: 0.8, colormap: "terrain", stretch: [-5, 40] },
    { id: "nasa-gibs:MODIS_Terra_CorrectedReflectance_TrueColor", visible: false, opacity: 1, time: "2024-10-30" },
  ],
  basemap: { ...initialShared.basemap, provider: "custom", customUrl: "https://x.example/style.json", theme: "dark", groups: { ...initialShared.basemap.groups, labels: false } },
  swipe: { enabled: true, left: "tc:dem/copernicus-glo30-n52-e004", right: "nasa-gibs:MODIS_Terra_CorrectedReflectance_TrueColor", position: 0.3 },
};

test("round-trips the shared state through the URL hash", () => {
  const hash = encodeState(state);
  expect(hash.startsWith("#s=")).toBe(true);
  const decoded = decodeState(hash)!;
  expect(decoded.stack).toEqual(state.stack);
  expect(decoded.basemap).toEqual(state.basemap);
  expect(decoded.swipe).toEqual(state.swipe);
  expect(decoded.view).toEqual({ longitude: 4.12346, latitude: 51.9, zoom: 9.33 });
});

test("rejects foreign or broken hashes and fills missing parts", () => {
  expect(decodeState("")).toBeNull();
  expect(decodeState("#other")).toBeNull();
  expect(decodeState("#s=garbage!!")).toBeNull();
  const partial = encodeState({ ...state, basemap: undefined } as unknown as SharedState);
  expect(decodeState(partial)!.basemap).toEqual(initialShared.basemap);
});
