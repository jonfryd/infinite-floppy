import type { Scene } from "@floppy/format";
import { game, urls } from "./disk.ts";

export class Artwork {
  private ctx: CanvasRenderingContext2D;
  private pictures = new Map<string, HTMLImageElement>();
  private timer = 0;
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
    const scene = game.assets.scenes[this.active]!;
    if (this.still || !scene.layers?.length) return;
    this.layers(scene, performance.now());
    this.timer = window.setTimeout(() => this.draw(), 100);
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
