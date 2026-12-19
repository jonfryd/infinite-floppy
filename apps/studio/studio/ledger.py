"""A local ledger derived from the receipts, without a second writable store."""

import json
import os
from pathlib import Path

from .models import CACHE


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
                "seconds": record["elapsed_seconds"],
                "input_tokens": record["input_tokens"],
                "output_tokens": record["output_tokens"],
                "retries": None
                if record["status"] == "unfinished"
                else sum(1 for c in record["calls"] if c.get("rejected")),
                **record["cost"],
            }


def show(as_json):
    root = Path(os.environ.get("FLOPPY_LIBRARY", CACHE)).resolve()
    entries = sorted(costs(root), key=lambda r: r["created"])
    if as_json:
        print(json.dumps(entries, indent=2, ensure_ascii=False))
        return
    print("Job       Status      Seconds     GPU Wh    GPU USD    API USD  Title")
    total = 0.0
    known = 0
    for r in entries:
        wh = r["gpu_wh"]
        usd = r["estimated_gpu_usd"]
        label = "unavailable"
        if wh is not None and usd is not None:
            total += usd
            known += 1
            label = f"{wh:8.4f}  {usd:9.7f}"
        elapsed = "—" if r["seconds"] is None else f"{r['seconds']:.3f}"
        print(
            f"{r['id'][:8]}  {r['status']:<10} {elapsed:>8}  {label:>19}  {r['api_usd']:9.2f}  {r['title']}"
        )
    print(
        f"GPU electricity estimate for {known}/{len(entries)} attempts with readings is USD {total:.7f}."
    )
