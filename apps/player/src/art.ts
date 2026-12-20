import type { Scene } from "@floppy/format";
import { game, urls } from "./disk.ts";

export const latchTime = 900;

export class Artwork {
  private ctx: CanvasRenderingContext2D;
  private pictures = new Map<string, HTMLImageElement>();
  private timer = 0;
  private enteredAt = 0;
  private active: string | undefined;
  private still = false;
  constructor(private canvas: HTMLCanvasElement) {
    this.ctx = canvas.getContext("2d", { alpha: false })!;
    this.ctx.imageSmoothingEnabled = false;
    for (const [name, scene] of Object.entries(game.assets.scenes)) {
      const image = new Image();
      image.onload = () => {
        if (this.active === name) this.draw();
      };
      image.src = urls.get(scene.file)!;
      this.pictures.set(name, image);
    }
    document.addEventListener("visibilitychange", () => this.draw());
  }
  configure(crt: boolean, still: boolean) {
    this.canvas.parentElement!.classList.toggle("crt", crt);
    this.still = still;
    this.draw();
  }
  show(id?: string) {
    if (id === this.active) return;
    this.active = id;
    this.enteredAt = performance.now();
    this.canvas.dataset.scene = id ?? "";
    this.canvas.setAttribute("aria-label", id ? game.assets.scenes[id]!.alt : "");
    this.draw();
  }
  private draw() {
    clearTimeout(this.timer);
    if (document.hidden || !this.active) return;
    const image = this.pictures.get(this.active)!;
    this.ctx.fillStyle = "#060626";
    this.ctx.fillRect(0, 0, 320, 200);
    if (!image.complete || !image.naturalWidth) return;
    this.ctx.drawImage(image, 0, 0);
    const ui = game.presentation;
    if (!this.still && ui?.driveScene === this.active && ui.insertedScene) {
      const empty = this.pictures.get(ui.insertedScene)!;
      const elapsed = performance.now() - this.enteredAt;
      if (elapsed > 300 && empty.complete && empty.naturalWidth)
        this.insert(image, empty, Math.min(1, (elapsed - 300) / (latchTime - 300)));
      if (elapsed < latchTime) this.timer = window.setTimeout(() => this.draw(), 1000 / 30);
      return;
    }
    const scene = game.assets.scenes[this.active]!;
    if (this.still || !scene.layers?.length) return;
    this.layers(scene, performance.now());
    this.timer = window.setTimeout(() => this.draw(), 100);
  }

  // The drive plates share a slot at row 93. Only the disk moves. Its
  // projected width decreases from 186 to 146 pixels as it enters the drive.
  private insert(disk: HTMLImageElement, empty: HTMLImageElement, time: number) {
    const ctx = this.ctx;
    ctx.drawImage(empty, 0, 0);
    const slot = 93,
      rim = 148,
      depth = rim - slot;
    const taper = 186 / 146 - 1;
    const travel = 1.21 * time * time * (3 - 2 * time);
    const project = (z: number) => slot + Math.round((depth * z) / (1 + taper * (1 - z)));
    const inset = (y: number) => Math.round((20 * (rim - y)) / depth);
    const edge = project(1 - travel);
    // Sample one logical row at a time in perspective. Clipping at the
    // slot keeps the label behind the bezel and the surrounding scene fixed.
    for (let y = slot; y < edge; y++) {
      const f = (y - slot) / depth;
      const z = (f * (1 + taper)) / (1 + f * taper);
      const sourceY = Math.min(rim - 1, project(z + travel));
      const from = inset(sourceY),
        to = inset(y);
      ctx.drawImage(disk, 56 + from, sourceY, 186 - 2 * from, 1, 56 + to, y, 186 - 2 * to, 1);
    }
    const height = Math.round(11 / (1 + taper * travel));
    const to = inset(edge);
    for (let y = Math.max(edge, slot); y < edge + height; y++) {
      const sourceY = rim + Math.floor(((y - edge) * 11) / height);
      ctx.drawImage(disk, 56, sourceY, 186, 1, 56 + to, y, 186 - 2 * to, 1);
    }
  }
  private layers(scene: Scene, time: number) {
    for (const l of scene.layers ?? []) {
      const phase = (time % l.period) / l.period;
      const { x, y, width } = l;
      this.ctx.fillStyle = l.color;
      if (l.kind === "glint" && phase < 0.26) {
        const radius = Math.round(Math.sin((phase * Math.PI) / 0.26) * 3);
        this.ctx.fillRect(x - radius, y, 2 * radius + 1, 1);
        this.ctx.fillRect(x, y - radius, 1, 2 * radius + 1);
      }
      if (l.kind === "blink" && phase < 0.29) this.ctx.fillRect(x, y, width, 1);
      if (l.kind === "sweep") this.ctx.fillRect(x + Math.floor(phase * width), y - 1, 1, 3);
    }
  }
}
