"""Measure repetition across completed Studio disks without loading the models.

Inspect indexed pixels, notes and the actual exits and commands in game.json.
The output contains game IDs and counts. Run from the repository root.
"""

import argparse
import hashlib
import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from PIL import Image

SHELL = {"title", "drive", "inserted", "box"}
TRACKS = ("title", "walk", "tension", "resolution")


def index(batches):
    if not batches:
        for genre in ("romance", "fantasy", "christmas"):
            yield Path("benchmarks/showcase") / genre
        return
    for root in batches:
        batch = json.loads((root / "results.json").read_text(encoding="utf-8"))
        for row in batch["results"]:
            if row["status"] != "passed":
                continue
            if not re.fullmatch(r"[a-f0-9]{32}", row["id"]):
                raise ValueError(f"{root} has an invalid disk ID")
            yield root / "disks" / row["id"]


def opening_hook(assets):
    """Compare Studio's first four title notes across keys, tempi and voices."""
    jingle = assets["sounds"]["insert"]["notes"]
    lead = next(n["voice"] for n in jingle if n["voice"].startswith("pulse"))
    title = assets["scores"]["title"]
    notes = sorted(
        (n for n in title["notes"] if n["voice"] == lead), key=lambda n: n["start"]
    )[:4]
    pitches = tuple(n["pitch"] - notes[0]["pitch"] for n in notes)
    beats = tuple(Fraction(n["start"], title["stepsPerBeat"]) for n in notes)
    return pitches, beats


def measure(disks):
    with Image.open("games/neptune/assets/title.png") as original:
        palette = original.getpalette()
    maps = Counter()
    devices = Counter()
    interactions = Counter()
    tracks = {name: set() for name in TRACKS}
    albums = set()
    hooks = set()
    scenes = set()
    colours = []
    ids = []
    for folder in disks:
        game = json.loads((folder / "game.json").read_text(encoding="utf-8"))
        ids.append(game["gameId"])
        # M3 uses stable role IDs even when room and object names change.
        layout = tuple(
            sorted(
                (key, direction, link["target"])
                for key, room in game["rooms"].items()
                for direction, link in room["exits"].items()
            )
        )
        maps[layout] += 1
        devices[
            tuple(
                game["verbs"][verb]["phrases"][0]
                for verb in ("perform_one", "perform_two")
            )
        ] += 1
        (shared,) = (rule for rule in game["rules"] if rule["id"] == "shared")
        verb = shared["trigger"]["verb"]
        interactions[
            game["verbs"][verb]["phrases"][0] if verb == "participate" else verb
        ] += 1
        # Compare actual score data, including tempo and loop points.
        album = []
        for key in TRACKS:
            score = game["assets"]["scores"][key]
            fingerprint = hashlib.sha256(
                json.dumps(score, sort_keys=True).encode()
            ).digest()
            tracks[key].add(fingerprint)
            album.append(fingerprint)
        albums.add(tuple(album))
        hooks.add(opening_hook(game["assets"]))
        for key, scene in game["assets"]["scenes"].items():
            if key in SHELL:
                continue
            if not re.fullmatch(r"assets/[a-z_]+\.png", scene["file"]):
                raise ValueError(f"{folder} has an invalid scene name")
            with Image.open(folder / scene["file"]) as image:
                if (
                    image.mode != "P"
                    or image.size != (320, 120)
                    or image.getpalette() != palette
                ):
                    raise ValueError(
                        f"{folder}/{key} does not match the Neptune format"
                    )
                colours.append(len(image.getcolors()))
                scenes.add(hashlib.sha256(image.tobytes()).digest())
    if not ids:
        raise ValueError("Supply at least one successful game")
    return {
        "games": sorted(ids),
        "scenes_excluding_shell": len(colours),
        "distinct_scene_pixels": len(scenes),
        "colours_used": [min(colours), max(colours)],
        "distinct_soundtracks": len(albums),
        "distinct_title_hooks": len(hooks),
        "distinct_hook_rhythms": len({beats for _, beats in hooks}),
        "distinct_hook_pitch_patterns": len({pitches for pitches, _ in hooks}),
        "distinct_tracks": {k: len(v) for k, v in tracks.items()},
        "disks_per_layout": sorted(maps.values(), reverse=True),
        "disks_per_action_pair": sorted(devices.values(), reverse=True),
        "encounters": dict(sorted(interactions.items())),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "batches",
        nargs="*",
        type=Path,
        help="Local benchmark directories. Defaults to the showcase.",
    )
    args = parser.parse_args()
    print(json.dumps(measure(index(args.batches)), indent=2))
