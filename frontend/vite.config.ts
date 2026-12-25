import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  esbuild: { jsx: "automatic" },
  plugins: [tailwind()],
  server: {
    strictPort: true,
    proxy: Object.fromEntries(
      ["/api", "/media", "/admin", "/static"].map((x) => [
        x,
        "http://127.0.0.1:" + (process.env.BACKEND_PORT || 8000),
      ]),
    ),
  },
});
