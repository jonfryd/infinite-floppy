import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:8319/";
export default defineConfig({
  testDir: "./tests/studio",
  testMatch: "**/*.spec.ts",
  timeout: 60000,
  expect: { timeout: 6000 },
  workers: 3,
  reporter: [["list"], ["json", { outputFile: "test-results/studio.json" }]],
  projects: (["chromium", "firefox", "webkit"] as const).map((browserName) => ({
    name: browserName,
    use: { browserName },
  })),
  use: {
    baseURL,
    viewport: { width: 1440, height: 900 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: {
    env: { FLOPPY_LIBRARY: "../../test-results/library" },
    command: "cd apps/studio && python3 -m studio serve --port 8319",
    url: baseURL,
    reuseExistingServer: false,
  },
});
