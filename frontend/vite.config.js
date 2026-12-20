import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The browser talks to Vite. /api is forwarded to Django and the prefix
// is removed, so Django keeps /geocode/, /trip/, and /corridor/.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8001",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
