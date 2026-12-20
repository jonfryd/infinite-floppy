import "@fontsource/jersey-15/latin-400.css";
import "@fontsource/press-start-2p/latin-400.css";
import "./style.css";
import {
  begin,
  confirmation,
  help,
  hint,
  submit,
  undo,
  view,
  vocabulary,
  type Session,
  type Intent,
} from "@floppy/core";
import { parse, uiCommand, type Clarification, type UICommand } from "@floppy/parser";
import { game, cacheDisk } from "./disk.ts";
import { Artwork, latchTime } from "./art.ts";
import { Sound } from "./sound.ts";
import { preferences, remember, type Preferences } from "./storage.ts";
import { Saves } from "./saves.ts";
import { byId, Panel, Transcript, type Option } from "./ui.ts";

const stage = byId("stage");
const input = byId<HTMLInputElement>("command");
const panel = new Panel();
const transcript = new Transcript();
const art = new Artwork(document.querySelector("canvas")!);
const prefs = preferences();
const audio = new Sound(game.assets, prefs);
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
const ui = game.presentation ?? {};
document.title = "Infinite Floppy · " + game.title;
const saves = new Saves(
  panel,
  () => session,
  (loaded) => replace(loaded, "Save restored."),
  notify,
);

type Screen = "title" | "box" | "intro" | "play";
let screen: Screen = "title";
let session = begin(game, 317);
let pending: Clarification | undefined;
let hintId = "",
  hintLevel = 0;
let callbacks: number[] = [];
const recall: string[] = [];
let cursor = 0,
  draft = "";
let composing = false;

function notify(message: string) {
  if (panel.open) panel.note(message);
  else transcript.say(message);
}
function setScreen(id: Screen) {
  for (const name of ["title", "box", "intro", "play"]) byId(name).hidden = name !== id;
  stage.dataset.screen = screen = id;
  for (const timer of callbacks) clearTimeout(timer);
  callbacks = [];
  fit();
}
function title() {
  setScreen("title");
  art.show(ui.titleScene);
  audio.play(ui.titleScore);
  byId("enter").focus();
}
function box() {
  setScreen("box");
  art.show(ui.boxScene);
  byId("disk").textContent = game.title;
  byId("genre").textContent = ui.genre ?? "";
  byId("duration").textContent = ui.duration ?? "";
  byId("start").focus();
}
function intro() {
  if (reduceMotion.matches || prefs.still) {
    audio.cue(ui.insertSound);
    play();
    return;
  }
  setScreen("intro");
  art.show(ui.driveScene);
  byId("skip").focus();
  callbacks = [
    window.setTimeout(() => {
      art.show(ui.insertedScene);
      audio.cue(ui.insertSound);
    }, latchTime),
    window.setTimeout(play, 1750),
  ];
}
function play() {
  setScreen("play");
  transcript.redraw(session);
  refresh();
  input.focus({ preventScroll: true });
}
function refresh() {
  const v = view(game, session.state);
  byId("room").textContent = v.ending ?? v.name;
  byId("time").textContent = ui.label ?? "";
  stage.classList.toggle("ended", !!v.ending);
  art.show(v.scene);
  audio.play(v.score);
  const next = hint(game, session.state)?.id ?? "";
  if (next !== hintId) {
    hintId = next;
    hintLevel = 0;
  }
}
function replace(next: Session, notice: string, keepHints = false) {
  session = next;
  pending = undefined;
  if (!keepHints) hintLevel = 0;
  input.value = draft = "";
  cursor = recall.length;
  setScreen("play");
  refresh();
  transcript.redraw(session, notice);
  saves.write("auto");
  input.focus({ preventScroll: true });
}
function accept(action: Intent, original: string) {
  const next = submit(game, session, action, original);
  session = next.session;
  if (next.result.status === "changed") {
    refresh();
    saves.write("auto");
  }
  transcript.story(next.result.events, original);
  for (const event of next.result.events) if (event.kind === "cue") audio.cue(event.asset);
}
function send() {
  const raw = input.value;
  if (!raw.trim()) return;
  input.value = draft = "";
  recall.push(raw);
  cursor = recall.length;
  const uiAction = uiCommand(raw);
  if (uiAction) {
    if (uiAction !== "verbs" && uiAction !== "actions") pending = undefined;
    control(uiAction, raw);
    return;
  }
  const parsed = parse(raw, view(game, session.state), pending);
  pending = parsed.kind === "clarify" ? parsed : undefined;
  if (parsed.kind === "error" || parsed.kind === "clarify") {
    transcript.say(parsed.message, raw);
    return;
  }
  const message = confirmation(game, session.state, parsed);
  if (message) {
    panel.confirm("Final choice", message, () => accept(parsed, raw));
  } else accept(parsed, raw);
}

function showHelp() {
  panel.show(
    "Field guide",
    help(view(game, session.state)) +
      "\n↑ ↓ Recall  ·  Page Up / Down Scroll  ·  F2 Settings\n" +
      "Esc cancels a question or opens the menu.\n" +
      "SAVE  ·  LOAD  ·  RESTART  ·  UNDO works after an ending.",
    [{ label: "Back", run: () => panel.close() }],
  );
}
function applyPreferences() {
  const follow = screen === "play" && transcript.following();
  const still = reduceMotion.matches || prefs.still;
  document.documentElement.classList.toggle("still", still);
  document.documentElement.classList.toggle("system", prefs.system);
  art.configure(prefs.crt, still);
  audio.configure(prefs);
  fit(follow);
}
function settings(index = 0) {
  const names: Record<keyof Preferences, string> = {
    music: "Music",
    sound: "Sound effects",
    crt: "CRT scanlines",
    system: "System font",
    still: "Reduce motion",
  };
  const options: Option[] = (Object.keys(names) as (keyof Preferences)[]).map((key, i) => {
    const required = key === "still" && reduceMotion.matches;
    const value = required || prefs[key];
    return {
      label: names[key] + "  /  " + (value ? "On" : "Off"),
      pressed: value,
      disabled: required,
      run: () => {
        prefs[key] = !prefs[key];
        remember(prefs);
        audio.unlock();
        applyPreferences();
        settings(i);
      },
    };
  });
  const back = () => (screen === "play" ? pause() : panel.close());
  panel.show(
    "Settings",
    reduceMotion.matches ? "Motion is reduced by your system preference." : "Changes apply immediately.",
    [...options, { label: "Back", run: back }],
    back,
    index,
  );
}
function pause() {
  const resumed = () => panel.close();
  const item = (label: string, command: UICommand, key?: string): Option => ({
    label,
    ...(key ? { key } : {}),
    run: () => {
      panel.close();
      control(command);
    },
  });
  panel.show("Paused", game.title + "   /   Turn " + session.state.turn, [
    { label: "Resume", run: resumed },
    { label: "Field guide", run: showHelp },
    item("Undo", "undo", "u"),
    item("History", "history", "h"),
    ...(!session.state.ending ? [item("Save", "save", "s")] : []),
    item("Load", "load", "l"),
    item("Export JSON", "export"),
    item("Import JSON", "import"),
    { label: "Settings", run: () => settings() },
    item("Restart", "restart", "r"),
  ]);
  if (document.documentElement.dataset.offline === "ready") panel.note("Ready offline");
}
function control(cmd: UICommand, original?: string) {
  switch (cmd) {
    case "verbs":
    case "actions":
      transcript.say(vocabulary(game, session, cmd), original);
      return;
    case "menu":
      pause();
      return;
    case "hint": {
      const next = hint(game, session.state);
      if (!next) {
        transcript.say("No pending objective. UNDO to reconsider your choice.");
        return;
      }
      const level = Math.min(hintLevel++, 2);
      transcript.say(next.clues[level]!, "hint " + (level + 1) + "/3");
      return;
    }
    case "history":
      panel.show("History", transcript.all(), [{ label: "Back", run: () => panel.close() }]);
      byId("content").focus();
      return;
    case "credits":
      panel.show("Credits", ui.credits ?? game.title, [{ label: "Back", run: () => panel.close() }]);
      return;
    case "settings":
      settings();
      return;
    case "undo": {
      const last = undo(session);
      if (last === session) transcript.say("Nothing to undo yet.");
      else replace(last, "Undone  ·  " + view(game, last.state).name, true);
      return;
    }
    case "save":
      if (session.state.ending)
        transcript.say("The ending was autosaved. UNDO to return to the choice.");
      else saves.write("manual");
      return;
    case "load":
      void saves.choose();
      return;
    case "restart":
      panel.confirm(
        "Restart adventure",
        "Start from the beginning? This replaces your autosave. Your manual save stays intact.",
        () => replace(begin(game, 317), "Restarted."),
      );
      return;
    case "export":
      saves.export();
      return;
    case "import":
      saves.import();
      return;
    default: {
      const key = cmd.split(" ")[0] as "music" | "sound" | "crt";
      prefs[key] = cmd.endsWith("on");
      remember(prefs);
      audio.unlock();
      applyPreferences();
      transcript.say(cmd.toUpperCase() + ".");
    }
  }
}

function fit(follow = screen === "play" && transcript.following()) {
  const width = document.documentElement.clientWidth;
  const height = window.visualViewport?.height ?? window.innerHeight;
  const play = screen === "play";
  // A 320 × 200 logical surface, with HTML in the lower 80 rows during play.
  // Reserve the transcript first on short/zoomed screens.
  const maxScale = play
    ? Math.min(width / 320, height / 180, Math.max(0, height - 192) / 120)
    : Math.min(width / 320, height / 200);
  const scale = (play && height < 416) || maxScale >= 2 ? Math.floor(maxScale) : maxScale;
  const stageWidth = play && scale < 2 ? width : scale * 320;
  const stageHeight = play
    ? Math.min(height, Math.max(450, scale * 200, width < 640 ? height : 0))
    : scale * 200;
  const artHeight = scale * (play ? 120 : 200);
  stage.style.width = stageWidth + "px";
  stage.style.height = stageHeight + "px";
  stage.style.setProperty("--unit", stageWidth / 320 + "px");
  stage.style.setProperty("--image-width", scale * 320 + "px");
  stage.style.setProperty("--image-height", artHeight + "px");
  stage.style.setProperty("--type-cap", (stageHeight - artHeight) / 8.6 + "px");
  if (follow) transcript.align();
}

byId("enter").onclick = box;
byId("start").onclick = intro;
byId("skip").onclick = play;
byId("back").onclick = title;
byId("box-load").onclick = () => void saves.choose();
byId("box-settings").onclick = () => settings();
byId("help").onclick = showHelp;
byId("menu").onclick = pause;

input.addEventListener("compositionstart", () => (composing = true));
input.addEventListener("compositionend", () => (composing = false));
byId("prompt").onsubmit = (e) => {
  e.preventDefault();
  if (!composing) send();
};
input.onkeydown = (e) => {
  if (composing || e.isComposing || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
  if (e.key === "ArrowUp" || e.key === "ArrowDown") {
    e.preventDefault();
    if (cursor === recall.length) draft = input.value;
    cursor = Math.max(0, Math.min(recall.length, cursor + (e.key === "ArrowUp" ? -1 : 1)));
    input.value = recall[cursor] ?? draft;
    input.setSelectionRange(input.value.length, input.value.length);
  }
  if (e.key === "Enter") {
    e.preventDefault();
    if (!e.repeat) send();
  }
};
document.addEventListener("pointerdown", () => audio.unlock());
// Retry on release for browsers that leave Web Audio suspended on keydown.
document.addEventListener("keyup", (e) => {
  if (!e.isComposing && (e.key === "Enter" || e.key === "Escape")) audio.unlock();
});
document.addEventListener(
  "keydown",
  (e) => {
    if (composing || e.isComposing || e.altKey || e.metaKey || e.ctrlKey || e.defaultPrevented) return;
    if (e.key === "Enter" && e.repeat) {
      e.preventDefault();
      return;
    }
    audio.unlock();
    if (panel.open) return;
    // Opening a local file or clicking the artwork can leave focus on the
    // document. Keep Return usable while respecting Tab to Load, Settings or Back.
    if (e.key === "Enter" && (screen === "title" || screen === "box")) {
      const primary = byId(screen === "title" ? "enter" : "start");
      if (e.target instanceof HTMLButtonElement && e.target !== primary) return;
      e.preventDefault();
      primary.click();
      return;
    }
    if (e.key === "Escape") {
      e.preventDefault();
      if (screen === "intro" || screen === "title") play();
      else if (screen === "box") title();
      else if (pending) {
        pending = undefined;
        transcript.say("Cancelled.");
        input.focus();
      } else pause();
    } else if (e.key === "F2" && screen !== "intro") {
      e.preventDefault();
      settings();
    } else if (screen === "box" && e.key.toLowerCase() === "l") {
      e.preventDefault();
      void saves.choose();
    } else if (screen === "play") {
      if (e.key === "PageUp" || e.key === "PageDown") {
        e.preventDefault();
        transcript.page(e.key === "PageUp" ? -1 : 1);
      }
      if (e.key === "F1") {
        e.preventDefault();
        showHelp();
      }
    }
  },
  true,
);
window.addEventListener("resize", () => fit());
window.visualViewport?.addEventListener("resize", () => fit());
reduceMotion.addEventListener("change", applyPreferences);
applyPreferences();
if (ui.titleScene && ui.boxScene) title();
else play();
void cacheDisk();
