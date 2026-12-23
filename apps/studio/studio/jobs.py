"""Supervise local generation. A disk becomes visible only after proof and packaging."""

import asyncio
import errno
import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .energy import Meter, charge
from .freedom import DEFAULT_FREEDOM
from .models import BOOK, BRUSH, CACHE, LLAMA_BUILD, PEN, ROOT, SELECTOR

LIMIT_SECONDS = 300


class Busy(Exception):
    """There is no silent queue in front of the five-minute timer."""


def receipt(directory, data):
    partial = directory / "receipt.tmp"
    partial.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    partial.replace(directory / "receipt.json")


class Job:
    def __init__(
        self, prompt, seed, rate, budget=LIMIT_SECONDS, *, freedom=DEFAULT_FREEDOM
    ):
        self.started = time.monotonic()
        self.status = {
            "id": uuid4().hex,
            "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "prompt": prompt,
            "seed": seed,
            "freedom": freedom,
            "status": "running",
            "stage": "Starting the drive",
            "progress": 0,
            "limit_seconds": budget,
            "model": BOOK,
            "server": LLAMA_BUILD,
            "illustrator": [BRUSH, PEN],
            "selector": SELECTOR,
            "input_tokens": 0,
            "output_tokens": 0,
            "calls": [],
            "stages": [],
        }
        # Spoiler-free progress is transient. Keep draft text and preview
        # bytes out of permanent receipts and the published library.
        self.preview = {}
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
        if "preview" in info:
            self.preview.update(info.pop("preview"))
        if "stage" in info and info["stage"] != self.status["stage"]:
            self.status["stages"].append(dict(name=info["stage"], at=self.elapsed()))
        self.status.update(info)

    def snapshot(self):
        result = {"elapsed_seconds": self.elapsed(), **self.status}
        if self.preview and self.status["status"] == "running":
            result["preview"] = self.preview.copy()
        return result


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
                json.dumps(
                    {k: job.status[k] for k in ("prompt", "seed", "freedom")}
                ).encode()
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
            # The worker may already have exited while its model server or
            # compiler is still alive in the same process group.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            if proc.returncode is None:
                await proc.wait()


class Studio:
    def __init__(
        self,
        root: Path = CACHE,
        rate=0.30,
        worker=run_worker,
        budget=LIMIT_SECONDS,
        meter=Meter,
        samples: Path | None = None,
    ):
        self.root = root
        self.rate = rate
        self.worker = worker
        self.budget = budget
        self.active = None
        self.task = None
        self.last = None
        self.meter = meter
        self.samples = samples

    def shelves(self):
        yield self.root / "disks"
        if self.samples is not None:
            yield self.samples

    def disk(self, identifier):
        for directory in self.shelves():
            path = directory / identifier
            html = path / "play.html"
            if not path.is_symlink() and not html.is_symlink() and html.is_file():
                return path
        return None

    def submit(self, prompt, seed, *, freedom=DEFAULT_FREEDOM):
        if self.active:
            raise Busy
        # A second launch on a different port should not load two copies of
        # the model on the same board. The OS releases this lock on exit.
        import fcntl

        # A benchmark has a private shelf but shares the same GPU.
        lock_dir = CACHE if self.worker is run_worker else self.root
        lock_dir.mkdir(parents=True, exist_ok=True)
        drive = (lock_dir / "drive.lock").open("a")
        try:
            fcntl.flock(drive, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            drive.close()
            if error.errno in (errno.EAGAIN, errno.EACCES):
                raise Busy from error
            raise
        job = Job(prompt, seed, self.rate, self.budget, freedom=freedom)
        self.active = job
        self.task = asyncio.create_task(self.generate(job, drive))
        return job

    def get(self, identifier):
        if self.active and self.active.status["id"] == identifier:
            return self.active.snapshot()
        if self.last and self.last["id"] == identifier:
            return self.last
        for directory in (*self.shelves(), self.root / "attempts"):
            path = directory / identifier / "receipt.json"
            if (
                not path.parent.is_symlink()
                and not path.is_symlink()
                and path.is_file()
            ):
                try:
                    return json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    return None
        return None

    async def close(self):
        if self.active:
            self.active.cancel.set()
        if self.task:
            await self.task

    async def generate(self, job, drive):
        try:
            return await self.attempt(job)
        finally:
            drive.close()
            self.last = job.status
            self.active = None

    async def attempt(self, job):
        meta = job.status
        identifier = meta["id"]
        attempt = self.root / "attempts" / identifier
        folder = attempt / "candidate"
        disk = self.root / "disks" / identifier
        meter = None
        start = end = None
        try:
            meter = await asyncio.to_thread(self.meter)
            start = meter.millijoules()
            meta["gpu"] = meter.name
            folder.mkdir(parents=True)
            disk.parent.mkdir(exist_ok=True)
            # A host shutdown can bypass even a finally clause. Leave a
            # record before starting inference. Missing readings stay unknown.
            receipt(
                attempt,
                dict(
                    meta,
                    status="unfinished",
                    stage="No final receipt",
                    error="Writing was interrupted or the job is still running in a different Studio.",
                    elapsed_seconds=None,
                    input_tokens=None,
                    output_tokens=None,
                    cost=charge(None, None, job.rate),
                ),
            )
            work = asyncio.create_task(self.worker(job, folder))
            cancel = asyncio.create_task(job.cancel.wait())
            try:
                done, _ = await asyncio.wait(
                    (work, cancel),
                    timeout=max(0, self.budget - 1 - job.elapsed()),
                    return_when=asyncio.FIRST_COMPLETED,
                )
            finally:
                for task in (work, cancel):
                    if not task.done():
                        task.cancel()
                await asyncio.gather(work, cancel, return_exceptions=True)

            # Finalize the receipt and publish without yielding. A poll must never
            # see a completed status before the energy reading or the package.
            if job.cancel.is_set():
                meta.update(status="cancelled", stage="Cancelled")
            elif work not in done or job.elapsed() >= self.budget:
                meta.update(status="timeout", stage="Time limit reached")
            else:
                work.result()
                proof = json.loads((folder / "proof.json").read_text())
                game = json.loads((folder / "game.json").read_text(encoding="utf-8"))
                meta.update(
                    game_id=game["gameId"],
                    title=game["title"],
                    genre=game["presentation"]["genre"],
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
        except Exception as exc:
            meta.update(
                status="failed", error=str(exc), stage="Could not finish this disk"
            )
        finally:
            if meter is not None:
                end = meter.millijoules()
                meter.close()
            meta["cost"] = charge(start, end, job.rate)
            meta["elapsed_seconds"] = job.elapsed()
            try:
                destination = folder if meta["status"] == "ready" else attempt
                receipt(destination, meta)
                if meta["status"] == "ready":
                    # Atomic publication on the same filesystem.
                    folder.rename(disk)
                    try:
                        (attempt / "receipt.json").unlink(missing_ok=True)
                    except OSError:
                        # The published receipt always takes precedence.
                        pass
            except OSError:
                meta.update(
                    status="failed",
                    stage="Could not save this disk",
                    error="Check the free space and write permissions of the studio folder.",
                )
        return meta
