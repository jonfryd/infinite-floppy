"""Keep model ownership sequential even when importing the ML libraries early."""

import sys
from contextlib import contextmanager
from io import StringIO
from pathlib import Path
from threading import Event

from studio import worker


def test_import_during_writing_but_load_only_after_author_exits(monkeypatch, tmp_path):
    imported = Event()
    steps = []

    @contextmanager
    def author(seed, report):
        steps.append("author loaded")
        yield object()
        steps.append("author released")

    def import_illustrator():
        steps.append("libraries imported")
        imported.set()
        return lambda: steps.append("illustrator loaded")

    def write_disk(*args):
        assert imported.wait(timeout=5)
        steps.append("story written")
        return {}

    monkeypatch.setattr(sys, "stdin", StringIO('{"seed": 1, "prompt": "A first date"}'))
    monkeypatch.setattr(sys, "argv", ["worker", str(tmp_path / "candidate")])
    monkeypatch.setattr(worker, "SERVER", Path(sys.executable))
    monkeypatch.setattr(worker, "HASHES", {})
    monkeypatch.setattr(worker, "local_author", author)
    monkeypatch.setattr(worker, "import_illustrator", import_illustrator)
    monkeypatch.setattr(worker, "write_disk", write_disk)
    monkeypatch.setattr(worker, "publish", lambda *args: steps.append("published"))
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TOKENIZERS_PARALLELISM", "false")

    worker.main()

    assert steps == [
        "author loaded",
        "libraries imported",
        "story written",
        "author released",
        "illustrator loaded",
        "published",
    ]
