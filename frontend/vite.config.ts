import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
// The build-only adapter is plain JS and is independently tested by Node.
// @ts-ignore Vite loads this ESM build plugin directly.
import { pixiCanvasProbe138 } from "./build/pixiCanvasProbe138.mjs";

// @ts-ignore Vite loads this ESM build plugin directly.
import { contentAssets147 } from "./build/contentAssets147.mjs";

export default defineConfig({
  plugins: [contentAssets147(), pixiCanvasProbe138(), react()],
  optimizeDeps: {exclude: ["pixi.js"]},
  build: {manifest: true},
  server: {
    host: "0.0.0.0",
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
      "/ws": {
        target: "ws://localhost:8000",
        ws: true,
      },
    },
  },
});
