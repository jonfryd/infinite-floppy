const el = (id) => document.getElementById(id);
const show = (name) => {
  for (const id of ["compose", "working", "shelf", "result", "failed"]) el(id).hidden = name !== id;
  for (const [tab, page] of [
    ["library", "shelf"],
    ["new", active ? "working" : "compose"],
  ]) {
    el(tab).setAttribute("aria-pressed", String(name === page));
  }
  el("tab").textContent = active ? "Writing disk" : "New disk";
  el("error").hidden = true;
};
let examples = {};
let active = null;
let poll = 0;
const clock = (n) => Math.floor(n / 60) + ":" + String(Math.floor(n % 60)).padStart(2, "0");
const announce = (message) => {
  el("error").hidden = false;
  el("error").textContent = message;
};
async function request(path, body) {
  const res = await fetch(
    path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await res.json();
  if (!res.ok)
    throw new Error(typeof data.detail === "string" ? data.detail : "Check the prompt and try again.");
  return data;
}

const freedom = el("freedom");
function describeFreedom() {
  const amount = freedom.valueAsNumber;
  const help =
    amount === 0
      ? "Follow your brief closely, however strange it is."
      : amount < 35
        ? "Stay close to your idea with a few surprises."
        : amount < 65
          ? "Let a new twist change how the story unfolds."
          : amount < 85
            ? "Bend the genre and take the story somewhere unexpected."
            : "Reinvent the world and the goal within your rules.";
  el("amount").textContent = amount + "%";
  el("latitude").textContent = help;
  freedom.style.setProperty("--level", amount + "%");
  freedom.setAttribute("aria-valuetext", amount + "% creative freedom. " + help);
}
freedom.oninput = describeFreedom;
describeFreedom();

function writing(data) {
  if (Number.isInteger(data.freedom) && freedom.valueAsNumber !== data.freedom) {
    freedom.value = data.freedom;
    describeFreedom();
  }
  el("setting").textContent = "Creative freedom · " + freedom.value + "%";
  if (data.prompt !== el("prompt").value) {
    el("prompt").value = data.prompt;
    count();
  }
  el("elapsed").textContent = clock(data.elapsed_seconds);
  el("writing").textContent = data.title || "Writing disk";
  if (el("premise").textContent !== data.prompt) el("premise").textContent = data.prompt;
  const preview = data.preview;
  el("premise").hidden = !!preview;
  el("preview").hidden = !preview;
  if (preview) {
    if (el("excerpt").textContent !== preview.line) {
      el("place").textContent = preview.place;
      el("excerpt").textContent = preview.line;
    }
    const frame = el("frame");
    frame.hidden = !preview.image;
    if (preview.image && frame.dataset.job !== data.id) {
      frame.dataset.job = data.id;
      frame.src = "data:image/png;base64," + preview.image;
    }
  }
  el("progress").value = data.progress;
  el("tokens").textContent = data.output_tokens
    ? data.output_tokens.toLocaleString("en") + " tokens written"
    : "On this computer";
  const stage =
    data.stage + (data.stage === "Illustrating the disk" ? " " + data.image + "/" + data.images : "");
  if (stage !== el("phase").textContent) el("phase").textContent = stage;
}

function ready(data, genre = data.genre) {
  const folder = "/disks/" + data.id + "/";
  el("title").textContent = data.title;
  el("cover").src = folder + "cover.png";
  el("genre").textContent = genre;
  el("summary").textContent = data.rooms + " rooms · " + data.endings + " endings";
  el("time").textContent =
    "Written in " +
    clock(data.elapsed_seconds) +
    (Number.isInteger(data.freedom) ? " · " + data.freedom + "% freedom" : "");
  const cost = data.cost;
  el("price").textContent =
    "No API charges. " +
    (cost.gpu_wh === null
      ? "GPU energy was unavailable."
      : "GPU used " +
        cost.gpu_wh.toFixed(2) +
        " Wh, about $" +
        cost.estimated_gpu_usd.toFixed(5) +
        " at $" +
        cost.usd_per_kwh.toFixed(2) +
        "/kWh.");
  el("play").href = folder + "play.html";
  el("package").href = folder + "package.zip";
  el("download").href = el("play").href + "?download=true";
  el("receipt").href = "/api/jobs/" + data.id;
  show("result");
  el("play").focus();
}

async function watch(id) {
  clearTimeout(poll);
  if (active !== id) return;
  try {
    const data = await request("/api/jobs/" + id);
    if (active !== id) return;
    if (data.status === "running") {
      el("error").hidden = true;
      writing(data);
      poll = setTimeout(() => watch(id), 500);
      return;
    }
    const onDrive = !el("working").hidden;
    active = null;
    el("cancel").disabled = false;
    if (!onDrive) {
      el("tab").textContent = "New disk";
      if (data.status === "ready") announce(data.title + " is ready in the disk box.");
      else if (data.status !== "cancelled") announce(data.error || data.stage);
    } else if (data.status === "ready") {
      ready(data);
    } else if (data.status === "cancelled") {
      compose();
    } else {
      el("reason").textContent = data.stage;
      el("problem").textContent =
        data.error || "The drive stopped after five minutes. Your prompt is saved here.";
      show("failed");
      el("retry").focus();
    }
    await refresh(false).catch((e) => announce(e.message));
  } catch {
    announce("Connection lost. Reconnecting to the drive…");
    poll = setTimeout(() => watch(id), 2000);
  }
}

async function refresh(resume = true) {
  const data = await request("/api/studio");
  examples = data.examples;
  el("submit").disabled = !data.installed;
  el("status").textContent = data.installed
    ? "Local generation · Offline play"
    : "Install models to start writing";
  el("count").textContent = "(" + data.disks.length + ")";
  el("empty").hidden = data.disks.length !== 0;
  const titles = new Map();
  for (const disk of data.disks) {
    const title = disk.title.toLowerCase();
    titles.set(title, (titles.get(title) || 0) + 1);
  }
  el("list").replaceChildren(
    ...data.disks.map((disk) => {
      const button = document.createElement("button");
      button.dataset.id = disk.id;
      const jacket = document.createElement("span");
      jacket.className = "jacket";
      const picture = document.createElement("img");
      picture.loading = "lazy";
      picture.src = "/disks/" + disk.id + "/cover.png";
      picture.alt = "";
      jacket.append(picture);
      const name = document.createElement("span");
      name.textContent = disk.title;
      const title = disk.title.toLowerCase();
      const label = document.createElement("small");
      label.textContent = disk.genre;
      if (Number.isInteger(disk.freedom)) label.append(" · " + disk.freedom + "% freedom");
      if (disk.sample) label.append(" · Sample");
      else if (titles.get(title) > 1)
        label.append(
          " · " +
            new Date(disk.created).toLocaleString(undefined, {
              dateStyle: "medium",
              timeStyle: "short",
            }),
        );
      name.append(label);
      button.append(jacket, name);
      button.onclick = async () => {
        try {
          ready(await request("/api/jobs/" + disk.id), disk.genre);
        } catch (e) {
          announce(e.message);
        }
      };
      return button;
    }),
  );
  if (data.active && resume) {
    active = data.active;
    show("working");
    await watch(active);
  } else if (resume && !data.installed && data.disks.length && !el("compose").hidden) {
    show("shelf");
  }
}

function count() {
  const prompt = el("prompt").value;
  el("counter").textContent = prompt.length + " / 1000";
  for (const button of document.querySelectorAll("[data-genre]")) {
    button.setAttribute("aria-pressed", String(examples[button.dataset.genre] === prompt));
  }
}

function compose() {
  show(active ? "working" : "compose");
  if (!active) el("prompt").focus();
}
el("new").onclick = compose;
el("retry").onclick = compose;
el("library").onclick = () => {
  show("shelf");
  refresh(false).catch((e) => announce(e.message));
};
el("prompt").oninput = count;
for (const button of document.querySelectorAll("[data-genre]")) {
  button.onclick = () => {
    const prompt = el("prompt");
    prompt.value = examples[button.dataset.genre] ?? prompt.value;
    prompt.focus();
    prompt.setSelectionRange(0, 0);
    prompt.scrollTop = 0;
    count();
  };
}
el("compose").onkeydown = (event) => {
  if (
    (event.ctrlKey || event.metaKey) &&
    event.key === "Enter" &&
    !event.isComposing &&
    !el("submit").disabled
  ) {
    event.preventDefault();
    el("compose").requestSubmit();
  }
};
el("compose").onsubmit = async (event) => {
  event.preventDefault();
  if (active || el("submit").disabled) return;
  const prompt = el("prompt").value.trim();
  if (prompt.length < 3) return announce("Give the story a few more letters.");
  el("submit").disabled = true;
  try {
    const data = await request("/api/jobs", { prompt, freedom: freedom.valueAsNumber });
    active = data.id;
    writing(data);
    show("working");
    watch(active);
  } catch (e) {
    announce(e.message);
    await refresh();
  } finally {
    el("submit").disabled = false;
  }
};
el("cancel").onclick = async () => {
  el("cancel").disabled = true;
  try {
    await request("/api/jobs/" + active + "/cancel", {});
  } catch (e) {
    el("cancel").disabled = false;
    announce(e.message);
  }
};
refresh().catch((e) => announce(e.message));
window.addEventListener("pageshow", (e) => {
  if (e.persisted) refresh().catch((err) => announce(err.message));
});
