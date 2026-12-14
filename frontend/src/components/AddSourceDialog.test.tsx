import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { mockFetch } from "../test-utils";
import { AddSourceDialog } from "./AddSourceDialog";

const preview = {
  id: "gibs",
  kind: "wmts",
  url: "https://gibs.example/caps.xml",
  title: "NASA GIBS",
  licence: "open",
  attribution: "NASA",
  layers: [
    { name: "A", title: "Layer A", abstract: null, bounds: null, has_time: true, imported: false },
    { name: "B", title: "Layer B", abstract: null, bounds: null, has_time: false, imported: true },
  ],
};

test("preview then import the selected layers", async () => {
  const calls = mockFetch({
    "POST /api/sources/gibs/layers": () => [{ id: "gibs:A" }],
    "POST /api/sources": () => preview,
  });
  const onImported = vi.fn();
  const user = userEvent.setup();
  render(<AddSourceDialog onClose={() => {}} onImported={onImported} />);
  await user.type(screen.getByLabelText("Capabilities URL"), "https://gibs.example/caps.xml");
  await user.click(screen.getByText("Preview layers"));
  expect(await screen.findByText("Layer A")).toBeInTheDocument();
  expect(screen.getByLabelText(/Layer B/)).toBeDisabled();
  await user.click(screen.getByLabelText(/Layer A/));
  await user.click(screen.getByText("Import 1 layer"));
  expect(onImported).toHaveBeenCalledWith(["gibs:A"]);
  expect(JSON.parse(String(calls[1].init?.body))).toEqual({ layers: ["A"] });
});

test("shows the backend's registration error", async () => {
  mockFetch({
    "POST /api/sources": () =>
      new Response(JSON.stringify({ detail: "supply licence and attribution" }), { status: 422 }),
  });
  const user = userEvent.setup();
  render(<AddSourceDialog onClose={() => {}} onImported={() => {}} />);
  await user.type(screen.getByLabelText("Capabilities URL"), "https://x.example/wms");
  await user.click(screen.getByText("Preview layers"));
  expect(await screen.findByRole("alert")).toHaveTextContent("supply licence and attribution");
});
