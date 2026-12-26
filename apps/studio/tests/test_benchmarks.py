"""Audit the recorded benchmark and the link to the playable samples, without a GPU."""

import hashlib
import json
import re
import runpy
import shutil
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
        assert q["layouts"] == (1 + row["routes_tested"]) * len(
            check["viewports"]
        ) + q.get("comparisonLayouts", 0)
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
    check_measurements(root / batch, prompts, start, rounds)


def check_measurements(folder, prompts, start, rounds):
    labels = list(prompts)
    schedule = [
        {"genre": labels[(i + n) % len(labels)], "seed": start + n * len(labels) + i}
        for n in range(rounds)
        for i in range(len(labels))
    ]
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
    return rows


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


def test_reader_pairs_only_playable_transcripts_in_both_orders(tmp_path):
    reader = runpy.run_path(str(DATA / "freedom" / "reader.py"))
    playable = {"previous/matrix": {0, 1}, "matrix": {1, 2}}
    for folder in ("before", "original-dates", "dates", *playable):
        directory = tmp_path / folder
        directory.mkdir(parents=True)
        rows = []
        text = ""
        for seed in range(3) if folder in playable else ():
            passed = seed in playable[folder]
            status = "passed" if passed else "failed"
            rows.append(dict(seed=seed, genre="test", freedom=20, status=status))
            if passed:
                text += f"# Title\n{folder} {seed}\n"
        report = {"prompts": {"test": "A story"}, "results": rows}
        (directory / "results.json").write_text(json.dumps(report), encoding="utf-8")
        (directory / "stories.txt").write_text(text, encoding="utf-8")
    forward, reverse = reader["pairs"](tmp_path)
    assert forward[0]["seed"] == reverse[0]["seed"] == 1
    assert forward[1]["A"] == reverse[1]["B"] == "previous/matrix 1"
    assert forward[1]["B"] == reverse[1]["A"] == "matrix 1"


def test_story_report_keeps_identical_replies_to_different_actions(tmp_path):
    job = "a" * 32
    directory = tmp_path / "disks" / job
    shutil.copytree(DATA / "showcase/romance", directory)
    path = directory / "game.json"
    game = json.loads(path.read_text(encoding="utf-8"))
    repeated = "A distant bell rings."
    for rule in game["rules"]:
        if rule["id"] in {"read_note", "collected"}:
            rule["success"] = repeated
    path.write_text(json.dumps(game), encoding="utf-8")
    (tmp_path / "results.json").write_text(
        json.dumps({"results": [dict(id=job, seed=1, status="passed")]}),
        encoding="utf-8",
    )
    text = subprocess.check_output(
        ["node", "--import", "tsx", "tools/compare.mjs", "--stories", str(tmp_path)],
        cwd=ROOT,
        text=True,
    )
    assert text.count(repeated) == 2
    assert f"› read postcard\n{repeated}" in text
    assert f"› take season pass\n{repeated}" in text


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


@pytest.mark.parametrize(
    ("batch", "start", "rounds"),
    [
        ("before", 73100, 3),
        ("after", 73100, 3),
        ("repeat", 81400, 2),
        ("additional", 74900, 1),
        ("short", 63800, 1),
        ("unseen", 92140, 1),
        ("holdout", 93420, 1),
        ("original-starters", 31700, 1),
        ("starters", 31700, 1),
    ],
)
def test_protagonist_schedule_and_measurements(batch, start, rounds):
    root = DATA / "embodiment"
    if start == 31700:
        source = DATA / "runs/s1.json"
        prompts = json.loads(source.read_text(encoding="utf-8"))["prompts"]
    else:
        source = root / (
            batch + ".json"
            if batch in ("additional", "short", "unseen", "holdout")
            else "prompts.json"
        )
        prompts = json.loads(source.read_text(encoding="utf-8"))
    folder = root / batch
    rows = check_measurements(folder, prompts, start, rounds)
    displays = json.loads((folder / "layouts.json").read_text(encoding="utf-8"))[
        "results"
    ]
    for display in displays:
        timing = display["timing"]
        samples = sorted(timing["samples"])
        summary = timing["summary"]
        assert summary["engine"] == display["engine"]
        assert summary["version"] == display["version"]
        assert summary["samples"] == len(samples) == 100
        assert samples[0] > 0
        assert summary["p95"] == samples[94] < 100
    if batch in ("before", "original-starters"):
        return
    transcript = (folder / "stories.txt").read_text(encoding="utf-8")
    stories = re.split(r"^# ", transcript, flags=re.MULTILINE)[1:]
    for row, section in zip(rows, stories, strict=True):
        mode = row["capabilities"]
        assert row["size"] < 1_457_664
        genre = row["genre"]
        checks = [check for check in displays if check["id"] == row["id"]]
        for check in checks:
            guided = check["guided"]
            assert guided["rooms"] == row["rooms"]
            assert guided["movement"] == check.get("movement", "go").upper()
            assert 0 < guided["objectives"] <= 32
            assert guided["moves"] >= row["rooms"] - 1
        if genre in {"fish", "alien", "river", "pond", "tower", "fog", "carp"}:
            assert mode == {
                "handling": "unaided",
                "information": "observations",
                "communication": "speech" if genre == "carp" else "signals",
                "composition": "silhouette",
                "scenery": {"pond": "mixed", "tower": "mixed", "fog": "built"}.get(
                    genre, "wild"
                ),
                "movement": "drift" if genre in {"alien", "fog"} else "swim",
            }
            assert row["puzzle"] in {"patterns", "echoes"}
            greeting = "talk to" if genre == "carp" else "signal"
            assert "› recall " in section and f"› {greeting} " in section
            assert "› choose " in section
            assert all(
                f"› {word} " not in section for word in ("take", "give", "show", "read")
            )
            for check in checks:
                assert check["movement"] == mode["movement"]
                assert check["greeting"] == greeting
                assert len(set(check["discovered"])) == 5
                assert check["discovered"][-2:] == ["recall", "choose"]
        else:
            assert mode["handling"] == "tools" and mode["information"] == "records"
            if genre == "engineer":
                assert mode["communication"] == "signals"
                assert all(
                    word in section for word in ("› signal ", "› read ", "› take ")
                )
                assert all(check["greeting"] == "signal" for check in checks)
            else:
                assert mode["communication"] == "speech"
            assert row["puzzle"] in {"symbols", "clock", "combination"}
            if genre == "visitor":
                assert mode["composition"] == "silhouette"
            if genre == "tourist":
                assert "› take receipt" in section
                assert "› take silver key" not in section


def test_protagonist_runs_use_the_same_model_stack_and_isolated_seeds():
    root = DATA / "embodiment"

    def results(batch):
        return json.loads((root / batch / "results.json").read_text(encoding="utf-8"))

    before = results("before")
    original = results("original-starters")
    starters = results("starters")
    after = results("after")
    old = [before, original]
    new = [
        after,
        results("repeat"),
        results("additional"),
        results("short"),
        results("unseen"),
        results("holdout"),
        starters,
    ]
    assert before["commit"] != after["commit"]
    for left, right in ((before, after), (original, starters)):
        for key in ("schedule", "prompts"):
            assert left[key] == right[key]
    assert (root / "original-starters/stories.txt").read_bytes() == (
        root / "starters/stories.txt"
    ).read_bytes()
    for left, right in zip(original["results"], starters["results"], strict=True):
        assert left["game_sha256"] == right["game_sha256"]
        assert left["turns"] == right["turns"]
    for run in old + new:
        for key in ("cpu", "ram_bytes", "node", "python", "browser"):
            assert run[key] == before[key]
    assert {q["puzzle"] for b in new[:2] for q in b["results"]} == {
        "patterns",
        "echoes",
    }
    for run in new:
        slices = run["slices"]
        assert [s["offset"] for s in slices] == list(range(len(run["results"])))
        assert all(s["count"] == 1 for s in slices)
    reference = before["results"][0]
    revised = checked_attempts(new)
    for row in checked_attempts(old) + revised:
        for key in ("gpu", "model", "server", "illustrator", "selector"):
            assert row[key] == reference[key]
        assert row["cost"]["usd_per_kwh"] == reference["cost"]["usd_per_kwh"]
    check_variety(
        json.loads((root / "variety.json").read_text(encoding="utf-8")),
        sorted(r["game_id"] for r in revised),
    )
