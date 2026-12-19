"""Fetch only the data files needed for local generation, at pinned revisions."""

import hashlib
import os
import platform
import shutil
import tarfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / ".floppy"
MODELS = Path(os.environ.get("FLOPPY_MODELS", CACHE / "models")).resolve()
BOOK = "gemma-4-26B-A4B-it-UD-IQ4_XS.gguf"
PEN = "pixel-art-xl.safetensors"
BRUSH = "sdxl_lightning_8step_unet.safetensors"
LLAMA_BUILD = "b13514"
LLAMA_URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_BUILD}/llama-{LLAMA_BUILD}-bin-ubuntu-cuda-12.8-x64.tar.gz"
LLAMA_HASH = "436e1078de66211c8f3619500601619d92a06509da43672b8f9e0579dac883b0"
SERVER = Path(
    os.environ.get("FLOPPY_LLAMA_SERVER", CACHE / "bin" / "llama-server")
).resolve()
HASHES = {
    name: digest
    for digest, name in (
        line.split()
        for line in Path(__file__).with_name("weights.sha256").read_text().splitlines()
    )
}

SELECTOR = "laion/CLIP-ViT-B-32-laion2B-s34B-b79K"
WEIGHTS = {
    SELECTOR: (
        "1a25a446712ba5ee05982a381eed697ef9b435cf",
        [
            "model.safetensors",
            "config.json",
            "preprocessor_config.json",
            "merges.txt",
            "vocab.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
        ],
    ),
    "unsloth/gemma-4-26B-A4B-it-GGUF": (
        "c099eb48e663fd284577b04978a94ffccb261841",
        [BOOK],
    ),
    "nerijs/pixel-art-xl": ("8bf4a4d9ea283e00a51fafda8e0539f8248ea037", [PEN]),
    "ByteDance/SDXL-Lightning": ("c9a24f48e1c025556787b0c58dd67a091ece2e44", [BRUSH]),
    "stabilityai/stable-diffusion-xl-base-1.0": (
        "462165984030d82259a11f4367a4eed129e94a7b",
        [
            "model_index.json",
            "scheduler/scheduler_config.json",
            "text_encoder/config.json",
            "text_encoder/model.fp16.safetensors",
            "text_encoder_2/config.json",
            "text_encoder_2/model.fp16.safetensors",
            "unet/config.json",
            "vae/config.json",
            "vae/diffusion_pytorch_model.fp16.safetensors",
            *[
                f"{folder}/{name}"
                for folder in ("tokenizer", "tokenizer_2")
                for name in (
                    "merges.txt",
                    "special_tokens_map.json",
                    "tokenizer_config.json",
                    "vocab.json",
                )
            ],
        ],
    ),
}


def sources():
    for repo, (revision, names) in WEIGHTS.items():
        for name in names:
            local = "sdxl/" + name if repo.startswith("stabilityai/") else name
            if repo == SELECTOR:
                local = "selector/" + name
            yield local, f"https://huggingface.co/{repo}/resolve/{revision}/{name}"


def fetch(file, url, expected):
    file.parent.mkdir(parents=True, exist_ok=True)
    temp = file.with_suffix(file.suffix + ".part")
    if not file.exists():
        for attempt in range(3):
            try:
                print("Downloading", file.name, flush=True)
                with (
                    urllib.request.urlopen(url, timeout=90) as response,
                    temp.open("wb") as stream,
                ):
                    shutil.copyfileobj(response, stream, length=1 << 20)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
    src = file if file.exists() else temp
    with src.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != expected:
        raise ValueError(
            f"{src.name} failed SHA-256 verification. Check the file at {src}."
        )
    if src == temp:
        temp.replace(file)
    print("Verified", file.name, flush=True)


def download(entry):
    name, url = entry
    fetch(MODELS / name, url, HASHES[name])


def install_server():
    if "FLOPPY_LLAMA_SERVER" in os.environ:
        if not SERVER.is_file():
            raise FileNotFoundError(SERVER)
        return
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("Provide a compatible FLOPPY_LLAMA_SERVER on this platform.")
    archive = CACHE / "llama.tar.gz"
    fetch(archive, LLAMA_URL, LLAMA_HASH)
    target = CACHE / "bin"
    target.mkdir(exist_ok=True)
    with tarfile.open(archive, "r:gz") as source:
        for member in source:
            if not member.isdir():
                member.name = Path(member.name).name
                source.extract(member, target, filter="data")
    if not SERVER.is_file():
        raise FileNotFoundError(SERVER)


def main():
    install_server()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, sources()))


if __name__ == "__main__":
    main()
