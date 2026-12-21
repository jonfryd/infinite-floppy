"""Audit the recorded benchmark and the link to the playable samples, without a GPU."""

import hashlib
import json
import subprocess
import sys
from collections import Counter

import pytest

from studio.models import ROOT

DATA = ROOT / "benchmarks"


def reports(folder="runs"):
    for path in sorted((DATA / folder).glob("*.json")):
        yield json.loads(path.read_text(encoding="utf-8"))


def checked_attempts(batches):
    rows = []
    revisions = set()
    for report in batches:
        assert not report["dirty"]
        revisions.add(report["commit"])
        for entry, result in zip(report["schedule"], report["results"], strict=True):
            assert entry == {"genre": result["genre"], "seed": result["seed"]}
            assert report["prompts"][result["genre"]]
            assert result["status"] == "passed"
            ready = result["result_seconds"]
            assert 0 < result["elapsed_seconds"] <= ready
            assert (
                0
                < result["preview_seconds"]
                <= ready
                <= result["playable_seconds"]
                <= 300
            )
            assert result["rooms"] == 9 and result["endings"] == 3
            assert (
                result["routes_tested"]
                == result["variants"]
                == len(result["turns"])
                == 6
            )
            assert min(result["turns"].values()) >= 28
            price = result["cost"]
            assert price["api_usd"] == 0 and price["gpu_wh"] > 0
            # The counter delta and USD amount were rounded independently.
            expected = price["gpu_wh"] * price["usd_per_kwh"] / 1000
            assert price["estimated_gpu_usd"] == pytest.approx(expected, abs=1e-7)
            rows.append(result)
    assert len(revisions) == 1
    for field in ("id", "game_id", "game_sha256", "seed"):
        assert len({row[field] for row in rows}) == len(rows)
    return rows


def test_measured_schedule_and_cost_per_attempt():
    rows = checked_attempts(reports())
    assert len(rows) == 30
    genres = Counter(row["genre"] for row in rows)
    extras = json.loads((DATA / "custom.json").read_text(encoding="utf-8"))
    assert genres == Counter(romance=8, fantasy=8, christmas=8) + Counter(extras.keys())


@pytest.mark.parametrize("genre", ["romance", "fantasy", "christmas"])
def test_showcase_is_the_measured_adventure(genre):
    source = DATA / "showcase" / genre
    receipt = json.loads((source / "receipt.json").read_text(encoding="utf-8"))
    [(row, prompt)] = [
        (result, report["prompts"][result["genre"]])
        for report in reports()
        for result in report["results"]
        if result["id"] == receipt["id"]
    ]
    assert row["genre"] == genre
    assert receipt["prompt"] == prompt and receipt["status"] == "ready"
    assert (
        hashlib.sha256((source / "game.json").read_bytes()).hexdigest()
        == row["game_sha256"]
    )
    for field in (
        "seed",
        "game_id",
        "title",
        "turns",
        "cost",
        "elapsed_seconds",
        "size",
        "model",
        "illustrator",
        "selector",
        "input_tokens",
        "output_tokens",
        "stages",
    ):
        assert row[field] == receipt[field]
    assert (
        sum(bool(call.get("rejected")) for call in receipt["calls"]) == row["retries"]
    )


def test_all_generated_disks_have_browser_and_content_measurements():
    by_id = {r["id"]: r for report in reports() for r in report["results"]}
    check_browser_reports(by_id, DATA / "layout.json", DATA / "comparison.json")


def check_browser_reports(by_id, layouts, comparison):
    check = json.loads(layouts.read_text(encoding="utf-8"))
    engines = {"chromium", "firefox", "webkit"}
    assert check["viewports"] == [[1440, 900], [1280, 720], [1024, 768], [1920, 1080]]
    assert len(check["results"]) == len(by_id) * len(engines)
    assert {(q["id"], q["engine"]) for q in check["results"]} == {
        (key, engine) for key in by_id for engine in engines
    }
    for q in check["results"]:
        row = by_id[q["id"]]
        for k in ("seed", "routes_tested", "puzzle"):
            assert q[k] == row[k]
        assert q["layouts"] == (1 + row["routes_tested"]) * len(check["viewports"])
        assert not q["issues"]
    control, *profiles = json.loads(comparison.read_text(encoding="utf-8"))
    assert control["game"] == "neptune"
    assert len(profiles) == len(by_id)
    by_game = {q["game"]: q for q in profiles}
    for row in by_id.values():
        q = by_game[row["game_id"]]
        assert q["title"] == row["title"]
        assert q["rooms"] == row["rooms"] and q["endings"] == row["endings"]
        assert q["scores"] == 4 and q["scenes"] == 19
        assert q["commands"] == [min(row["turns"].values()), max(row["turns"].values())]
        assert q["actions"][0] > 0 and q["words"][0] > 0


def test_playback_report_has_100_samples_for_each_browser_and_disk():
    playback = json.loads((DATA / "playback.json").read_text(encoding="utf-8"))
    assert len(playback) == 12
    assert {(q["genre"], q["summary"]["engine"]) for q in playback} == {
        (disk, engine)
        for disk in ("neptune", "romance", "fantasy", "christmas")
        for engine in ("chromium", "firefox", "webkit")
    }
    for q in playback:
        assert len(q["samples"]) == 100
        assert min(q["samples"]) > 0
        assert q["summary"]["p95"] == sorted(q["samples"])[94] < 100


@pytest.mark.parametrize("seed", [31714, 31800])
def test_followup_changes_the_game_without_replacing_the_measurement(seed):
    [(old, prompt)] = [
        (r, report["prompts"][r["genre"]])
        for report in reports("development/edition")
        for r in report["results"]
        if r["seed"] == seed
    ]
    recheck = json.loads(
        (DATA / "witness" / f"{seed}.json").read_text(encoding="utf-8")
    )
    [row] = recheck["results"]
    assert not recheck["dirty"] and row["status"] == "passed"
    assert recheck["prompts"][row["genre"]] == prompt
    for field in (
        "seed",
        "genre",
        "title",
        "turns",
        "rooms",
        "model",
        "puzzle",
        "routes_tested",
    ):
        assert old[field] == row[field]
    assert row["id"] != old["id"] and row["game_sha256"] != old["game_sha256"]
    assert 0 < row["playable_seconds"] <= 300
    price = row["cost"]
    assert price["api_usd"] == 0 and price["gpu_wh"] > 0
    assert price["estimated_gpu_usd"] == pytest.approx(
        price["gpu_wh"] * price["usd_per_kwh"] / 1000, abs=1e-7
    )


def test_variety_is_measured_across_the_same_games_and_reproducible_on_samples():
    report = json.loads((DATA / "variety.json").read_text(encoding="utf-8"))
    ids = sorted(row["game_id"] for batch in reports() for row in batch["results"])
    check_variety(report, ids)
    local = json.loads(
        subprocess.check_output([sys.executable, "tools/variety.py"], cwd=ROOT)
    )
    assert local["games"] == sorted(
        json.loads(p.read_text(encoding="utf-8"))["gameId"]
        for p in (DATA / "showcase").glob("*/game.json")
    )
    assert local["scenes_excluding_shell"] == local["distinct_scene_pixels"] == 45
    assert local["disks_per_layout"] == local["disks_per_action_pair"] == [1, 1, 1]
    assert local["distinct_soundtracks"] == 3
    assert local["distinct_title_hooks"] == local["distinct_hook_pitch_patterns"] == 3
    assert local["distinct_hook_rhythms"] == 1
    assert all(v == 3 for v in local["distinct_tracks"].values())


def test_title_hook_ignores_transposition_tempo_and_voice(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from tools.variety import opening_hook

    game = json.loads((DATA / "showcase/romance/game.json").read_text())
    assets = game["assets"]
    original = opening_hook(assets)
    title = assets["scores"]["title"]
    title["tempo"] += 12
    title["stepsPerBeat"] *= 2
    for note in title["notes"]:
        note["start"] *= 2
        note["pitch"] += 3
    for note in title["notes"] + assets["sounds"]["insert"]["notes"]:
        if note["voice"].startswith("pulse"):
            note["voice"] = "pulse1" if note["voice"] == "pulse2" else "pulse2"
    assert opening_hook(assets) == original
    lead = [n for n in title["notes"] if n["voice"] == "pulse2"]
    lead[1]["start"] += 1
    assert opening_hook(assets)[1] != original[1]
    lead[2]["pitch"] += 1
    assert opening_hook(assets)[0] != original[0]


def check_variety(report, ids):
    assert report["games"] == ids
    assert (
        report["scenes_excluding_shell"]
        == report["distinct_scene_pixels"]
        == len(ids) * 15
    )
    assert report["distinct_soundtracks"] == len(ids)
    assert (
        sum(report["disks_per_layout"])
        == sum(report["disks_per_action_pair"])
        == sum(report["encounters"].values())
        == len(ids)
    )


@pytest.mark.parametrize(
    ("batch", "start", "rounds"),
    [
        ("before", 42100, 3),
        ("after", 42100, 3),
        ("repeat", 51700, 1),
        ("fresh", 61700, 1),
        ("original-starters", 31700, 1),
        ("starters", 31700, 1),
    ],
)
def test_premise_schedule_and_measurements(batch, start, rounds):
    root = DATA / "premises"
    # Compare against the archived inputs, so future edits to the UI
    # examples cannot silently change what a test run actually covered.
    if start == 31700:
        original = json.loads((DATA / "runs/s1.json").read_text(encoding="utf-8"))
        prompts = original["prompts"]
        assert len(prompts) == 3
    else:
        prompts = json.loads((root / "prompts.json").read_text(encoding="utf-8"))
        assert len(prompts) == 4
    labels = list(prompts)
    schedule = [
        {"genre": labels[(i + n) % len(labels)], "seed": start + n * len(labels) + i}
        for n in range(rounds)
        for i in range(len(labels))
    ]
    folder = root / batch
    report = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    assert report["prompts"] == prompts
    assert report["schedule"] == schedule
    rows = checked_attempts([report])
    check_browser_reports(
        {r["id"]: r for r in rows}, folder / "layouts.json", folder / "compare.json"
    )
    check_variety(
        json.loads((folder / "variety.json").read_text(encoding="utf-8")),
        sorted(r["game_id"] for r in rows),
    )
    stories = (folder / "stories.txt").read_text(encoding="utf-8")
    headings = [line for line in stories.splitlines() if line.startswith("# ")]
    assert headings == [
        f"# {row['title']} · seed {row['seed']} (spoilers)" for row in rows
    ]
    for key in ("first", "second", "third"):
        for suffix in ("", "_confided"):
            assert stories.count(f"## {key}{suffix}\n") == len(rows)


def test_premise_comparison_keeps_the_same_bench_and_generator_per_revision():
    root = DATA / "premises"

    def read(name):
        return json.loads((root / name).read_text(encoding="utf-8"))

    before, after, fresh, old_examples, examples = (
        read(f"{name}/results.json")
        for name in ("before", "after", "fresh", "original-starters", "starters")
    )
    candidate = read("candidate.json")
    intermediate = read("intermediate.json")
    review = read("review.json")
    for batch in (candidate, intermediate, review, after):
        assert before["schedule"] == batch["schedule"]
        assert before["prompts"] == batch["prompts"]
    repeat = read("repeat/results.json")
    previous = [read(f"pre-{name}.json") for name in ("after", "starters", "fresh")]
    for old, final in zip(previous, (after, examples, repeat), strict=True):
        assert old["schedule"] == final["schedule"]
        assert old["prompts"] == final["prompts"]
    assert before["commit"] != after["commit"]
    for batch in (
        after,
        candidate,
        intermediate,
        review,
        repeat,
        fresh,
        old_examples,
        examples,
        *previous,
    ):
        for key in ("cpu", "ram_bytes", "node", "python", "browser"):
            assert batch[key] == before[key]

    # Different seeds for the extra round and the examples. Each batch
    # must come from the same clean build as the corresponding comparison.
    original = checked_attempts([before, old_examples])
    revised = checked_attempts([after, repeat, fresh, examples])
    check_variety(read("variety.json"), sorted(r["game_id"] for r in revised))
    control = original[0]
    development = [
        row
        for run in (candidate, intermediate, review)
        for row in checked_attempts([run])
    ]
    for row in original + revised + development + checked_attempts(previous):
        for key in ("gpu", "model", "server", "illustrator", "selector"):
            assert row[key] == control[key]
        assert row["cost"]["usd_per_kwh"] == control["cost"]["usd_per_kwh"]


def test_driver_recheck_generated_the_same_games_from_scratch():
    root = DATA / "premises"
    initial = json.loads((root / "previous-driver.json").read_text(encoding="utf-8"))
    control = json.loads((root / "before/results.json").read_text(encoding="utf-8"))
    for field in ("commit", "schedule", "prompts", "cpu", "node", "python", "browser"):
        assert initial[field] == control[field]
    for old, new in zip(checked_attempts([initial]), control["results"], strict=True):
        assert old["id"] != new["id"]
        assert old["game_sha256"] == new["game_sha256"]


def test_story_report_reads_every_published_ending_and_optional_conversation():
    text = subprocess.check_output(
        ["node", "--import", "tsx", "tools/compare.mjs", "--stories"],
        cwd=ROOT,
        text=True,
    )
    for directory in (DATA / "showcase").iterdir():
        if not (directory / "game.json").is_file():
            continue
        game = json.loads((directory / "game.json").read_text(encoding="utf-8"))
        proof = json.loads((directory / "proof.json").read_text(encoding="utf-8"))
        assert "# " + game["title"] + " · seed " in text
        assert "[" + game["rooms"]["arrival"]["name"] + "]" in text
        for key, ending in game["endings"].items():
            assert text.count(ending["epilogue"]) == 1
            assert text.count(ending["variants"][0]["text"]) == 1
            assert "› " + proof["routes"][key][-1] in text
