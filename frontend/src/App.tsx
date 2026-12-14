import { useEffect, useState } from "react";

import { getLayer } from "./api/layerServer";
import { AttributionFooter } from "./components/AttributionFooter";
import { BasemapPanel } from "./components/BasemapPanel";
import { CatalogBrowser } from "./components/CatalogBrowser";
import { DemoTour } from "./components/DemoTour";
import { LayerStack } from "./components/LayerStack";
import { SwipeControls } from "./components/SwipeControls";
import { MapView } from "./map/MapView";
import { selectShared, useWorkbench } from "./state/store";
import { decodeState, encodeState } from "./state/urlState";

/** Restore shared state from the URL once, then keep the URL in step with the state. */
function useUrlState() {
  useEffect(() => {
    const restore = () => {
      const shared = decodeState(window.location.hash);
      if (!shared) return;
      const { replaceShared, rememberLayer } = useWorkbench.getState();
      replaceShared(shared);
      shared.stack.forEach((item) => getLayer(item.id).then(rememberLayer).catch(() => undefined));
    };
    restore();
    let timer: ReturnType<typeof setTimeout> | undefined;
    const unsubscribe = useWorkbench.subscribe((state, prev) => {
      if (selectShared(state) === selectShared(prev)) return;
      clearTimeout(timer);
      timer = setTimeout(() => {
        const hash = encodeState(selectShared(useWorkbench.getState()));
        if (hash !== window.location.hash) history.replaceState(null, "", hash);
      }, 250);
    });
    window.addEventListener("hashchange", restore);
    return () => {
      unsubscribe();
      clearTimeout(timer);
      window.removeEventListener("hashchange", restore);
    };
  }, []);
}

export function App() {
  useUrlState();
  const viewBounds = useWorkbench((s) => s.viewBounds);
  const [copied, setCopied] = useState(false);

  const copyLink = async () => {
    const url = window.location.origin + window.location.pathname + encodeState(selectShared(useWorkbench.getState()));
    await navigator.clipboard?.writeText(url).catch(() => undefined);
    history.replaceState(null, "", url);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="app">
      <aside className="sidebar">
        <header className="brand">
          <h1>Layer Studio</h1>
          <DemoTour />
          <button type="button" onClick={copyLink}>
            {copied ? "Link copied" : "Copy link"}
          </button>
        </header>
        <LayerStack />
        <SwipeControls />
        <CatalogBrowser viewBounds={viewBounds} />
        <BasemapPanel />
      </aside>
      <main className="main">
        <MapView />
        <AttributionFooter />
      </main>
    </div>
  );
}
