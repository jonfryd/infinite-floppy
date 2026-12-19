"""Audit the recorded benchmark and the link to the playable samples, without a GPU."""

import hashlib
import json
from collections import Counter

import pytest

from studio.models import ROOT

DATA = ROOT / "benchmarks"


def reports():
    for path in sorted((DATA / "runs").glob("*.json")):
        yield json.loads(path.read_text(encoding="utf-8"))


def test_measured_schedule_and_cost_per_attempt():
    rows = []
    revisions = set()
    for report in reports():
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
    assert len(rows) == 21
    for field in ("id", "game_id", "game_sha256", "seed"):
        assert len({row[field] for row in rows}) == len(rows)
    genres = Counter(row["genre"] for row in rows)
    extras = json.loads((DATA / "custom.json").read_text(encoding="utf-8"))
    assert genres == Counter(romance=5, fantasy=5, christmas=5) + Counter(extras.keys())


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
