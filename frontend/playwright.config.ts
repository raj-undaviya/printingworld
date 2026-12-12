import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 60000,
  outputDir: ".next/test-results",
  use: { baseURL: "http://127.0.0.1:3187", channel: "chrome" },
  webServer: [
    { command: "node tests/mock-api.mjs", port: 3191 },
    {
      env: {
        PW_ISOLATED: "1",
        PRINTINGWORLD_API_URL: "http://127.0.0.1:3191/api/v1",
      },
      command: "npm run dev -- --hostname 127.0.0.1 --port 3187",
      url: "http://127.0.0.1:3187/dev/components",
      timeout: 120000,
    },
  ],
});
