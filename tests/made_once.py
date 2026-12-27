"""One folder of test material for all workers of pytest-xdist: the first worker makes it, the others wait for it."""
from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path


def made_once(factory, name: str, make: Callable[[Path], None], *, seconds: float = 240) -> Path:
    """The folder `name` of this test run, filled by make(folder) exactly once."""
    base = factory.getbasetemp()
    base = base.parent if base.name.startswith("popen-") else base
    folder, note = base / name, base / f"{name}.txt"
    try:
        folder.mkdir()
    except FileExistsError:
        until = time.monotonic() + seconds
        while not (note.is_file() and note.read_text(encoding="utf-8")):
            if time.monotonic() > until:
                raise TimeoutError(f"{name}: the other worker did not finish it") from None
            time.sleep(.2)
        if (said := note.read_text(encoding="utf-8")) != "made":
            raise RuntimeError(f"{name}: {said}") from None
        return folder
    try:
        make(folder)
    except BaseException as error:
        note.write_text(f"failed in another worker: {error!r}"[:900], encoding="utf-8")
        raise
    note.write_text("made", encoding="utf-8")
    return folder
