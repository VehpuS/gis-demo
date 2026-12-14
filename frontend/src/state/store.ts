import { create } from "zustand";

import type { CatalogLayer } from "../api/layerServer";

export interface ViewState {
  longitude: number;
  latitude: number;
  zoom: number;
}

export interface StackItem {
  /** Catalog layer id. */
  id: string;
  visible: boolean;
  opacity: number;
  colormap?: string;
  stretch?: [number, number];
  time?: string;
  style?: string;
}

export type BasemapGroup = "labels" | "roads" | "boundaries" | "buildings";
export type BasemapTheme = "default" | "dark" | "muted";

export interface BasemapState {
  /** Provider id from basemaps.ts, or "custom". */
  provider: string;
  customUrl?: string;
  groups: Record<BasemapGroup, boolean>;
  opacity: number;
  theme: BasemapTheme;
}

export interface SwipeState {
  enabled: boolean;
  left?: string;
  right?: string;
  /** Divider position as a fraction of the map width. */
  position: number;
}

/** The part of the state that is shared through the URL. */
export interface SharedState {
  view: ViewState;
  stack: StackItem[];
  basemap: BasemapState;
  swipe: SwipeState;
}

interface WorkbenchState extends SharedState {
  /** Catalog records for layers in the stack, so the map can render without refetching. */
  layerInfo: Record<string, CatalogLayer>;
  /** Current map extent [west, south, east, north]; not shared. */
  viewBounds: [number, number, number, number] | null;
  setViewBounds: (bounds: [number, number, number, number]) => void;
  setView: (view: ViewState) => void;
  addLayer: (layer: CatalogLayer) => void;
  rememberLayer: (layer: CatalogLayer) => void;
  removeLayer: (id: string) => void;
  moveLayer: (id: string, delta: -1 | 1) => void;
  updateLayer: (id: string, patch: Partial<StackItem>) => void;
  setBasemap: (patch: Partial<BasemapState>) => void;
  setBasemapGroup: (group: BasemapGroup, on: boolean) => void;
  setSwipe: (patch: Partial<SwipeState>) => void;
  replaceShared: (shared: SharedState) => void;
}

export const initialShared: SharedState = {
  view: { longitude: 4.6, latitude: 52.2, zoom: 6 },
  stack: [],
  basemap: {
    provider: "openfreemap-positron",
    groups: { labels: true, roads: true, boundaries: true, buildings: true },
    opacity: 1,
    theme: "default",
  },
  swipe: { enabled: false, position: 0.5 },
};

export const useWorkbench = create<WorkbenchState>()((set) => ({
  ...initialShared,
  layerInfo: {},
  viewBounds: null,
  setViewBounds: (viewBounds) => set({ viewBounds }),
  setView: (view) => set({ view }),
  addLayer: (layer) =>
    set((s) => {
      if (s.stack.some((item) => item.id === layer.id)) return s;
      const item: StackItem = { id: layer.id, visible: true, opacity: 1 };
      if (layer.source_kind === "terracotta") {
        item.colormap = "viridis";
        if (layer.value_min !== null && layer.value_max !== null) {
          item.stretch = [layer.value_min, layer.value_max];
        }
      }
      // Top of the list draws on top of the map.
      return { stack: [item, ...s.stack], layerInfo: { ...s.layerInfo, [layer.id]: layer } };
    }),
  rememberLayer: (layer) => set((s) => ({ layerInfo: { ...s.layerInfo, [layer.id]: layer } })),
  removeLayer: (id) =>
    set((s) => ({
      stack: s.stack.filter((item) => item.id !== id),
      swipe:
        s.swipe.left === id || s.swipe.right === id
          ? { ...s.swipe, enabled: false, left: undefined, right: undefined }
          : s.swipe,
    })),
  moveLayer: (id, delta) =>
    set((s) => {
      const index = s.stack.findIndex((item) => item.id === id);
      const target = index + delta;
      if (index < 0 || target < 0 || target >= s.stack.length) return s;
      const stack = [...s.stack];
      [stack[index], stack[target]] = [stack[target], stack[index]];
      return { stack };
    }),
  updateLayer: (id, patch) =>
    set((s) => ({ stack: s.stack.map((item) => (item.id === id ? { ...item, ...patch } : item)) })),
  setBasemap: (patch) => set((s) => ({ basemap: { ...s.basemap, ...patch } })),
  setBasemapGroup: (group, on) =>
    set((s) => ({ basemap: { ...s.basemap, groups: { ...s.basemap.groups, [group]: on } } })),
  setSwipe: (patch) => set((s) => ({ swipe: { ...s.swipe, ...patch } })),
  replaceShared: (shared) => set({ ...shared }),
}));

export function selectShared(s: SharedState): SharedState {
  return { view: s.view, stack: s.stack, basemap: s.basemap, swipe: s.swipe };
}
