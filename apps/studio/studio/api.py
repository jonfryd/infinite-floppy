"""Loopback HTTP surface. Only a fixed set of verified artifacts is readable."""

import base64
import hashlib
import io
import json
import math
import os
import re
import secrets
from zipfile import ZipFile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .freedom import DEFAULT_FREEDOM
from .jobs import Busy, Studio
from .models import CACHE, HASHES, MODELS, ROOT, SERVER
from .examples import BRIEFS

WEB = Path(__file__).with_name("web")
FONTS = ROOT / "node_modules" / "@fontsource"


class Brief(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    prompt: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)
    ]
    seed: int = Field(default_factory=lambda: secrets.randbits(32), ge=0, le=2**32 - 1)
    freedom: int = Field(DEFAULT_FREEDOM, ge=0, le=100)


def disk_id(identifier):
    if not re.fullmatch("[a-f0-9]{32}", identifier):
        raise HTTPException(404, "Disk not found.")
    return identifier


def create_app(studio=None):
    if studio is None:
        rate = float(os.getenv("FLOPPY_USD_PER_KWH", "0.30"))
        if rate < 0 or not math.isfinite(rate):
            raise ValueError("Provide a non-negative electricity price in USD/kWh.")
        library = Path(os.environ.get("FLOPPY_LIBRARY", CACHE)).resolve()
        samples = ROOT / "playtest" / "samples"
        studio = Studio(root=library, rate=rate, samples=samples)

    @asynccontextmanager
    async def lifetime(app):
        yield
        await studio.close()

    app = FastAPI(title="Infinite Floppy Studio", openapi_url=None, lifespan=lifetime)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and origin != f"http://{request.headers.get('host')}":
            return JSONResponse(
                {"detail": "Open the local studio to write a disk."}, status_code=403
            )
        if request.method == "POST":
            if (
                request.headers.get("content-type", "").split(";")[0]
                != "application/json"
            ):
                return JSONResponse({"detail": "Send a JSON request."}, status_code=415)
            length = request.headers.get("content-length", "")
            if not length.isdecimal() or int(length) > 16384:
                return JSONResponse(
                    {"detail": "The prompt is too long."}, status_code=413
                )
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        policy = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; "
        if hasattr(request.state, "entry"):
            # Only the bundled player runs. Ajv compiles the fixed M1 schema at startup.
            policy += "img-src data:; font-src data:; style-src 'unsafe-inline'; "
            policy += f"script-src 'sha256-{request.state.entry}' 'unsafe-eval'"
        else:
            policy += "img-src 'self' data:; font-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'"
        response.headers["Content-Security-Policy"] = policy
        return response

    notices = b"\n".join(
        (ROOT / file).read_bytes()
        for file in (
            "LICENSE",
            "CONTENT-LICENSE.md",
            "TRADEMARKS.md",
            "THIRD-PARTY-NOTICES.md",
        )
    )

    @app.get("/licenses.txt")
    async def licenses():
        fonts = [
            (FONTS / font / "LICENSE").read_bytes()
            for font in ("jersey-15", "press-start-2p")
        ]
        return Response(b"\n".join([notices, *fonts]), media_type="text/plain")

    @app.get("/")
    async def page():
        return FileResponse(WEB / "index.html")

    @app.get("/assets/{name}")
    async def static(name: str):
        if name in ("studio.png", "studio.css", "studio.js"):
            return FileResponse(WEB / name)
        if name in ("jersey-15", "press-start-2p"):
            return FileResponse(
                FONTS / name / "files" / (name + "-latin-400-normal.woff2"),
                media_type="font/woff2",
            )
        if name == "floppy.svg":
            return FileResponse(ROOT / "apps/player/src/floppy.svg")
        raise HTTPException(404)

    @app.get("/api/studio")
    async def library():
        disks = []
        for path in (
            path for root in studio.shelves() for path in root.glob("*/receipt.json")
        ):
            try:
                if path.is_symlink() or path.parent.is_symlink():
                    continue
                meta = json.loads(path.read_text(encoding="utf-8"))
                if (
                    meta["status"] != "ready"
                    or meta["id"] != path.parent.name
                    or studio.disk(meta["id"]) != path.parent
                    or (path.parent / "assets").is_symlink()
                    or (path.parent / "assets/box.png").is_symlink()
                    or not (path.parent / "assets/box.png").is_file()
                ):
                    continue
                disk = {
                    k: meta[k] for k in ("id", "title", "created", "elapsed_seconds")
                }
                disk["sample"] = path.parent.parent == studio.samples
                if "freedom" in meta:
                    disk["freedom"] = meta["freedom"]
                # The measured examples predate genre in the receipt.
                if "genre" in meta:
                    disk["genre"] = meta["genre"]
                else:
                    manifest = path.parent / "game.json"
                    if manifest.is_symlink():
                        continue
                    data = json.loads(manifest.read_text(encoding="utf-8"))
                    disk["genre"] = data["presentation"]["genre"]
                disks.append(disk)
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return dict(
            disks=sorted(disks, key=lambda d: d["created"], reverse=True),
            active=studio.active.status["id"] if studio.active else None,
            examples=BRIEFS,
            installed=SERVER.is_file()
            and all((MODELS / name).is_file() for name in HASHES),
        )

    @app.post("/api/jobs", status_code=202)
    async def generate(brief: Brief):
        try:
            job = studio.submit(brief.prompt, brief.seed, freedom=brief.freedom)
        except Busy:
            raise HTTPException(
                409, "The drive is busy. Finish or cancel the current disk first."
            )
        except OSError:
            raise HTTPException(
                503, "The disk library is unavailable. Check storage and permissions."
            )
        return job.snapshot()

    @app.get("/api/jobs/{identifier}")
    async def status(identifier: str):
        result = studio.get(disk_id(identifier))
        if not result:
            raise HTTPException(404, "Unknown generation.")
        return result

    @app.post("/api/jobs/{identifier}/cancel", status_code=202)
    async def cancel(identifier: str):
        if not studio.active or studio.active.status["id"] != disk_id(identifier):
            raise HTTPException(409, "This generation is no longer active.")
        studio.active.cancel.set()
        return dict(cancelling=True)

    @app.get("/disks/{identifier}/cover.png")
    async def cover(identifier: str):
        folder = studio.disk(disk_id(identifier))
        if folder is None:
            raise HTTPException(404)
        file = folder / "assets" / "box.png"
        if file.parent.is_symlink() or file.is_symlink() or not file.is_file():
            raise HTTPException(404)
        return FileResponse(file)

    def published(identifier: str):
        folder = studio.disk(disk_id(identifier))
        if not folder:
            raise HTTPException(404)
        meta = studio.get(identifier)
        if not meta or meta.get("status") != "ready":
            raise HTTPException(404)
        name = (
            re.sub("[^A-Za-z0-9-]+", "-", meta["title"]).strip("-") or "Infinite-Floppy"
        )
        return folder, name

    @app.get("/disks/{identifier}/package.zip")
    def package(identifier: str):
        # Include the data, declared plates and trusted project notices.
        # Prompts, receipts, QA answers, worker output and JS stay out.
        folder, name = published(identifier)
        manifest = folder / "game.json"
        if (
            not manifest.is_file()
            or manifest.is_symlink()
            or (folder / "assets").is_symlink()
        ):
            raise HTTPException(404)
        data = manifest.read_bytes()
        scenes = json.loads(data)["assets"]["scenes"]
        content = io.BytesIO()
        with ZipFile(content, "w") as archive:
            archive.writestr("game.json", data)
            for path in sorted({scene["file"] for scene in scenes.values()}):
                if not re.fullmatch(r"assets/[a-z_]+\.png", path):
                    raise HTTPException(404)
                image = folder / path
                if not image.is_file() or image.is_symlink():
                    raise HTTPException(404)
                archive.writestr(path, image.read_bytes())
            archive.writestr("LICENSES.txt", notices)
        return Response(
            content.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{name}.zip"'},
        )

    @app.get("/disks/{identifier}/play.html")
    async def player(identifier: str, request: Request, download: bool = False):
        folder, name = published(identifier)
        html = (folder / "play.html").read_bytes()
        _, _, script = html.partition(b'<script type="module">')
        entry, closer, _ = script.partition(b"</script>")
        if not entry or not closer:
            raise HTTPException(404)
        request.state.entry = base64.b64encode(hashlib.sha256(entry).digest()).decode()
        # Bring pre-license shelf exports up to date without rewriting the
        # user's saved file, executable script or existing dependency notices.
        marker = b'<script type="text/plain" id="licenses">'
        if marker + b"# Licenses" in html:
            escaped = notices.replace(b"</script", b"<\\/script")
            html = html.replace(marker, marker + escaped + b"\n", 1)
        headers = (
            {"Content-Disposition": f'attachment; filename="{name}.html"'}
            if download
            else {}
        )
        return Response(html, media_type="text/html", headers=headers)

    return app
