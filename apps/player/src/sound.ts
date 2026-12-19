import type { Assets, Score } from "@floppy/format";

type Track = { source: AudioBufferSourceNode; level: GainNode; id: string };
type Mix = { music: boolean; sound: boolean };

// Render each arrangement once. Looping an AudioBuffer lets the audio clock
// handle every note, including during layout work or a long transcript repaint.
function synthesize(ctx: AudioContext, score: Score) {
  const hz = 24000;
  const step = 60 / (score.tempo * score.stepsPerBeat);
  const buffer = ctx.createBuffer(1, Math.ceil(hz * step * score.loopEnd), hz);
  const samples = buffer.getChannelData(0);
  let noise = 0x317;
  for (const note of score.notes) {
    const freq = 440 * 2 ** ((note.pitch - 69) / 12);
    const length = Math.floor(hz * step * note.duration);
    const start = Math.floor(hz * step * note.start);
    const duty = note.voice === "pulse1" ? 0.25 : 0.5;
    const attack = Math.min(0.009 * hz, length / 6);
    const release = Math.min(0.09 * hz, length * 0.42);
    let held = 0;
    const update = Math.max(1, Math.floor(hz / (freq * 6)));
    for (let i = 0; i < length; i++) {
      const phase = ((i * freq) / hz) % 1;
      const envelope = Math.min(1, i / attack, (length - i) / release) * (1 - (0.45 * i) / length);
      let value: number;
      if (note.voice === "triangle") value = 4 * Math.abs(phase - 0.5) - 1;
      else if (note.voice === "noise") {
        if (i % update === 0) {
          noise = (Math.imul(noise, 1664525) + 1013904223) >>> 0;
          held = noise / 2147483648 - 1;
        }
        value = held * (1 - i / length) ** 2;
      } else value = ((phase < duty ? 1 : 0) - duty) * 1.5;
      samples[start + i] = samples[start + i]! + envelope * value * note.gain;
    }
  }
  return buffer;
}

export class Sound {
  private ctx?: AudioContext;
  private track: Track | undefined;
  private musicBus: GainNode | undefined;
  private requested: string | undefined;
  private readonly cache = new Map<Score, AudioBuffer>();
  private readonly effects = new Set<AudioBufferSourceNode>();
  private failed = false;
  constructor(
    private readonly assets: Assets,
    private mix: Mix,
  ) {
    document.addEventListener("visibilitychange", () => this.sync());
  }

  /** Called directly from a key or click. Some browsers require user activation. */
  unlock() {
    if (this.failed || (!this.mix.music && !this.mix.sound)) return;
    try {
      this.ctx ??= new AudioContext();
      this.sync();
    } catch {
      this.failed = true;
    }
  }
  private sync() {
    if (!this.ctx) return;
    const shouldPlay = !document.hidden && (this.mix.music || this.mix.sound);
    if (!shouldPlay) {
      if (this.ctx.state === "running") void this.ctx.suspend().catch(() => {});
      return;
    }
    if (this.ctx.state !== "running") void this.ctx.resume().catch(() => {});
    this.play(this.requested);
  }
  configure(mix: Mix) {
    this.mix = mix;
    if (!mix.sound) for (const fx of this.effects) fx.stop();
    this.play(this.requested);
    this.sync();
  }
  private source(ctx: AudioContext, score: Score) {
    let buffer = this.cache.get(score);
    if (!buffer) {
      buffer = synthesize(ctx, score);
      this.cache.set(score, buffer);
    }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    return source;
  }
  play(id?: string) {
    this.requested = id;
    const ctx = this.ctx;
    if (!ctx || this.failed) return;
    const next = this.mix.music ? id : undefined;
    if (this.track?.id === next) return;
    try {
      const now = ctx.currentTime;
      const previous = this.track;
      if (!next) {
        // A suspended context freezes fades too. Disconnect the whole score,
        // including a previous crossfade, before sound effects can resume it.
        this.musicBus?.disconnect();
        this.musicBus = undefined;
        previous?.source.stop();
        this.track = undefined;
        return;
      }
      if (previous) {
        const volume = previous.level.gain.value;
        previous.level.gain.cancelScheduledValues(now);
        previous.level.gain.setValueAtTime(volume, now);
        previous.level.gain.linearRampToValueAtTime(0, now + 0.5);
        previous.source.stop(now + 0.51);
        this.track = undefined;
      }
      const score = this.assets.scores[next];
      if (!score) return;
      const source = this.source(ctx, score);
      const level = ctx.createGain();
      level.gain.setValueAtTime(previous ? 0 : 0.65, now);
      level.gain.linearRampToValueAtTime(0.65, now + 0.5);
      source.loop = true;
      source.loopStart = (score.loopStart * 60) / (score.tempo * score.stepsPerBeat);
      source.loopEnd = source.buffer!.duration;
      if (!this.musicBus) {
        this.musicBus = ctx.createGain();
        this.musicBus.connect(ctx.destination);
      }
      source.connect(level).connect(this.musicBus);
      source.onended = () => {
        source.disconnect();
        level.disconnect();
      };
      source.start();
      this.track = { source, level, id: next };
    } catch {
      this.failed = true;
    }
  }
  cue(id?: string) {
    const ctx = this.ctx;
    const score = id && this.assets.sounds[id];
    if (!ctx || !this.mix.sound || !score || this.failed) return;
    try {
      const source = this.source(ctx, score);
      source.connect(ctx.destination);
      this.effects.add(source);
      source.onended = () => {
        source.disconnect();
        this.effects.delete(source);
      };
      source.start();
    } catch {
      this.failed = true;
    }
  }
}
