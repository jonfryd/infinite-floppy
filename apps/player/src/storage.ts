export type Slot = "manual" | "auto";
export type Preferences = {
  music: boolean;
  sound: boolean;
  crt: boolean;
  system: boolean;
  still: boolean;
};
const prefKey = "infinite-floppy.preferences.v1";

export function preferences(): Preferences {
  const prefs: Preferences = { music: true, sound: true, crt: false, system: false, still: false };
  try {
    const data = JSON.parse(localStorage.getItem(prefKey) ?? "{}") as Partial<Preferences>;
    for (const key of Object.keys(prefs) as (keyof Preferences)[])
      if (typeof data[key] === "boolean") prefs[key] = data[key];
  } catch {
    /* Private browsing can disable localStorage. */
  }
  return prefs;
}
export function remember(prefs: Preferences) {
  try {
    localStorage.setItem(prefKey, JSON.stringify(prefs));
  } catch {
    /* Session preferences still apply. */
  }
}

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open("infinite-floppy", 1);
    req.onupgradeneeded = () => req.result.createObjectStore("saves");
    req.onblocked = req.onerror = () => reject(new Error("Cannot open saves"));
    req.onsuccess = () => resolve(req.result);
  });
}

export class Slots {
  private database?: Promise<IDBDatabase>;
  private tail: Promise<unknown> = Promise.resolve();
  constructor(private id: string) {}
  private async access(slot: Slot, data?: string) {
    const db = await (this.database ??= open());
    return new Promise<string | undefined>((resolve, reject) => {
      const tx = db.transaction("saves", data === undefined ? "readonly" : "readwrite");
      const store = tx.objectStore("saves");
      const key = this.id + ":" + slot;
      const request = data === undefined ? store.get(key) : store.put(data, key);
      tx.oncomplete = () =>
        resolve(data === undefined ? (request.result as string | undefined) : undefined);
      tx.onabort = tx.onerror = () => reject(new Error("Could not access save slot."));
    });
  }
  // Serialize reads as well, so an immediate LOAD after SAVE sees the commit.
  private queue(slot: Slot, data?: string) {
    const task = this.tail.then(() => this.access(slot, data));
    this.tail = task.catch(() => {});
    return task;
  }
  read(slot: Slot) {
    return this.queue(slot);
  }
  write(slot: Slot, raw: string) {
    return this.queue(slot, raw);
  }
}
