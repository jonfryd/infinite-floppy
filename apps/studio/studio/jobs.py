"""Supervise local generation. A disk becomes visible only after proof and packaging."""

import asyncio
import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .energy import Meter, charge
from .models import BOOK, BRUSH, CACHE, LLAMA_BUILD, PEN, ROOT

LIMIT_SECONDS = 300


class Busy(Exception):
    """There is no silent queue in front of the five-minute timer."""


class Job:
    def __init__(self, prompt, seed, rate):
        self.started = time.monotonic()
        self.status = {
            "id": uuid4().hex,
            "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "prompt": prompt,
            "seed": seed,
            "status": "running",
            "stage": "Starting the drive",
            "progress": 0,
            "limit_seconds": LIMIT_SECONDS,
            "model": BOOK,
            "server": LLAMA_BUILD,
            "illustrator": [BRUSH, PEN],
            "input_tokens": 0,
            "output_tokens": 0,
            "calls": [],
            "stages": [],
        }
        self.rate = rate
        self.cancel = asyncio.Event()

    def elapsed(self):
        return round(time.monotonic() - self.started, 3)

    def update(self, info):
        if "call" in info:
            self.status["calls"].append(info)
            for name in ("input_tokens", "output_tokens"):
                self.status[name] += info[name]
            return
        if "stage" in info and info["stage"] != self.status["stage"]:
            self.status["stages"].append(dict(name=info["stage"], at=self.elapsed()))
        self.status.update(info)

    def snapshot(self):
        return {"elapsed_seconds": self.elapsed(), **self.status}


async def run_worker(job, folder):
    with (folder.parent / "worker.log").open("w") as log:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "studio.worker",
            str(folder),
            cwd=ROOT / "apps" / "studio",
            start_new_session=True,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=log,
        )
        try:
            proc.stdin.write(
                json.dumps({k: job.status[k] for k in ("prompt", "seed")}).encode()
            )
            await proc.stdin.drain()
            proc.stdin.close()
            async for line in proc.stdout:
                try:
                    job.update(json.loads(line))
                except json.JSONDecodeError:
                    log.write(line.decode(errors="replace"))
            if await proc.wait() != 0:
                raise RuntimeError(
                    job.status.get(
                        "error",
                        "Generation failed during " + job.status["stage"].lower() + ".",
                    )
                )
        finally:
            # Descendants include llama-server and Vite. Cover cancellation
            # while either one owns GPU memory or an incomplete candidate.
            if proc.returncode is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                await proc.wait()


class Studio:
    def __init__(
        self, root: Path = CACHE, rate=0.30, worker=run_worker, budget=LIMIT_SECONDS
    ):
        self.root = root
        self.rate = rate
        self.worker = worker
        self.budget = budget
        self.active = None
        self.task = None

    def submit(self, prompt, seed):
        if self.active:
            raise Busy
        job = Job(prompt, seed, self.rate)
        self.active = job
        self.task = asyncio.create_task(self.generate(job))
        return job

    def get(self, identifier):
        if self.active and self.active.status["id"] == identifier:
            return self.active.snapshot()
        for directory in ("disks", "attempts"):
            path = self.root / directory / identifier / "receipt.json"
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
        return None

    async def close(self):
        if self.active:
            self.active.cancel.set()
        if self.task:
            await self.task

    async def generate(self, job):
        meta = job.status
        identifier = meta["id"]
        attempt = self.root / "attempts" / identifier
        folder = attempt / "candidate"
        disk = self.root / "disks" / identifier
        meter = Meter()
        start = meter.millijoules()
        meta["gpu"] = meter.name
        try:
            folder.mkdir(parents=True)
            disk.parent.mkdir(exist_ok=True)
            work = asyncio.create_task(self.worker(job, folder))
            cancel = asyncio.create_task(job.cancel.wait())
            try:
                done, _ = await asyncio.wait(
                    (work, cancel),
                    timeout=max(0, self.budget - 1 - job.elapsed()),
                    return_when=asyncio.FIRST_COMPLETED,
                )
                if cancel in done:
                    meta.update(status="cancelled", stage="Cancelled")
                elif work not in done:
                    meta.update(status="timeout", stage="Time limit reached")
                else:
                    await work
                    proof = json.loads((folder / "proof.json").read_text())
                    game = json.loads(
                        (folder / "game.json").read_text(encoding="utf-8")
                    )
                    meta.update(
                        game_id=game["gameId"],
                        title=game["title"],
                        rooms=len(game["rooms"]),
                        endings=proof["endings"],
                        states=proof["nonterminal"],
                        variants=len(proof["routes"]),
                        turns={k: len(v) for k, v in proof["routes"].items()},
                        size=(folder / "play.html").stat().st_size,
                        status="ready",
                        stage="Ready to play",
                        progress=100,
                    )
            finally:
                for task in (work, cancel):
                    if not task.done():
                        task.cancel()
                await asyncio.gather(work, cancel, return_exceptions=True)
        except Exception as exc:
            meta.update(
                status="failed", error=str(exc), stage="Could not finish this disk"
            )
        finally:
            end = meter.millijoules()
            meter.close()
            meta["cost"] = charge(start, end, job.rate)
            meta["elapsed_seconds"] = job.elapsed()
            try:
                destination = folder if meta["status"] == "ready" else attempt
                (destination / "receipt.json").write_text(
                    json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                if meta["status"] == "ready":
                    # Atomic publication on the same filesystem.
                    folder.rename(disk)
            finally:
                self.active = None
        return meta
