import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
// Proxy /api to your Flask (5000) or Express backend during development
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:5000" } },
});
