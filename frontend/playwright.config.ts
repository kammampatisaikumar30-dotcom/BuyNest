import { defineConfig } from "@playwright/test";
import { randomUUID } from "node:crypto";
process.env.BROWSER_PASSWORD ??= randomUUID();
export default defineConfig({
  workers: 1,
  timeout: 90000,
  use: { channel: "chrome", baseURL: "http://127.0.0.1:5182" },
  webServer: [
    {
      command: "..\\.venv\\Scripts\\python.exe browser_test_server.py",
      cwd: "../backend",
      url: "http://127.0.0.1:8012/api/options/",
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 5182",
      env: { BACKEND_PORT: "8012" },
      url: "http://127.0.0.1:5182",
    },
  ],
});
