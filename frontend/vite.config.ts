import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The browser only ever talks to this origin; /api (including the WebSocket)
// is proxied to the local FastAPI backend. In the Arena preview environment
// this keeps everything same-origin under the proxied host.
const backendUrl = process.env.STUDIO_BACKEND_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  base: "./",
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    allowedHosts: true,
    proxy: {
      "/api": {
        target: backendUrl,
        changeOrigin: true,
        ws: true,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
