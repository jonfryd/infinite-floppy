import type { GameEvent, Session } from "@floppy/core";
import { look, start, view } from "@floppy/core";
import { game } from "./disk.ts";

export function byId<T extends HTMLElement = HTMLElement>(id: string) {
  return document.getElementById(id) as T;
}

type Row = { text: string; style: string };

export class Transcript {
  private log = byId("log");
  private speech = byId("announcement");
  private latest = byId("latest");
  private replyTop?: number;
  private firstLine: HTMLElement | undefined;
  constructor() {
    this.latest.onclick = () => {
      if (this.replyTop === undefined) this.bottom();
      else this.page(1);
      byId("command").focus();
    };
    this.log.onscroll = () => this.updateScroll();
  }
  private updateScroll() {
    if (this.log.scrollTop !== this.replyTop) delete this.replyTop;
    this.latest.textContent = this.replyTop === undefined ? "↓ Latest" : "↓ More";
    this.latest.hidden = this.atEnd();
  }
  private atEnd() {
    return this.log.scrollHeight - this.log.scrollTop - this.log.clientHeight < 3;
  }
  following() {
    return this.atEnd() || this.log.scrollTop === this.replyTop;
  }
  private bottom() {
    this.log.scrollTop = this.log.scrollHeight;
    this.updateScroll();
  }
  align() {
    this.bottom();
    // At high zoom a single reply can take multiple pages.
    if (!this.firstLine) return;
    const hidden = this.log.getBoundingClientRect().top - this.firstLine.getBoundingClientRect().top;
    if (hidden > 2) {
      this.log.scrollTop -= hidden;
      this.replyTop = this.log.scrollTop;
      this.updateScroll();
    }
  }
  page(direction: number) {
    const line = parseFloat(getComputedStyle(this.log).lineHeight);
    const reading = direction > 0 && this.replyTop === this.log.scrollTop;
    this.log.scrollTop += direction * Math.max(line, this.log.clientHeight - line);
    if (reading && !this.atEnd()) this.replyTop = this.log.scrollTop;
    this.updateScroll();
  }
  all() {
    return this.log.innerText;
  }
  private rows(events: readonly GameEvent[], original?: string) {
    const rows: Row[] = original ? [{ style: "command", text: "› " + original }] : [];
    for (const e of events) {
      if (e.kind === "text" || e.kind === "exits") rows.push({ text: e.text, style: e.kind });
      if (e.kind === "ending") {
        rows.push({ style: "credits", text: "◆ " + e.title + "   /   " + e.credits });
        rows.push({ style: "exits", text: "UNDO to reconsider  ·  RESTART for a new game" });
      }
    }
    return rows;
  }
  private append(rows: Row[], reset = false, replyIndex = 0) {
    const previous = this.log.scrollTop;
    // Holding the start of an oversized reply is different from the player
    // scrolling back. Follow their next command only in the former case.
    const follow = reset || this.following();
    const nodes = rows.map(({ text, style }) => {
      const p = document.createElement("p");
      p.textContent = text;
      p.className = style;
      return p;
    });
    if (reset) this.log.replaceChildren(...nodes);
    else this.log.append(...nodes);
    this.firstLine = nodes[replyIndex + (rows[replyIndex]?.style === "command" ? 1 : 0)];
    if (follow) this.align();
    else {
      this.log.scrollTop = previous;
      this.updateScroll();
    }
  }
  story(events: readonly GameEvent[], original?: string) {
    const rows = this.rows(events, original);
    this.append(rows);
    this.speech.textContent = rows
      .filter((r) => r.style !== "command")
      .map((r) => r.text)
      .join(" ");
  }
  say(text: string, original?: string) {
    this.story([{ kind: "text", text }], original);
  }
  redraw(session: Session, notice?: string) {
    const first = this.rows(look(view(game, start(game, session.state.seed))));
    const groups = [first, ...session.entries.map((e) => this.rows(e.events, e.original))];
    const rows = groups.flat();
    const replyIndex = rows.length - groups.at(-1)!.length;
    if (notice) rows.push({ text: notice, style: "exits" });
    this.append(rows, true, replyIndex);
    this.speech.textContent =
      (notice ? notice + " " : "") +
      view(game, session.state).name +
      ". " +
      rows
        .slice(-3)
        .map((r) => r.text)
        .join(" ");
  }
}

export type Option = {
  label: string;
  run: () => void;
  key?: string;
  pressed?: boolean;
  disabled?: boolean;
};

export class Panel {
  private dialog = byId<HTMLDialogElement>("panel");
  private onCancel = () => this.close();
  private serial = 0;
  get open() {
    return this.dialog.open;
  }
  get token() {
    return this.serial;
  }
  constructor() {
    this.dialog.oncancel = (e) => {
      e.preventDefault();
      this.onCancel();
    };
    this.dialog.onkeydown = (e) => {
      if (e.isComposing || e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "Escape") {
        e.preventDefault();
        this.onCancel();
        return;
      }
      const guide = this.dialog.querySelector<HTMLElement>("#content:has(.guide)");
      if (guide && guide.scrollHeight > guide.clientHeight) {
        const page = guide.clientHeight * 0.85;
        const line = parseFloat(getComputedStyle(guide).lineHeight);
        const delta = new Map([
          ["ArrowDown", line],
          ["ArrowUp", -line],
          ["PageDown", page],
          ["PageUp", -page],
          ["Home", -guide.scrollHeight],
          ["End", guide.scrollHeight],
        ]).get(e.key);
        if (delta !== undefined) {
          e.preventDefault();
          guide.scrollTop += delta;
          return;
        }
      }
      const buttons = [...this.dialog.querySelectorAll<HTMLButtonElement>("button:not(:disabled)")];
      const vertical = e.key === "ArrowUp" || e.key === "ArrowDown";
      if (vertical || e.key === "ArrowLeft" || e.key === "ArrowRight") {
        const current = document.activeElement;
        if (!(current instanceof HTMLButtonElement)) return;
        e.preventDefault();
        // Follow the rendered grid so disabled slots and responsive layouts
        // don't shift columns. In a single row or column both axes work.
        const axis = vertical ? "offsetLeft" : "offsetTop";
        const line = buttons.filter((button) => button[axis] === current[axis]);
        const choices = line.length > 1 ? line : buttons;
        const step = e.key === "ArrowUp" || e.key === "ArrowLeft" ? -1 : 1;
        choices[(choices.indexOf(current) + step + choices.length) % choices.length]?.focus();
      } else if (!e.repeat && e.key.length === 1) {
        const match = buttons.find((b) => b.dataset.key === e.key.toLowerCase());
        if (match) {
          e.preventDefault();
          match.click();
        }
      }
    };
  }
  close() {
    this.serial++;
    this.dialog.close();
    if (byId("stage").dataset.screen === "play") byId("command").focus({ preventScroll: true });
  }
  note(text: string) {
    byId("notice").textContent = text;
  }
  show(
    title: string,
    text: string | HTMLElement,
    options: Option[],
    cancel = () => this.close(),
    focus = 0,
  ) {
    this.serial++;
    this.onCancel = cancel;
    byId("heading").textContent = title;
    const body = byId("content");
    body.replaceChildren(text);
    body.scrollTop = 0;
    const buttons = options.map((o) => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = o.label;
      button.onclick = o.run;
      if (o.key) button.dataset.key = o.key;
      if (o.disabled) button.disabled = true;
      if (o.pressed !== undefined) button.setAttribute("aria-pressed", String(o.pressed));
      return button;
    });
    byId("options").replaceChildren(...buttons);
    this.note("");
    if (!this.open) this.dialog.showModal();
    body.tabIndex = body.scrollHeight > body.clientHeight ? 0 : -1;
    this.dialog.scrollTop = 0;
    (buttons[focus]?.disabled ? buttons.find((b) => !b.disabled) : buttons[focus])?.focus();
    return this.serial;
  }
  confirm(title: string, message: string, run: () => void, cancel = () => this.close()) {
    this.show(
      title,
      message,
      [
        {
          label: "Confirm (Y)",
          key: "y",
          run: () => {
            this.close();
            run();
          },
        },
        { label: "Cancel (Esc)", key: "n", run: cancel },
      ],
      cancel,
    );
  }
}
