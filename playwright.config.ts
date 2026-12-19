import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:4180/";
export default defineConfig({
  testDir: "./tests/browser",
  timeout: 60000,
  expect: { timeout: 6000 },
  workers: 3,
  reporter: [["list"], ["json", { outputFile: "test-results/results.json" }]],
  projects: ["chromium", "firefox", "webkit"].map((name) => ({
    name,
    testIgnore: name === "chromium" ? [] : ["**/zoom.spec.ts"],
    use: { browserName: name as "chromium" | "firefox" | "webkit" },
  })),
  use: {
    baseURL,
    viewport: { width: 1440, height: 900 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "npm run preview -- --host 127.0.0.1 --port 4180 --strictPort",
    url: baseURL,
    reuseExistingServer: false,
  },
});
