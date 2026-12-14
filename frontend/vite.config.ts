/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development Vite proxies backend paths the same way Caddy does in docker compose.
const layerServer = process.env.LAYER_SERVER_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  // MapLibre loads its worker relative to its own module (import.meta.url); pre-bundling would
  // move the module away from the worker file.
  optimizeDeps: { exclude: ["maplibre-gl"] },
  server: {
    proxy: {
      "/api": layerServer,
      "/tc": layerServer,
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test-setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
  },
});
