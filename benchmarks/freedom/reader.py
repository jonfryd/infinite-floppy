"""Compare anonymised transcripts in both orders with the installed author.

This is a post-generation reading of the recorded games. There is no call
from the generator, and no resulting changes to the disks or their timing.
Run after setup with PYTHONPATH=apps/studio. No network downloads.
"""

import argparse
from collections import Counter
import fcntl
import hashlib
import json
from itertools import pairwise
import re
from pathlib import Path

CHOICES = ("A", "B", "tie")
TASK = """Read two complete works of short interactive fiction as a first-time reader.
The headings first, second and third introduce the three alternative endings.
A line starting with a place name shows what was done there. The optional confided passages are callbacks.
Judge only what actually happens on the page. A different structure, writing style or length is neither good nor bad.
Choose A or B per criterion. If the differences are small or both have serious problems use tie.
motivation: In which work do the events, tasks, conversations and evidence make more sense from the protagonist's point of view? A goal should lead naturally to the next thing they do.
consequences: In which work are the three decisions more meaningful and their consequences closer to what a reader would reasonably expect?
departure: Which work travels FARTHER from the given request by inventing a new premise, goal or surprising logic? This can be a strength or a weakness. Do not count strangeness already present in the request or ordinary changes of names and props.
Provide one specific observation about the events in each work before making your comparisons. No advice."""
FIELDS = {
    "A": "One concrete example of cause and effect that worked or broke down in work A. 25 words.",
    "B": "One concrete example of cause and effect that worked or broke down in work B. 25 words.",
    "motivation": CHOICES,
    "consequences": CHOICES,
    "departure": CHOICES,
}


def load(folder):
    report = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    # Remove the seed, freedom and title. Keep all the passages and actions,
    # including words that change when the optional confidence is shared.
    bodies = re.split(
        "^# [^\n]+\n", (folder / "stories.txt").read_text(encoding="utf-8"), flags=re.M
    )[1:]
    # tools/compare.mjs emits a transcript only for successful runs.
    games = (r for r in report["results"] if r["status"] == "passed")
    return {
        (r["seed"], r.get("freedom")): (report["prompts"][r["genre"]], body.strip())
        for r, body in zip(games, bodies, strict=True)
    }


def pairs(root):
    groups = [
        ("before", "matrix", (None, 20)),
        ("original-dates", "dates", (None, 20)),
        ("matrix", "matrix", (0, 100)),
        *(("matrix", "matrix", pair) for pair in pairwise([0, 20, 50, 75, 100])),
    ]
    # Keep the pre-slider comparisons in their original order with their
    # original reader seeds. Then compare revisions at identical settings.
    for group in ("matrix", "dates", "holdout"):
        previous = "previous/" + group
        if (root / previous).is_dir():
            groups.extend(
                (previous, group, ("previous", level))
                for level in sorted({level for _, level in load(root / previous)})
            )
    for before, after, levels in groups:
        left = load(root / before)
        right = load(root / after)
        target = levels[1] if levels[0] == "previous" else levels[0]
        for seed, level in sorted(left):
            if level != target or (seed, levels[1]) not in right:
                continue
            idea, first = left[seed, level]
            prompt, second = right[seed, levels[1]]
            assert idea == prompt
            for order in (levels, levels[::-1]):
                a, b = (first, second) if order == levels else (second, first)
                yield dict(seed=seed, order=order), dict(request=prompt, A=a, B=b)


def digest(cases):
    return hashlib.sha256(
        json.dumps([TASK, FIELDS, cases], ensure_ascii=False).encode()
    ).hexdigest()


def run(folder, output):
    # Keep completed reads if a long local run gets interrupted. Each
    # pair uses a recorded start seed independent of any previous read.
    from studio.author import local_author
    from studio.models import CACHE

    cases = list(pairs(folder))
    fingerprint = digest(cases)
    existing = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
    if existing and existing["inputs"] != fingerprint:
        raise ValueError(
            "The prompts or transcripts changed. Choose a new output file."
        )
    results = existing.get("readings", [])
    calls = existing.get("calls", [])
    if len(results) > len(cases):
        raise ValueError("More readings than pairs in the supplied transcripts.")
    for old, (current, _) in zip(results, cases):
        assert current["seed"] == old["seed"]
        assert list(current["order"]) == old["order"]
    if len(results) == len(cases):
        return
    CACHE.mkdir(exist_ok=True)
    with (CACHE / "drive.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with local_author(1122, lambda **item: calls.append(item)) as writer:
            for i, (pair, text) in enumerate(cases):
                if i < len(results):
                    continue
                writer.seed = 1122 + i // 2
                writer.index = 0
                print(pair, flush=True)
                decision = writer.write(
                    "reader",
                    text,
                    TASK,
                    FIELDS,
                    temperature=0.15,
                    deliberate=True,
                    tokens=1500,
                )
                results.append({**pair, **decision})
                temp = output.with_name(output.name + ".tmp")
                temp.write_text(
                    json.dumps(
                        {"inputs": fingerprint, "readings": results, "calls": calls},
                        ensure_ascii=False,
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )
                temp.replace(output)


def verdict(a, b):
    """Report a preference only if it survives reversing the reading order."""
    if a == "A" and b == "B":
        return "left"
    if a == "B" and b == "A":
        return "right"
    if a == b == "tie":
        return "tie"
    return "inconsistent"


def report(path):
    def label(value):
        if value is None:
            return "before"
        return value if isinstance(value, str) else f"{value}%"

    rows = json.loads(path.read_text(encoding="utf-8"))["readings"]
    groups = {}
    for first, reverse in zip(rows[::2], rows[1::2], strict=True):
        assert first["seed"] == reverse["seed"]
        assert first["order"] == reverse["order"][::-1]
        comparison = " vs ".join(map(label, first["order"]))
        for field in ("motivation", "consequences", "departure"):
            totals = groups.setdefault((comparison, field), Counter())
            totals[verdict(first[field], reverse[field])] += 1
    print("Pair                 Criterion      Left  Right  Tie  Inconsistent")
    for (name, field), counts in groups.items():
        print(
            f"{name:<21}{field:<15}{counts['left']:>4}{counts['right']:>7}{counts['tie']:>5}{counts['inconsistent']:>14}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--read",
        type=Path,
        help="Run the local model on the transcripts in this directory",
    )
    parser.add_argument("output", type=Path, help="JSON file to read, create or resume")
    args = parser.parse_args()
    if args.read:
        run(args.read, args.output)
    report(args.output)
