/**
 * Where each backend lives. Every backend is reached through the reverse proxy by path, so by
 * default these are same-origin prefixes. Set VITE_* variables to point at another host. A new
 * backend (for example a Node service) gets its own entry here and its own proxy route.
 */
export const backends = {
  /** Layer server: catalog, tiles, compute. */
  layerServer: import.meta.env.VITE_LAYER_SERVER_URL ?? "",
  /** Terracotta's native API, mounted by the layer server. */
  terracotta: import.meta.env.VITE_TERRACOTTA_URL ?? "/tc",
} as const;
