import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { tileUrlFor } from "../map/dataLayers";
import { useWorkbench } from "../state/store";
import { makeLayer, mockFetch, resetStore } from "../test-utils";
import { LayerStack } from "./LayerStack";

const dem = makeLayer();
const wms = makeLayer({
  id: "bathy:emodnet:mean",
  source_kind: "wms",
  title: "Mean depth",
  value_min: null,
  value_max: null,
  time: { values: ["2018-01-01", "2020-01-01", "2022-01-01"], default: "2022-01-01" },
});

beforeEach(() => {
  resetStore();
  mockFetch({
    "GET /tc/colormap": (url) => ({
      colormap: [0, 1].map((i) => ({ value: i, rgba: [i * 255, 0, 0, 255] })),
      requested: url.searchParams.get("colormap"),
    }),
  });
  useWorkbench.getState().addLayer(dem);
  useWorkbench.getState().addLayer(wms);
});

const ids = () => useWorkbench.getState().stack.map((s) => s.id);

test("reorder, hide, opacity and remove", async () => {
  const user = userEvent.setup();
  render(<LayerStack />);
  expect(ids()).toEqual(["bathy:emodnet:mean", "tc:dem/test"]);
  await user.click(screen.getByLabelText("Move Test DEM up"));
  expect(ids()).toEqual(["tc:dem/test", "bathy:emodnet:mean"]);
  await user.click(screen.getByLabelText("Show Mean depth"));
  expect(useWorkbench.getState().stack[1].visible).toBe(false);
  fireEvent.change(screen.getByLabelText("Opacity of Test DEM"), { target: { value: "0.9" } });
  expect(useWorkbench.getState().stack[0].opacity).toBeCloseTo(0.9);
  await user.click(screen.getByLabelText("Remove Mean depth"));
  expect(ids()).toEqual(["tc:dem/test"]);
});

test("colormap and stretch change the tile URL and the legend renders", async () => {
  const user = userEvent.setup();
  render(<LayerStack />);
  const before = tileUrlFor(useWorkbench.getState().stack[1], dem);
  expect(before).toContain("colormap=viridis");
  expect(before).toContain("stretch_range=0%2C100");
  await user.selectOptions(screen.getByLabelText("Colormap of Test DEM"), "terrain");
  const max = screen.getByLabelText("Stretch maximum of Test DEM");
  await user.clear(max);
  await user.type(max, "40");
  const item = useWorkbench.getState().stack.find((s) => s.id === dem.id)!;
  const after = tileUrlFor(item, dem);
  expect(after).toContain("colormap=terrain");
  expect(after).toContain("stretch_range=0%2C40");
  await waitFor(() => expect(screen.getByTestId("legend")).toHaveAttribute("aria-label", "Legend terrain"));
});

test("time slider carries the selected time into tile URLs; remote layers get no styling", () => {
  render(<LayerStack />);
  expect(screen.queryByLabelText("Colormap of Mean depth")).toBeNull();
  const slider = screen.getByLabelText("Time for Mean depth");
  expect(slider).toHaveValue("2");
  fireEvent.change(slider, { target: { value: "1" } });
  const item = useWorkbench.getState().stack.find((s) => s.id === wms.id)!;
  expect(item.time).toBe("2020-01-01");
  expect(tileUrlFor(item, wms)).toBe("/api/tiles/bathy:emodnet:mean/{z}/{x}/{y}.png?time=2020-01-01");
});
