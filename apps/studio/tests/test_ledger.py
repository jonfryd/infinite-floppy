import json
from studio.ledger import costs, show


def test_receipts_only_and_missing_meter(tmp_path, monkeypatch, capsys):
    record = {
        "id": "a" * 32,
        "created": "2026-01-01",
        "title": "Snow",
        "seed": 44,
        "elapsed_seconds": 2.78,
        "input_tokens": 57,
        "output_tokens": 85,
        "calls": [{"rejected": True}, {}],
        "prompt": "Private",
        "status": "ready",
        "cost": {
            "api_usd": 0,
            "gpu_wh": 4,
            "estimated_gpu_usd": 0.0012,
            "usd_per_kwh": 0.3,
        },
    }
    for i, folder in enumerate(("disks", "attempts", "samples")):
        file = tmp_path / folder / record["id"] / "receipt.json"
        file.parent.mkdir(parents=True)
        file.write_text(json.dumps(record))
        record.update(id="b" * 32, status="timeout", created="2026-01-02")
        record["cost"].update(gpu_wh=None, estimated_gpu_usd=None)
    ledger = list(costs(tmp_path))
    assert len(ledger) == 2
    assert ledger[0]["retries"] == 1 and ledger[0]["estimated_gpu_usd"] == 0.0012
    assert ledger[1]["gpu_wh"] is None
    monkeypatch.setenv("FLOPPY_LIBRARY", str(tmp_path))
    show(True)
    text = capsys.readouterr().out
    assert json.loads(text) == ledger and "Private" not in text
    show(False)
    summary = capsys.readouterr().out
    assert "1/2" in summary and "0.0012000" in summary and "unavailable" in summary


def test_unfinished_write_and_publication_takeover(tmp_path, monkeypatch, capsys):
    identifier = "c" * 32
    pending = dict(
        id=identifier,
        created="2026-02-01",
        seed=3,
        status="unfinished",
        elapsed_seconds=None,
        input_tokens=None,
        output_tokens=None,
        calls=[],
        cost=dict(api_usd=0.0, gpu_wh=None, estimated_gpu_usd=None, usd_per_kwh=0.3),
    )
    file = tmp_path / "attempts" / identifier / "receipt.json"
    file.parent.mkdir(parents=True)
    file.write_text(json.dumps(pending))
    [entry] = list(costs(tmp_path))
    assert entry["retries"] is entry["seconds"] is entry["gpu_wh"] is None
    monkeypatch.setenv("FLOPPY_LIBRARY", str(tmp_path))
    show(False)
    assert "unfinished" in capsys.readouterr().out
    disk = tmp_path / "disks" / identifier / "receipt.json"
    disk.parent.mkdir(parents=True)
    disk.write_text(json.dumps(dict(pending, status="ready", elapsed_seconds=4.2)))
    [entry] = list(costs(tmp_path))
    assert entry["status"] == "ready" and entry["seconds"] == 4.2


def test_benchmark_costs_and_price_projection_are_read_only(tmp_path, capsys):
    first = {
        "id": "a" * 32,
        "seed": 731,
        "freedom": 0,
        "title": "Snow",
        "status": "passed",
        "elapsed_seconds": 172.6,
        "playable_seconds": 173.255,
        "cost": {
            "gpu_wh": 11.25,
            "usd_per_kwh": 0.3,
            "estimated_gpu_usd": 0.003375,
            "api_usd": 0,
        },
    }
    report = {
        "start": "2026-01-02",
        "prompts": {"romance": "Private"},
        "results": [
            first,
            {"id": "b" * 32, "seed": 732, "status": "failed", "error": "Private"},
        ],
    }
    raw = json.dumps(report)
    file = tmp_path / "results.json"
    file.write_text(raw)
    show(True, [tmp_path, file], 0.5)
    output = capsys.readouterr().out
    assert "Private" not in output
    paid, missing = json.loads(output)
    assert paid["freedom"] == 0 and missing["freedom"] is None
    assert paid["projection"]["estimated_gpu_usd"] == 0.005625
    assert paid["estimated_gpu_usd"] == 0.003375
    assert missing["projection"]["estimated_gpu_usd"] is None
    show(False, [file], 0)
    summary = capsys.readouterr().out
    assert "Freedom" in summary and "0%" in summary
    assert "1/2" in summary and "0.0000000" in summary and "173.255" in summary
    assert file.read_text() == raw
