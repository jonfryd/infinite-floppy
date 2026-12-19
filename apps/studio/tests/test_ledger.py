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
