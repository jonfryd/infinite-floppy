import { createServer } from "node:http";
import { readFileSync, readdirSync } from "node:fs";
import { extname, join, relative, sep } from "node:path";
import { test as base, expect, run, type } from "./support.ts";

type Disk = { url: string; revision: "a" | "b" | "incomplete"; missing: boolean };
const mime: Record<string, string> = {
  ".js": "text/javascript",
  ".css": "text/css",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".html": "text/html; charset=utf-8",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
};
// Serve only dist files on a fresh local origin. Tag the document and worker
// to distinguish two releases while leaving the actual cache logic intact.
const test = base.extend<{ disk: Disk }>({
  disk: async ({}, use) => {
    const files = new Map<string, Buffer>();
    for (const entry of readdirSync("dist", { recursive: true, withFileTypes: true })) {
      if (entry.isFile()) {
        const path = join(entry.parentPath, entry.name);
        files.set("/game/" + relative("dist", path).split(sep).join("/"), readFileSync(path));
      }
    }
    const disk: Disk = { url: "", revision: "a", missing: false };
    const server = createServer((req, res) => {
      const path = req.url === "/game/" ? "/game/index.html" : req.url!;
      if (path === "/observer") {
        res
          .writeHead(200, { "Content-Type": "text/html" })
          .end("<!doctype html><title>Observer</title>");
        return;
      }
      const file = files.get(path);
      if (!file) {
        if (path === "/game/missing.png") disk.missing = true;
        res.writeHead(404).end();
        return;
      }
      res.writeHead(200, {
        "Content-Type": mime[extname(path)] ?? "text/plain",
        "Cache-Control": "no-store",
      });
      if (path === "/game/index.html") {
        res.end(
          file
            .toString()
            .replace('<html lang="en">', '<html lang="en" data-release="' + disk.revision + '">'),
        );
      } else if (path === "/game/sw.js") {
        const source = file
          .toString()
          .replace(/^const REVISION=.*?;/, 'const REVISION="' + disk.revision + '";');
        res.end(
          disk.revision === "incomplete"
            ? source.replace("const FILES=[", 'const FILES=["missing.png",')
            : source,
        );
      } else res.end(file);
    });
    await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
    const address = server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    disk.url = "http://127.0.0.1:" + address.port + "/";
    try {
      await use(disk);
    } finally {
      server.closeAllConnections();
      server.close();
    }
  },
  baseURL: async ({ disk }, use) => use(disk.url),
});

test("U01 | an incomplete install never claims readiness or prevents play", async ({ page, disk }) => {
  disk.revision = "incomplete";
  await page.goto("/game/");
  await expect.poll(() => disk.missing).toBe(true);
  await page.waitForFunction(async () => !(await navigator.serviceWorker.getRegistration()));
  await page.keyboard.press("Escape");
  await run(page, ["read terminal", "n"]);
  await expect(page.locator("#room")).toHaveText("Central Hub");
  await expect(page.locator("html")).not.toHaveAttribute("data-offline", "ready");
  await page.keyboard.press("Escape");
  await expect(page.locator("#notice")).toBeEmpty();
});

test("U01 | a waiting update keeps the active release intact until its last tab closes", async ({
  page,
  disk,
  context,
}) => {
  await page.goto("/game/");
  await expect(page.locator("html")).toHaveAttribute("data-release", "a");
  await expect(page.locator("html")).toHaveAttribute("data-offline", "ready");
  await page.waitForFunction(() => !!navigator.serviceWorker.controller);
  await page.keyboard.press("Escape");
  await type(page, "read terminal");
  disk.revision = "b";
  await page.evaluate(async () => {
    await (await navigator.serviceWorker.ready).update();
  });
  await page.waitForFunction(async () => !!(await navigator.serviceWorker.ready).waiting);
  const old = await page.evaluate(async () => (await fetch("./index.html")).text());
  expect(old).toContain('data-release="a"');
  await run(page, ["n", "w", "get jumper", "save"]);
  await expect(page.locator("#log")).toContainText("Saved to the manual slot.");
  const observer = await context.newPage();
  await observer.goto("/observer");
  const keys = () => observer.evaluate(async () => (await caches.keys()).sort());
  const prefix = "infinite-floppy-" + disk.url + "game/-";
  expect(await keys()).toEqual([prefix + "a", prefix + "b"]);
  await page.close();
  await expect.poll(keys).toEqual([prefix + "b"]);
  await context.setOffline(true);
  await observer.goto("/game/");
  await expect(observer.locator("html")).toHaveAttribute("data-release", "b");
  await observer.keyboard.press("Escape");
  await type(observer, "load");
  await expect(observer.locator("#options button").first()).toHaveText(/Manual.*Workshop/);
  await observer.keyboard.press("Enter");
  await observer.keyboard.press("Enter");
  await type(observer, "i");
  await expect(observer.locator("#announcement")).toContainText("copper jumper");
});
