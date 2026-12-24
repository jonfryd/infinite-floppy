"""A local ledger derived from the receipts, without a second writable store."""

import json
import os
from pathlib import Path

from .models import CACHE, ROOT


def costs(root: Path):
    # The sample shelf is deliberately excluded. A new copy of an existing
    # game has no generation cost for the person who just opened it.
    seen = set()
    for shelf in ("disks", "attempts"):
        for file in (root / shelf).glob("*/receipt.json"):
            if file.parent.name in seen:
                continue
            try:
                record = json.loads(file.read_text(encoding="utf-8"))
            except FileNotFoundError:
                # The worker may have finished between glob and read.
                record = json.loads(
                    (root / "disks" / file.parent.name / "receipt.json").read_text(
                        encoding="utf-8"
                    )
                )
            seen.add(record["id"])
            yield {
                "id": record["id"],
                "created": record["created"],
                "title": record.get("title", ""),
                "status": record["status"],
                "seed": record["seed"],
                "freedom": record.get("freedom"),
                "seconds": record["elapsed_seconds"],
                "input_tokens": record["input_tokens"],
                "output_tokens": record["output_tokens"],
                "retries": None
                if record["status"] == "unfinished"
                else sum(1 for c in record["calls"] if c.get("rejected")),
                **record["cost"],
            }


def measurements(paths):
    """Project the same cost columns from a saved schedule, never its prompts."""
    files = [ROOT / path for path in paths] or sorted(
        (ROOT / "benchmarks" / "runs").glob("*.json")
    )
    seen = set()
    for path in files:
        if path.is_dir():
            path = path / "results.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        for row in report["results"]:
            if row.get("id") in seen:
                continue
            if row.get("id"):
                seen.add(row["id"])
            cost = row.get("cost", {})
            yield {
                "id": row.get("id", ""),
                "created": row.get("created", report["start"]),
                "seed": row["seed"],
                "freedom": row.get("freedom"),
                "status": row["status"],
                "title": row.get("title", ""),
                "seconds": row.get("elapsed_seconds"),
                "playable_seconds": row.get("playable_seconds"),
                "input_tokens": row.get("input_tokens"),
                "output_tokens": row.get("output_tokens"),
                "retries": row.get("retries"),
                "api_usd": cost.get("api_usd"),
                "gpu_wh": cost.get("gpu_wh"),
                "usd_per_kwh": cost.get("usd_per_kwh"),
                "estimated_gpu_usd": cost.get("estimated_gpu_usd"),
            }


def show(as_json, benchmark=None, rate=None):
    if benchmark is None:
        root = Path(os.environ.get("FLOPPY_LIBRARY", CACHE)).resolve()
        source = costs(root)
    else:
        source = measurements(benchmark)
    entries = sorted(source, key=lambda r: r["created"])
    if rate is not None:
        for record in entries:
            wh = record["gpu_wh"]
            record["projection"] = {
                "usd_per_kwh": rate,
                "estimated_gpu_usd": None if wh is None else round(wh * rate / 1000, 7),
            }
    if as_json:
        print(json.dumps(entries, indent=2, ensure_ascii=False))
        return
    if rate is not None:
        print(f"GPU estimates at USD {rate:g} per kWh, using recorded watt-hours.")
    duration = "To play" if benchmark is not None else "Seconds"
    print(
        f"Job            Seed  Freedom  Status      {duration}     GPU Wh    GPU USD    API USD  Title"
    )
    total = 0.0
    known = 0
    for r in entries:
        wh = r["gpu_wh"]
        usd = r.get("projection", r)["estimated_gpu_usd"]
        label = "unavailable"
        if wh is not None and usd is not None:
            total += usd
            known += 1
            label = f"{wh:8.4f}  {usd:9.7f}"
        elapsed = r.get("playable_seconds", r["seconds"])
        seconds = "—" if elapsed is None else f"{elapsed:.3f}"
        api = "—" if r["api_usd"] is None else f"{r['api_usd']:.2f}"
        freedom = "—" if r["freedom"] is None else f"{r['freedom']}%"
        print(
            f"{r['id'][:8]:<8} {r['seed']:>10}  {freedom:>7}  {r['status']:<10} {seconds:>8}  {label:>19}  {api:>9}  {r['title']}"
        )
    print(
        f"GPU electricity estimate for {known}/{len(entries)} attempts with readings is USD {total:.7f}."
    )
