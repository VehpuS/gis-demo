import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { useWorkbench } from "../state/store";
import { makeLayer, mockFetch, resetStore } from "../test-utils";
import { CatalogBrowser } from "./CatalogBrowser";

const dem = makeLayer();
const gibs = makeLayer({
  id: "nasa-gibs:TrueColor",
  source_kind: "wmts",
  source_id: "nasa-gibs",
  title: "True colour imagery",
  abstract: null,
  time: { values: ["2000-01-01/2024-10-30/P1D"], default: "2024-10-30" },
  licence: "NASA open data",
  attribution: "NASA GIBS",
  attribution_url: "https://earthdata.nasa.gov",
  value_min: null,
  value_max: null,
});

beforeEach(resetStore);

test("lists layers and passes every filter to the API", async () => {
  const calls = mockFetch({ "GET /api/layers": () => ({ total: 2, layers: [dem, gibs] }) });
  const user = userEvent.setup();
  render(<CatalogBrowser viewBounds={[3, 50, 7, 54]} />);
  expect(await screen.findByText("Test DEM")).toBeInTheDocument();
  expect(screen.getByText("2 layers")).toBeInTheDocument();

  await user.type(screen.getByLabelText("Search layers"), "dem");
  await user.selectOptions(screen.getByLabelText("Source kind"), "terracotta");
  await user.click(screen.getByLabelText(/Only layers in view/));
  await user.click(screen.getByLabelText(/Has time/));
  await waitFor(() => {
    const last = calls[calls.length - 1].url.searchParams;
    expect(last.get("q")).toBe("dem");
    expect(last.get("kind")).toBe("terracotta");
    expect(last.get("bbox")).toBe("3.0000,50.0000,7.0000,54.0000");
    expect(last.get("has_time")).toBe("true");
  });
});

test("shows details with licence and attribution, and adds to the map", async () => {
  mockFetch({ "GET /api/layers": () => ({ total: 2, layers: [dem, gibs] }) });
  const user = userEvent.setup();
  render(<CatalogBrowser viewBounds={null} />);
  await user.click(await screen.findByText("True colour imagery"));
  expect(screen.getByText("NASA open data")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "NASA GIBS" })).toHaveAttribute("href", "https://earthdata.nasa.gov");
  expect(screen.getByText("2000-01-01/2024-10-30/P1D")).toBeInTheDocument();

  await user.click(screen.getByLabelText("Add Test DEM to map"));
  expect(useWorkbench.getState().stack.map((s) => s.id)).toEqual(["tc:dem/test"]);
  expect(useWorkbench.getState().stack[0]).toMatchObject({ colormap: "viridis", stretch: [0, 100] });
  expect(screen.getByLabelText("Add Test DEM to map")).toBeDisabled();
});

test("shows API errors", async () => {
  mockFetch({ "GET /api/layers": () => new Response(JSON.stringify({ detail: "boom" }), { status: 500 }) });
  render(<CatalogBrowser viewBounds={null} />);
  expect(await screen.findByRole("alert")).toHaveTextContent("boom");
});
