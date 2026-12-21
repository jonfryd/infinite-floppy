import { restore, save, view, type Session } from "@floppy/core";
import { game, digest } from "./disk.ts";
import { Slots, type Slot } from "./storage.ts";
import { Panel, byId, type Option } from "./ui.ts";

declare const __PREVIOUS_PACKAGE__: { revision: number; digest: string } | null;

function loadSave(raw: string) {
  return restore(game, digest, raw, __PREVIOUS_PACKAGE__);
}

export class Saves {
  private slots = new Slots(game.gameId);
  private input = byId<HTMLInputElement>("import");
  private warned = false;
  constructor(
    private panel: Panel,
    private session: () => Session,
    private replace: (s: Session) => void,
    private notify: (text: string) => void,
  ) {
    this.input.onchange = () => {
      const file = this.input.files?.[0];
      if (!file) return;
      this.input.value = "";
      const token = this.panel.token;
      if (file.size > 8 * 1024 * 1024) {
        this.notify("This save file is too large.");
        return;
      }
      void file
        .text()
        .then((raw) => {
          if (this.panel.token === token) this.preview("Import", raw);
        })
        .catch(() => this.notify("Couldn't read that save file."));
    };
  }
  private snapshot() {
    return save(game, digest, this.session());
  }
  write(slot: Slot) {
    const raw = this.snapshot();
    void this.slots
      .write(slot, raw)
      .then(() => {
        if (slot === "manual") this.notify("Saved to the manual slot.");
      })
      .catch(() => {
        if (!this.warned || slot === "manual")
          this.notify(
            "Storage unavailable. Use EXPORT to download a save file and IMPORT to restore it.",
          );
        this.warned = true;
      });
  }
  export() {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([this.snapshot()], { type: "application/json" }));
    a.download = game.gameId + "-turn-" + this.session().state.turn + ".json";
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  import() {
    this.input.click();
  }
  private preview(label: string, raw: string) {
    const loaded = loadSave(raw);
    if (!loaded.ok) {
      this.notify(loaded.error + " Current progress kept.");
      return;
    }
    const { state, entries } = loaded.session;
    const v = view(game, state);
    const last = entries.at(-1)?.original;
    const details = [v.ending ?? v.name, "Turn " + state.turn, last ? "› " + last : ""]
      .filter(Boolean)
      .join("   ·   ");
    this.panel.confirm(label + " save", details + "\nReplace current progress with this save?", () =>
      this.replace(loaded.session),
    );
  }
  async choose() {
    const back = () => this.panel.close();
    const actions: Option[] = [
      { label: "Import save", run: () => this.import() },
      { label: "Back", run: back },
    ];
    const token = this.panel.show("Load game", "Reading slots…", actions);
    const choices: Option[] = [];
    let message = "Select a slot to preview it.";
    try {
      for (const slot of ["manual", "auto"] as const) {
        const raw = await this.slots.read(slot);
        const label = slot === "manual" ? "Manual" : "Autosave";
        const loaded = raw ? loadSave(raw) : undefined;
        const description = loaded?.ok
          ? "Turn " + loaded.session.state.turn + " · " + view(game, loaded.session.state).name
          : raw
            ? "Incompatible"
            : "Empty";
        choices.push({
          label: label + "   /   " + description,
          disabled: !raw,
          run: () => {
            if (raw) this.preview(label, raw);
          },
        });
      }
    } catch {
      message = "Storage unavailable. Import a save file instead.";
    }
    if (this.panel.token === token) this.panel.show("Load game", message, [...choices, ...actions]);
  }
}
