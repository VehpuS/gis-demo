import { compressToEncodedURIComponent, decompressFromEncodedURIComponent } from "lz-string";

import { initialShared, type SharedState } from "./store";

const PREFIX = "#s=";

export function encodeState(state: SharedState): string {
  const view = {
    ...state.view,
    longitude: Number(state.view.longitude.toFixed(5)),
    latitude: Number(state.view.latitude.toFixed(5)),
    zoom: Number(state.view.zoom.toFixed(2)),
  };
  return PREFIX + compressToEncodedURIComponent(JSON.stringify({ v: 1, ...state, view }));
}

/** Parse a shared URL hash. Unknown or broken hashes give null, and missing parts get defaults. */
export function decodeState(hash: string): SharedState | null {
  if (!hash.startsWith(PREFIX)) return null;
  try {
    const json = decompressFromEncodedURIComponent(hash.slice(PREFIX.length));
    if (!json) return null;
    const raw = JSON.parse(json);
    if (raw.v !== 1) return null;
    return {
      view: { ...initialShared.view, ...raw.view },
      stack: Array.isArray(raw.stack) ? raw.stack : [],
      basemap: {
        ...initialShared.basemap,
        ...raw.basemap,
        groups: { ...initialShared.basemap.groups, ...raw.basemap?.groups },
      },
      swipe: { ...initialShared.swipe, ...raw.swipe },
    };
  } catch {
    return null;
  }
}
