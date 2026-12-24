"""A single attempt runs in an isolated process group managed by the studio."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .author import local_author
from .compiler import Book
from .freedom import DEFAULT_FREEDOM
from .models import MODELS, ROOT, HASHES, SERVER
from .music import soundtrack
from .scenes import write_disk


def report(**event):
    print(json.dumps(event), flush=True)


def compose(draft, seed):
    plan = draft["plan"]
    identity = (plan["brief"], plan["title"], draft["one"]["opening"])
    return soundtrack(plan["music"], seed, identity)


def publish(folder: Path, draft, seed, artist, notify=report):
    from .art import illustrate

    scenes = illustrate(draft, folder / "assets", artist, seed, notify)
    notify(stage="Composing the score", progress=90)
    assets = compose(draft, seed)
    assets["sprites"] = {}
    assets["scenes"] = scenes
    disk = Book(draft, seed).assemble(assets)
    (folder / "game.json").write_text(
        json.dumps(disk, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    notify(stage="Testing every route", progress=92)
    result = subprocess.run(
        ["node", "--import", "tsx", "packages/verify/src/publish.ts", str(folder)],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    proof = json.loads(result.stdout)
    notify(stage="Packing the offline player", progress=97, states=proof["nonterminal"])
    subprocess.run(
        ["node", "tools/playtest.mjs", "--disk", str(folder)],
        cwd=ROOT,
        check=True,
        stdout=sys.stderr,
    )


def import_illustrator():
    # Keep the CLI and the CPU-only test suite independent of the ML stack.
    from .illustrator import Illustrator

    return Illustrator


def main():
    job = json.load(sys.stdin)
    folder = Path(sys.argv[1]).resolve()
    seed = job["seed"]
    report(stage="Loading the local author", progress=2)
    if not SERVER.is_file() or any(not (MODELS / name).is_file() for name in HASHES):
        raise RuntimeError("Run the studio setup to install the local models.")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    # Import the Python libraries during writing. Loading weights or touching
    # CUDA here would compete with the author for the same 16 GiB device.
    with (
        ThreadPoolExecutor(max_workers=1) as imports,
        local_author(seed, report) as author,
    ):
        illustrator = imports.submit(import_illustrator)
        report(stage="Designing the story", progress=7)
        draft = write_disk(
            author, job["prompt"], seed, job.get("freedom", DEFAULT_FREEDOM)
        )
        (folder.parent / "story.json").write_text(
            json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # The author has released the GPU. Only now construct the pipeline.
    report(stage="Loading the illustrator", progress=63)
    Illustrator = illustrator.result()
    publish(folder, draft, seed, Illustrator())


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as error:
        report(error=str(error)[:300])
        raise
