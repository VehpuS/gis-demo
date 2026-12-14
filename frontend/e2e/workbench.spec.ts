import { expect, test } from "@playwright/test";

import { layers, mapPixel, mockBackend, waitForMapIdle } from "./mockBackend";

test("map renders with the catalog", async ({ page }) => {
  await mockBackend(page);
  await page.goto("/");
  await expect(page.getByTestId("catalog-item")).toHaveCount(2);
  await waitForMapIdle(page);
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
  const [r, g, b] = await mapPixel(page, 0.5, 0.5);
  expect([r, g, b]).toEqual([238, 238, 238]); // the test basemap's background
});

test("add a source: preview, import, errors", async ({ page }) => {
  await mockBackend(page);
  let imported: string[] = [];
  await page.route(/\/api\/sources$/, async (route) => {
    const body = route.request().postDataJSON();
    if (body.url.includes("broken")) {
      return route.fulfill({ status: 502, json: { detail: "broken.example answered HTTP 500" } });
    }
    return route.fulfill({
      status: 201,
      json: {
        id: "terrestris-osm", kind: "wms", url: body.url, title: "terrestris OSM", licence: "ODbL",
        attribution: "terrestris", layers: [
          { name: "OSM-WMS", title: "OpenStreetMap", abstract: null, bounds: null, has_time: false, imported: false },
          { name: "TOPO-WMS", title: "Topographic", abstract: null, bounds: null, has_time: false, imported: false },
        ],
      },
    });
  });
  await page.route(/\/api\/sources\/terrestris-osm\/layers/, async (route) => {
    imported = route.request().postDataJSON().layers;
    return route.fulfill({ status: 201, json: [{ id: "terrestris-osm:TOPO-WMS" }] });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Add source" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Capabilities URL").fill("https://broken.example/wms");
  await dialog.getByRole("button", { name: "Preview layers" }).click();
  await expect(dialog.getByRole("alert")).toHaveText("broken.example answered HTTP 500");
  await dialog.getByLabel("Capabilities URL").fill("https://ows.terrestris.de/osm/service");
  await dialog.getByRole("button", { name: "Preview layers" }).click();
  await dialog.getByLabel(/Topographic/).check();
  await dialog.getByRole("button", { name: "Import 1 layer" }).click();
  await expect(dialog).toBeHidden();
  expect(imported).toEqual(["TOPO-WMS"]);
});

test("layers draw on the map; styling and time reach the tile URLs", async ({ page }) => {
  const backend = await mockBackend(page, { colours: { [layers.dem.id]: [0, 180, 0] } });
  await page.goto("/");
  await page.getByLabel("Add Copernicus DEM to map").click();
  await waitForMapIdle(page);
  await expect.poll(() => mapPixel(page, 0.5, 0.5)).toEqual([0, 180, 0, 255]);
  expect(backend.tileRequests.some((u) => u.includes("/api/tiles/tc:dem/copernicus-glo30-n52-e004/"))).toBe(true);
  expect(backend.tileRequests.at(-1)).toContain("colormap=viridis");

  await page.getByLabel("Colormap of Copernicus DEM").selectOption("terrain");
  await expect.poll(() => backend.tileRequests.at(-1)).toContain("colormap=terrain");
  await expect(page.getByTestId("legend")).toHaveAttribute("aria-label", "Legend terrain");

  await page.getByLabel("Add MODIS true colour to map").click();
  await expect.poll(() => backend.tileRequests.some((u) => u.includes("time=") )).toBe(false);
  const slider = page.getByLabel("Time for MODIS true colour");
  await slider.focus();
  await page.keyboard.press("ArrowLeft");
  await expect.poll(() => backend.tileRequests.at(-1)).toContain("time=2024-10-29");
});

test("swipe shows one layer on each side of the divider", async ({ page }) => {
  await mockBackend(page, {
    colours: { [layers.dem.id]: [220, 0, 0], [layers.gibs.id]: [0, 0, 220] },
  });
  await page.goto("/");
  await page.getByLabel("Add Copernicus DEM to map").click();
  await page.getByLabel("Add MODIS true colour to map").click();
  await page.getByLabel(/Swipe between two layers/).check();
  await page.getByLabel("Left layer").selectOption(layers.dem.id);
  await page.getByLabel("Right layer").selectOption(layers.gibs.id);
  await waitForMapIdle(page);
  await expect.poll(() => mapPixel(page, 0.25, 0.5)).toEqual([220, 0, 0, 255]);
  await expect.poll(() => mapPixel(page, 0.75, 0.5)).toEqual([0, 0, 220, 255]);

  // Drag the divider to the right: the left layer now covers 75 % of the map.
  const handle = page.getByTestId("swipe-handle");
  const box = (await page.getByTestId("map").boundingBox())!;
  await handle.hover();
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.85, box.y + box.height / 2, { steps: 5 });
  await page.mouse.up();
  await expect.poll(() => mapPixel(page, 0.75, 0.5)).toEqual([220, 0, 0, 255]);
  await page.getByTestId("map").screenshot({ path: "test-results/swipe.png" });
});

test("basemap: hide labels, theme, invalid custom style keeps the current one", async ({ page }) => {
  await mockBackend(page);
  await page.route("**/good.example/style.json", (route) =>
    route.fulfill({ json: { version: 8, sources: {}, layers: [{ id: "background", type: "background", paint: { "background-color": "#102030" } }] } }),
  );
  await page.route("**/bad.example/style.json", (route) => route.fulfill({ json: { nope: true } }));
  await page.goto("/");
  await waitForMapIdle(page);
  const visibility = () =>
    page.evaluate(() => (window as unknown as { __map: { getLayoutProperty(id: string, p: string): string } }).__map.getLayoutProperty("place-labels", "visibility"));
  await page.getByLabel("Basemap labels").uncheck();
  await expect.poll(visibility).toBe("none");
  await page.getByLabel("Basemap labels").check();
  await expect.poll(visibility).not.toBe("none");

  await page.getByLabel("Basemap theme").selectOption("dark");
  await expect.poll(async () => (await mapPixel(page, 0.5, 0.5))[0]).toBeLessThan(120);

  await page.getByLabel("Custom MapLibre style URL").fill("https://bad.example/style.json");
  await page.getByRole("button", { name: "Use style" }).click();
  await expect(page.getByRole("alert")).toContainText("not a MapLibre style");
  await expect.poll(async () => (await mapPixel(page, 0.5, 0.5))[0]).toBeLessThan(120); // unchanged

  await page.getByLabel("Basemap theme").selectOption("default");
  await page.getByLabel("Custom MapLibre style URL").fill("https://good.example/style.json");
  await page.getByRole("button", { name: "Use style" }).click();
  await expect.poll(() => mapPixel(page, 0.5, 0.5)).toEqual([16, 32, 48, 255]);
});

test("shared URL restores view, layers, styles and attributions", async ({ page, context }) => {
  await mockBackend(page);
  await page.goto("/");
  await page.getByLabel("Add Copernicus DEM to map").click();
  await page.getByLabel("Add MODIS true colour to map").click();
  await page.getByLabel("Colormap of Copernicus DEM").selectOption("magma");
  await page.getByLabel("Basemap roads").uncheck();
  await page.evaluate(() => (window as unknown as { __map: { jumpTo(o: object): void } }).__map.jumpTo({ center: [10, 45], zoom: 7 }));
  await expect.poll(() => page.evaluate(() => location.hash)).toMatch(/^#s=/);
  await page.waitForTimeout(400);
  const url = page.url();

  const other = await context.newPage();
  await mockBackend(other);
  await other.goto(url);
  await expect(other.getByTestId("stack-item")).toHaveCount(2);
  await expect(other.getByLabel("Colormap of Copernicus DEM")).toHaveValue("magma");
  await expect(other.getByLabel("Basemap roads")).not.toBeChecked();
  await waitForMapIdle(other);
  const center = await other.evaluate(() => (window as unknown as { __map: { getCenter(): { lng: number; lat: number }; getZoom(): number } }).__map.getCenter());
  expect(center.lng).toBeCloseTo(10, 3);
  expect(center.lat).toBeCloseTo(45, 3);
  // Every visible layer's attribution is listed.
  const footer = other.getByRole("contentinfo", { name: "Attribution" });
  await expect(footer.getByTestId("attribution-item")).toHaveText([/NASA GIBS/, /DLR e\.V\./]);
});

test("demo tour loads a preset and reports missing layers", async ({ page }) => {
  await mockBackend(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Demo tour" }).click();
  await expect(page.getByTestId("stack-item")).toHaveCount(2);
  await expect(page.getByText("2 tour layer(s) are not in this catalog yet.")).toBeVisible();
  await expect(page.getByTestId("swipe-handle")).toBeVisible();
});
