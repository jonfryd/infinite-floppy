import Ajv2020, { type ErrorObject } from "ajv/dist/2020.js";
import { parseTree, type Node, type ParseError, printParseErrorCode } from "jsonc-parser";
import schema from "./game.schema.json" with { type: "json" };
import type { Game, Rule } from "./game.generated.ts";
import { checkReferences } from "./references.ts";

export type * from "./game.generated.ts";
export type Diagnostic = { path: string; code: string; message: string };
export type Diagnostics = { ok: false; errors: Diagnostic[] };
export type CompiledGame = Readonly<Game> & {
  readonly roomRules: Readonly<Record<string, readonly Rule[]>>;
};
export type Compilation = { ok: true; game: CompiledGame } | Diagnostics;

// The standard schema uses tagged oneOfs. Ask Ajv to select the branch by op
// so e.g. an invalid addStat is diagnosed only as addStat.
const byOp = { type: "object", discriminator: { propertyName: "op" } };
const validate = new Ajv2020({
  allErrors: true,
  ownProperties: true,
  discriminator: true,
}).compile<Game>({
  ...schema,
  $defs: {
    ...schema.$defs,
    Effect: { ...schema.$defs.Effect, ...byOp },
    Condition: { ...schema.$defs.Condition, ...byOp },
  },
});
const maxBytes = 1_048_576;
const tooLarge: Diagnostic = {
  path: "$",
  code: "TOO_LARGE",
  message: "Limit game.json to 1 MiB of UTF-8.",
};

function child(path: string, key: string) {
  return /^[a-zA-Z_][\w]*$/.test(key) ? path + "." + key : path + "[" + JSON.stringify(key) + "]";
}

function duplicates(node: Node, path: string, errors: Diagnostic[]) {
  const keys = new Set<string>();
  for (const [i, entry] of (node.children ?? []).entries()) {
    if (node.type === "array") duplicates(entry, path + "[" + i + "]", errors);
    else if (node.type === "object") {
      const [key, value] = entry.children!;
      const name = key!.value as string;
      const location = child(path, name);
      if (keys.has(name))
        errors.push({ path: location, code: "DUPLICATE_KEY", message: "Use this key only once." });
      keys.add(name);
      duplicates(value!, location, errors);
    }
  }
}

/** Use the raw text boundary for packages and saves. JSON.parse alone discards duplicate keys. */
export function readJSON(raw: string, byteLimit = maxBytes): { ok: true; value: unknown } | Diagnostics {
  if (new TextEncoder().encode(raw).length > byteLimit)
    return {
      ok: false,
      errors: [
        byteLimit === maxBytes ? tooLarge : { ...tooLarge, message: "File exceeds the import limit." },
      ],
    };
  const errors: Diagnostic[] = [];
  try {
    const syntax: ParseError[] = [];
    const tree = parseTree(raw, syntax, { disallowComments: true, allowTrailingComma: false });
    if (syntax.length || !tree) {
      for (const e of syntax)
        errors.push({
          path: "$",
          code: "INVALID_JSON",
          message: printParseErrorCode(e.error) + " at offset " + e.offset,
        });
    } else duplicates(tree, "$", errors);
    if (errors.length) return { ok: false, errors };
    return { ok: true, value: JSON.parse(raw) as unknown };
  } catch {
    return {
      ok: false,
      errors: [{ path: "$", code: "INVALID_JSON", message: "Check JSON syntax and nesting depth." }],
    };
  }
}

function structural(error: ErrorObject): Diagnostic {
  let path = error.instancePath
    .split("/")
    .slice(1)
    .reduce(
      (s, part) =>
        /^\d+$/.test(part)
          ? s + "[" + part + "]"
          : child(s, part.replace(/~1/g, "/").replace(/~0/g, "~")),
      "$",
    );
  if (error.keyword === "discriminator") {
    const kind = /\.effects\[\d+\]$/.test(path) ? "Effect" : "Condition";
    return {
      path: path + ".op",
      code: "UNKNOWN_" + kind.toUpperCase(),
      message: "Choose an op defined by " + kind + " in game.schema.json.",
    };
  }
  const extra = error.params.additionalProperty ?? error.params.missingProperty ?? error.propertyName;
  if (extra !== undefined) path = child(path, extra);
  if (path === "$.formatVersion") return { path, code: "FORMAT", message: 'Use formatVersion "0.1".' };
  if (path === "$.revision")
    return { path, code: "REVISION", message: "Use a positive integer content revision." };
  if (error.keyword === "pattern" && (path.endsWith(".file") || path.startsWith("$.assets.sprites.")))
    return {
      path,
      code: "UNSAFE_PATH",
      message: "Use a relative package PNG path without URL, traversal or absolute components.",
    };
  return {
    path,
    code: error.keyword === "additionalProperties" ? "UNKNOWN_KEY" : "SCHEMA",
    message: error.message ?? "Correct this record to match game.schema.json.",
  };
}

function freeze<T>(value: T): T {
  if (value && typeof value === "object" && !Object.isFrozen(value)) {
    for (const child of Object.values(value)) freeze(child);
    Object.freeze(value);
  }
  return value;
}

function assemble(data: unknown, files?: ReadonlySet<string>): Compilation {
  if (!validate(data))
    return {
      ok: false,
      errors: validate.errors!.filter((e) => e.keyword !== "propertyNames").map(structural),
    };
  const errors = checkReferences(data, files);
  if (errors.length) return { ok: false, errors };
  const roomRules = Object.fromEntries(
    Object.keys(data.rooms).map((room) => [room, data.rules.filter((r) => r.room === room)]),
  );
  return { ok: true, game: freeze({ ...data, roomRules }) };
}

// JSON.stringify invokes getters and toJSON before its replacer sees a value.
// Inspect data properties first for the programmatic (already parsed) API.
function invalidData(value: unknown, path: string, parents: Set<object>): string | undefined {
  if (value === null || typeof value === "boolean" || typeof value === "string") return;
  if (typeof value !== "object") return Number.isFinite(value) ? undefined : path;
  const array = Array.isArray(value);
  const proto = Object.getPrototypeOf(value);
  if (parents.has(value) || (array ? proto !== Array.prototype : proto && proto !== Object.prototype))
    return path;
  parents.add(value);
  let length = 0;
  for (const key of Reflect.ownKeys(value)) {
    if (array && key === "length") continue;
    if (typeof key !== "string") return path;
    const location = array ? path + "[" + key + "]" : child(path, key);
    if (array && String(length++) !== key) return location;
    const descriptor = Object.getOwnPropertyDescriptor(value, key)!;
    if (!descriptor.enumerable || !("value" in descriptor)) return location;
    const invalid = invalidData(descriptor.value, location, parents);
    if (invalid) return invalid;
  }
  parents.delete(value);
  return array && length !== value.length ? path : undefined;
}

export function compile(input: unknown, files?: ReadonlySet<string>): Compilation {
  if (typeof input === "string") {
    const parsed = readJSON(input);
    return parsed.ok ? assemble(parsed.value, files) : parsed;
  }
  try {
    // Programmatic callers get the same data-only boundary and a detached, immutable package.
    const path = invalidData(input, "$", new Set());
    if (path)
      return { ok: false, errors: [{ path, code: "INVALID_DATA", message: "Supply JSON data only." }] };
    const raw = JSON.stringify(input);
    if (new TextEncoder().encode(raw).length > maxBytes) return { ok: false, errors: [tooLarge] };
    return assemble(JSON.parse(raw), files);
  } catch {
    return {
      ok: false,
      errors: [{ path: "$", code: "INVALID_DATA", message: "Supply JSON data only." }],
    };
  }
}
