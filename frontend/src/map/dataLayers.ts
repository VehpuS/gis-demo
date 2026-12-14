import type { Layer } from "@deck.gl/core";
import { ClipExtension } from "@deck.gl/extensions";
import { TileLayer } from "@deck.gl/geo-layers";
import { BitmapLayer } from "@deck.gl/layers";

import { tileUrlTemplate, type CatalogLayer } from "../api/layerServer";
import type { StackItem, SwipeState } from "../state/store";

/** Load a PNG tile as an ImageBitmap. Errors (502 etc.) leave the tile empty. */
async function fetchTileImage({ url, signal }: { url?: string | null; signal?: AbortSignal }) {
  if (!url) return null;
  const response = await fetch(url, { signal });
  if (!response.ok) return null;
  return createImageBitmap(await response.blob());
}

export function tileUrlFor(item: StackItem, info: CatalogLayer | undefined): string {
  const isTerracotta = info?.source_kind === "terracotta";
  return tileUrlTemplate(item.id, {
    time: item.time,
    style: item.style,
    colormap: isTerracotta ? item.colormap : undefined,
    stretch: isTerracotta ? item.stretch : undefined,
  });
}

/**
 * Deck.gl layers for the stack. The first stack item is drawn last (on top). With swipe on, the
 * left layer is clipped to the west of the divider and the right layer to the east.
 */
export function buildDataLayers(
  stack: StackItem[],
  info: Record<string, CatalogLayer>,
  swipe: SwipeState,
  dividerLongitude: number | null,
): Layer[] {
  const clip = new ClipExtension();
  return [...stack]
    .reverse()
    .filter((item) => item.visible)
    .map((item) => {
      const catalog = info[item.id];
      let clipBounds: [number, number, number, number] | undefined;
      if (swipe.enabled && dividerLongitude !== null) {
        if (item.id === swipe.left) clipBounds = [-180, -90, dividerLongitude, 90];
        if (item.id === swipe.right) clipBounds = [dividerLongitude, -90, 180, 90];
      }
      const bounds = catalog?.bounds ?? undefined;
      return new TileLayer({
        id: `tiles:${item.id}`,
        data: tileUrlFor(item, catalog),
        opacity: item.opacity,
        minZoom: 0,
        maxZoom: 22,
        tileSize: 256,
        extent: bounds ? [bounds[0], bounds[1], bounds[2], bounds[3]] : undefined,
        maxRequests: 8,
        extensions: clipBounds ? [clip] : [],
        clipBounds,
        getTileData: fetchTileImage,
        renderSubLayers: (props) => {
          const { boundingBox } = props.tile;
          if (!props.data) return null;
          return new BitmapLayer(props, {
            data: undefined,
            image: props.data,
            bounds: [boundingBox[0][0], boundingBox[0][1], boundingBox[1][0], boundingBox[1][1]],
          });
        },
      });
    });
}
