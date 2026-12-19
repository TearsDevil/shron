import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { existsSync } from "node:fs";
import { resolve } from "node:path";

const sparkPrototype = process.env.VITE_SHRON_SPARKS092 === "1";
const closed = "assets/sparks092-private";

export default defineConfig({
  plugins: [react(), {
    name: "shron-protect-private-sparks",
    configResolved(config) {
      if (!sparkPrototype && config.command === "build" && config.publicDir
          && existsSync(resolve(config.publicDir, closed))) {
        throw new Error("Closed Five Sparks art is staged. Use a clean checkout for stock builds.");
      }
    },
    configureServer(server) {
      if (sparkPrototype) return;
      server.middlewares.use((req, res, next) => {
        let path: string;
        try { path = decodeURIComponent((req.url ?? "").split("?")[0]); }
        catch { next(); return; }
        if (!path.includes("/" + closed)) { next(); return; }
        res.statusCode = 404;
        res.end();
      });
    },
  }],
  build: {manifest: true},
  server: {
    host: sparkPrototype ? "127.0.0.1" : "0.0.0.0",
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
