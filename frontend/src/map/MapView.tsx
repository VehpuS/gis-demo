import { MapboxOverlay } from "@deck.gl/mapbox";
import * as maplibregl from "maplibre-gl";
import type { StyleSpecification } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useEffect, useRef, useState } from "react";

import { useWorkbench } from "../state/store";
import { customizeStyle, loadStyle, providerById } from "./basemaps";
import { buildDataLayers } from "./dataLayers";
import { SwipeHandle } from "./SwipeHandle";

const styleCache = new Map<string, Promise<StyleSpecification>>();

function resolveStyle(provider: string, customUrl?: string): Promise<StyleSpecification> {
  const source = provider === "custom" ? customUrl : providerById(provider)?.style;
  if (!source) return Promise.reject(new Error(`Unknown basemap ${provider}`));
  if (typeof source !== "string") return Promise.resolve(source);
  if (!styleCache.has(source)) {
    const pending = loadStyle(source);
    pending.catch(() => styleCache.delete(source));
    styleCache.set(source, pending);
  }
  return styleCache.get(source)!;
}

export function MapView() {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const overlayRef = useRef<MapboxOverlay | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const [dividerLongitude, setDividerLongitude] = useState<number | null>(null);
  const [basemapError, setBasemapError] = useState<string | null>(null);

  const view = useWorkbench((s) => s.view);
  const stack = useWorkbench((s) => s.stack);
  const layerInfo = useWorkbench((s) => s.layerInfo);
  const basemap = useWorkbench((s) => s.basemap);
  const swipe = useWorkbench((s) => s.swipe);
  const setView = useWorkbench((s) => s.setView);

  // Create the map once.
  useEffect(() => {
    if (!container.current) return;
    const { view: initial } = useWorkbench.getState();
    const map = new maplibregl.Map({
      container: container.current,
      style: { version: 8, sources: {}, layers: [] },
      center: [initial.longitude, initial.latitude],
      zoom: initial.zoom,
      attributionControl: false,
      canvasContextAttributes: { preserveDrawingBuffer: true },
    });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");
    map.addControl(new maplibregl.ScaleControl(), "bottom-right");
    const overlay = new MapboxOverlay({ interleaved: true, layers: [] });
    map.addControl(overlay);
    map.on("moveend", () => {
      const c = map.getCenter();
      setView({ longitude: c.lng, latitude: c.lat, zoom: map.getZoom() });
      const b = map.getBounds();
      useWorkbench.getState().setViewBounds([
        Math.max(-180, b.getWest()),
        Math.max(-90, b.getSouth()),
        Math.min(180, b.getEast()),
        Math.min(90, b.getNorth()),
      ]);
    });
    map.on("load", () => {
      setMapReady(true);
      map.fire("moveend");
    });
    mapRef.current = map;
    overlayRef.current = overlay;
    (window as unknown as { __map?: maplibregl.Map }).__map = map; // for e2e tests
    return () => {
      map.remove();
      mapRef.current = null;
      overlayRef.current = null;
    };
  }, [setView]);

  // Follow view changes that did not come from the map itself (shared links, presets).
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const c = map.getCenter();
    const moved =
      Math.abs(c.lng - view.longitude) > 1e-6 ||
      Math.abs(c.lat - view.latitude) > 1e-6 ||
      Math.abs(map.getZoom() - view.zoom) > 1e-3;
    if (moved) map.jumpTo({ center: [view.longitude, view.latitude], zoom: view.zoom });
  }, [view]);

  // Basemap: load, customise, apply. A failed load keeps the current basemap.
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    let cancelled = false;
    resolveStyle(basemap.provider, basemap.customUrl)
      .then((style) => {
        if (cancelled) return;
        setBasemapError(null);
        map.setStyle(customizeStyle(style, basemap), { diff: false });
      })
      .catch((err: Error) => !cancelled && setBasemapError(err.message));
    return () => {
      cancelled = true;
    };
  }, [basemap]);

  // Swipe divider position in longitude, recomputed as the map moves.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !swipe.enabled) {
      setDividerLongitude(null);
      return;
    }
    const update = () => {
      const { clientWidth, clientHeight } = map.getContainer();
      setDividerLongitude(map.unproject([clientWidth * swipe.position, clientHeight / 2]).lng);
    };
    update();
    map.on("move", update);
    return () => {
      map.off("move", update);
    };
  }, [swipe.enabled, swipe.position, mapReady]);

  // Data layers.
  useEffect(() => {
    overlayRef.current?.setProps({
      layers: buildDataLayers(stack, layerInfo, swipe, dividerLongitude),
    });
  }, [stack, layerInfo, swipe, dividerLongitude, mapReady]);

  return (
    <div className="map-wrap">
      <div ref={container} className="map" data-testid="map" />
      {swipe.enabled && <SwipeHandle />}
      {basemapError && (
        <div className="map-error" role="alert">
          Basemap: {basemapError}
        </div>
      )}
    </div>
  );
}
