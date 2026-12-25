"""Copies every app's /data to /staging. SQLite goes through its own backup API: apps keep running."""

import shutil
import sqlite3
from pathlib import Path

DATA, STAGING = Path("/volumes"), Path("/staging")


def is_sqlite(path: Path) -> bool:
    with path.open("rb") as f:
        return f.read(16) == b"SQLite format 3\0"


for path in DATA.rglob("*"):
    if path.is_symlink() or not path.is_file():
        continue
    base = path.with_name(path.name[:-4])
    if path.name.endswith(("-wal", "-shm")) and base.is_file() and is_sqlite(base):
        continue  # already merged into the copy of the database
    target = STAGING / path.relative_to(DATA)
    target.parent.mkdir(parents=True, exist_ok=True)
    if is_sqlite(path):
        live, copy = sqlite3.connect(path), sqlite3.connect(target)
        live.backup(copy)
        ok = copy.execute("pragma integrity_check").fetchone()[0]
        copy.close()
        live.close()
        assert ok == "ok", f"{path}: {ok}"
    else:
        shutil.copy2(path, target)
    print(target.relative_to(STAGING), target.stat().st_size)
