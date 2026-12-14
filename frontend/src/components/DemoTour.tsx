import { useState } from "react";

import { getLayer, type CatalogLayer } from "../api/layerServer";
import { initialShared, useWorkbench, type StackItem } from "../state/store";

interface PresetLayer {
  id: string;
  item?: Partial<StackItem>;
}

/** A guided starting point that shows local COGs next to remote layers over the Netherlands. */
const TOUR: { view: { longitude: number; latitude: number; zoom: number }; layers: PresetLayer[] } = {
  view: { longitude: 4.4, latitude: 51.95, zoom: 9 },
  layers: [
    { id: "tc:dem/copernicus-glo30-n52-e004", item: { colormap: "terrain", stretch: [-5, 40], opacity: 0.85 } },
    { id: "tc:landcover/esa-worldcover-2021-n51-e003", item: { colormap: "Spectral", stretch: [10, 100], opacity: 0.8 } },
    { id: "emodnet-bathymetry:emodnet:mean_atlas_land", item: { opacity: 0.7 } },
    { id: "nasa-gibs:MODIS_Terra_CorrectedReflectance_TrueColor", item: { visible: false } },
  ],
};

export function DemoTour() {
  const [status, setStatus] = useState<string | null>(null);

  const start = async () => {
    setStatus("Loading tour…");
    const found = await Promise.all(TOUR.layers.map((l) => getLayer(l.id).catch(() => null)));
    const layers = found.filter((l): l is CatalogLayer => l !== null);
    const { rememberLayer, replaceShared, basemap } = useWorkbench.getState();
    layers.forEach(rememberLayer);
    const stack: StackItem[] = TOUR.layers
      .filter((l) => layers.some((x) => x.id === l.id))
      .map((l) => ({ id: l.id, visible: true, opacity: 1, ...l.item }));
    // Compare the first two tour layers that are in this catalog, side by side.
    const comparable = stack.slice(0, 2);
    comparable.forEach((item) => (item.visible = true));
    replaceShared({
      ...initialShared,
      basemap,
      view: TOUR.view,
      stack,
      swipe: comparable.length === 2
        ? { enabled: true, left: comparable[0].id, right: comparable[1].id, position: 0.5 }
        : initialShared.swipe,
    });
    const missing = TOUR.layers.length - layers.length;
    setStatus(missing ? `${missing} tour layer(s) are not in this catalog yet.` : null);
  };

  return (
    <div className="tour">
      <button type="button" onClick={start}>
        Demo tour
      </button>
      {status && <span className="muted">{status}</span>}
    </div>
  );
}
