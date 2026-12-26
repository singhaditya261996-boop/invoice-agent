import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the API runs on :8000 (or $API_PORT) and is proxied under /api (no CORS needed).
// Read without Node's type definitions, which this project does not install.
const apiPort = (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env.API_PORT ?? "8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: { "/api": { target: `http://localhost:${apiPort}`, rewrite: (path) => path.replace(/^\/api/, "") } },
  },
});
