import { defineConfig } from "@playwright/test";

const local = "http://127.0.0.1:4182/infinite-floppy/";
export default defineConfig({
  testDir: "./tests/pages",
  workers: 2,
  use: { baseURL: process.env.DISK_BOX_URL || local },
  projects: ["chromium", "firefox", "webkit"].map((name) => ({
    name,
    use: { browserName: name as "chromium" | "firefox" | "webkit" },
  })),
  webServer: process.env.DISK_BOX_URL
    ? []
    : {
        command:
          "vite preview --outDir _site --base /infinite-floppy/ --host 127.0.0.1 --port 4182 --strictPort",
        url: local,
      },
});
