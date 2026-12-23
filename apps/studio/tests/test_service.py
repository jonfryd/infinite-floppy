"""Exercise the real loopback API without CUDA, models or paid services."""

import asyncio
from io import BytesIO
import json
from zipfile import ZipFile
from pathlib import Path
import sys

import httpx
import pytest

from studio import api, jobs
from studio.energy import charge
from studio.jobs import Busy, Studio


class Meter:
    name = "test board"

    def __init__(self):
        self.samples = iter((1, 36_000_001))

    def millijoules(self):
        return next(self.samples)

    def close(self):
        pass


async def write_files(job, folder):
    assert not (folder.parents[2] / "disks" / job.status["id"]).exists()
    initial = json.loads((folder.parent / "receipt.json").read_text())
    assert initial["id"] == job.status["id"] and initial["status"] == "unfinished"
    assert initial["cost"]["gpu_wh"] is None
    job.update(
        dict(
            stage="Proof", progress=80, preview=dict(place="Pier", line="Opening line.")
        )
    )
    before = job.snapshot()
    job.update(dict(preview=dict(image="sample")))
    assert "image" not in before["preview"]
    assert job.snapshot()["preview"] == dict(
        place="Pier", line="Opening line.", image="sample"
    )
    for rejected in (True, False):
        job.update(
            dict(call="outline", rejected=rejected, input_tokens=20, output_tokens=30)
        )
    (folder / "game.json").write_text(
        json.dumps(
            dict(
                gameId="test_game",
                title="An Evening Out",
                presentation={"genre": "Romantic comedy"},
                rooms={"a": {}},
                assets={"scenes": {"box": {"file": "assets/box.png"}}},
            )
        )
    )
    (folder / "proof.json").write_text(
        json.dumps(dict(endings=3, nonterminal=40, routes={"a": ["go north"]}))
    )
    (folder / "play.html").write_text(
        '<html><script type="module">"test"</script>'
        '<script type="text/plain" id="licenses"># Licenses\nExisting dependency</script></html>'
    )
    (folder / "assets").mkdir()
    (folder / "assets/box.png").write_bytes(b"cover")


def client(studio):
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.create_app(studio)),
        base_url="http://127.0.0.1:8318",
    )


def test_power_and_missing_counter():
    assert charge(0, 3_600_000, 0.35) == dict(
        api_usd=0.0, gpu_wh=1, usd_per_kwh=0.35, estimated_gpu_usd=0.00035
    )
    for begin, end in ((None, None), (1, None), (3, 2), (4, 4)):
        assert charge(begin, end, 0.3)["gpu_wh"] is None
        assert charge(begin, end, 0.3)["estimated_gpu_usd"] is None


def test_receipt_and_offline_player(tmp_path):
    async def verify():
        studio = Studio(tmp_path, rate=0.25, worker=write_files, meter=Meter)
        async with client(studio) as session:
            assert (await session.get("/api/studio")).json()["disks"] == []
            response = await session.post(
                "/api/jobs", json={"prompt": "  a dinner date  ", "seed": 0}
            )
            assert response.status_code == 202
            job = response.json()
            assert job["seed"] == 0 and job["prompt"] == "a dinner date"
            assert job["freedom"] == 20
            identifier = job["id"]
            receipt = await studio.task
            assert receipt["freedom"] == 20
            assert studio.active is None
            assert receipt["status"] == "ready"
            assert not (tmp_path / "attempts" / identifier / "receipt.json").exists()
            assert "preview" not in receipt
            assert receipt["input_tokens"] == 40 and receipt["output_tokens"] == 60
            assert receipt["cost"]["estimated_gpu_usd"] == 0.0025
            assert receipt["stages"][0]["name"] == "Proof"
            assert (await session.get("/api/jobs/" + identifier)).json() == receipt
            assert Studio(tmp_path).get(identifier) == receipt
            [disk] = (await session.get("/api/studio")).json()["disks"]
            assert disk["id"] == identifier
            assert disk["genre"] == receipt["genre"] == "Romantic comedy"
            assert disk["freedom"] == receipt["freedom"]
            prefix = "/disks/" + identifier + "/"
            html = await session.get(prefix + "play.html")
            assert html.status_code == 200
            assert b"Existing dependency" in html.content
            assert html.content.count(b"MIT License") == 1
            assert b"CC BY 4.0" in html.content
            original = tmp_path / "disks" / identifier / "play.html"
            assert b"MIT License" not in original.read_bytes()
            assert (
                await session.get(prefix + "play.html?download=true")
            ).content == html.content
            licenses = (await session.get("/licenses.txt")).text
            assert "MIT License" in licenses and "CC BY 4.0" in licenses
            assert "Press Start 2P" in licenses and "Soft Type" in licenses
            assert "sha256-" in html.headers["Content-Security-Policy"]
            assert "attachment" not in html.headers.get("Content-Disposition", "")
            assert (await session.get(prefix + "play.html?download=true")).headers[
                "Content-Disposition"
            ] == 'attachment; filename="An-Evening-Out.html"'
            assert (await session.get(prefix + "cover.png")).content == b"cover"
            assert (await session.get(prefix + "worker.log")).status_code == 404
            disk = tmp_path / "disks" / identifier
            (disk / "assets/extra.png").write_bytes(b"undeclared")
            response = await session.get(prefix + "package.zip")
            assert (
                response.headers["Content-Disposition"]
                == 'attachment; filename="An-Evening-Out.zip"'
            )
            with ZipFile(BytesIO(response.content)) as archive:
                assert archive.namelist() == [
                    "game.json",
                    "assets/box.png",
                    "LICENSES.txt",
                ]
                assert b"CC BY 4.0" in archive.read("LICENSES.txt")
                assert b"a dinner date" not in archive.read("LICENSES.txt")
                assert archive.read("assets/box.png") == b"cover"
                assert archive.read("game.json") == (disk / "game.json").read_bytes()
            (disk / "assets/box.png").unlink()
            (disk / "assets/box.png").symlink_to(disk / "receipt.json")
            assert (await session.get(prefix + "package.zip")).status_code == 404
            assert (await session.get(prefix + "cover.png")).status_code == 404
            (disk / "play.html").unlink()
            (disk / "play.html").symlink_to(disk / "receipt.json")
            assert (await session.get(prefix + "play.html")).status_code == 404
            assert (await session.get("/api/studio")).json()["disks"] == []

    asyncio.run(verify())


def test_untrusted_requests_and_origin(tmp_path):
    async def verify():
        async with client(Studio(tmp_path, worker=write_files, meter=Meter)) as session:
            for body in [
                {"prompt": "  "},
                {"prompt": "a" * 1001},
                {"prompt": "test", "seed": -1},
                {"prompt": "test", "seed": 2**32},
                {"prompt": "test", "seed": True},
                {"prompt": "test", "folder": "/tmp/test"},
                {"prompt": "test", "seed": "100"},
                *(
                    {"prompt": "test", "freedom": value}
                    for value in (False, 1.5, -1, 101, "0", None)
                ),
            ]:
                assert (await session.post("/api/jobs", json=body)).status_code == 422
            assert (
                await session.post("/api/jobs", json={"prompt": "a" * 17000})
            ).status_code == 413
            assert (await session.post("/api/jobs", content="{}")).status_code == 415
            assert (
                await session.post(
                    "/api/jobs",
                    headers={"Origin": "http://elsewhere.test"},
                    json={"prompt": "a date"},
                )
            ).status_code == 403
            assert (
                await session.get("/", headers={"host": "untrusted.test"})
            ).status_code == 400
            for path in [
                "/api/jobs/other",
                "/api/jobs/" + "1" * 32,
                "/assets/author.py",
                "/disks/not-an-id/play.html",
            ]:
                assert (await session.get(path)).status_code == 404
            root = await session.get("/")
            assert root.status_code == 200
            assert "unsafe-eval" not in root.headers["Content-Security-Policy"]
            assert "frame-ancestors 'none'" in root.headers["Content-Security-Policy"]

    asyncio.run(verify())


def test_no_queue_and_cancel(tmp_path):
    async def verify():
        started = asyncio.Event()
        stopped = asyncio.Event()

        async def hold(job, folder):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        studio = Studio(tmp_path, worker=hold, meter=Meter)
        async with client(studio) as session:
            request = dict(prompt="a return train", freedom=0)
            identifier = (await session.post("/api/jobs", json=request)).json()["id"]
            await asyncio.wait_for(started.wait(), timeout=3)
            assert (await session.get("/api/studio")).json()["active"] == identifier
            assert (await session.post("/api/jobs", json=request)).status_code == 409
            other = Studio(tmp_path, worker=write_files, meter=Meter)
            with pytest.raises(Busy):
                other.submit("a second browser", 1)
            url = "/api/jobs/" + identifier + "/cancel"
            assert (await session.post(url, json={})).status_code == 202
            receipt = await asyncio.wait_for(studio.task, timeout=3)
            assert stopped.is_set() and receipt["status"] == "cancelled"
            assert receipt["freedom"] == 0
            assert (await session.post(url, json={})).status_code == 409
            assert not (tmp_path / "disks" / identifier).exists()
            assert other.get(identifier) == receipt
            other.submit("another try", 1, freedom=100)
            final = await other.task
            assert final["status"] == "ready" and final["freedom"] == 100

    asyncio.run(verify())


@pytest.mark.parametrize("reason", ["timeout", "exception", "incomplete", "shutdown"])
def test_failed_disk_is_never_playable(tmp_path, reason):
    async def verify():
        async def fail(job, folder):
            (folder / "play.html").write_text("unfinished")
            if reason == "exception":
                raise ValueError("Invalid story")
            if reason in ("timeout", "shutdown"):
                await asyncio.Event().wait()

        studio = Studio(
            tmp_path,
            worker=fail,
            budget=1.05 if reason == "timeout" else 300,
            meter=Meter,
        )
        job = studio.submit("snowed in", 2)
        if reason == "shutdown":
            await studio.close()
        receipt = await asyncio.wait_for(studio.task, timeout=3)
        assert receipt["status"] == {"timeout": "timeout", "shutdown": "cancelled"}.get(
            reason, "failed"
        )
        assert receipt["cost"]["gpu_wh"] == 10
        assert not (tmp_path / "disks" / job.status["id"]).exists()
        assert studio.active is None
        assert Studio(tmp_path).get(job.status["id"]) == receipt

    asyncio.run(verify())


def test_cancel_stops_real_worker_and_child(tmp_path, monkeypatch):
    async def verify():
        # Spawn a small process with exactly the worker's process-group setup.
        # Its child inherits stdout. A leaked child would keep the pipe open.
        original = asyncio.create_subprocess_exec

        async def launch(*args, **kw):
            return await original(
                sys.executable,
                "-c",
                "import json,subprocess,sys,time; json.load(sys.stdin); "
                "subprocess.Popen([sys.executable,'-c','import time; time.sleep(8)']); "
                "print(json.dumps({'stage':'Child started'}),flush=True); time.sleep(8)",
                **kw,
            )

        # No GPU is involved. Keep this fake worker out of a running Studio's lock.
        monkeypatch.setattr(jobs, "CACHE", tmp_path)
        monkeypatch.setattr(jobs.asyncio, "create_subprocess_exec", launch)
        studio = Studio(tmp_path, meter=Meter)
        job = studio.submit("a train", 9)
        async with asyncio.timeout(4):
            while job.status["stage"] != "Child started":
                await asyncio.sleep(0.01)
            await studio.close()
        assert job.status["status"] == "cancelled"
        assert not list(Path(tmp_path, "disks").iterdir())

    asyncio.run(verify())


def test_polls_never_see_a_partial_result(tmp_path):
    async def verify():
        studio = Studio(tmp_path, worker=write_files, meter=Meter)
        job = studio.submit("a date", 5)
        identifier = job.status["id"]
        async with asyncio.timeout(3):
            while not studio.task.done():
                assert studio.get(identifier)["status"] == "running"
                assert studio.disk(identifier) is None
                await asyncio.sleep(0)
        final = studio.get(identifier)
        assert final["status"] == "ready" and final["cost"]["gpu_wh"] == 10
        assert studio.disk(identifier).is_dir()

    asyncio.run(verify())
