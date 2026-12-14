"""Ayarlar, oturumlar ve mod listesi için yedekleme/geri yükleme."""

from __future__ import annotations

import time
import zipfile
from pathlib import Path

from .config import Paths
from .mods import ModManager

FILES = ("settings.json", "session.json", "accounts.json")


def create_backup(paths: Paths) -> Path:
    folder = paths.root / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"backup-{time.strftime('%Y%m%d-%H%M%S')}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            source = paths.root / name
            if source.is_file():
                archive.write(source, name)
        mods = ModManager(paths.game_dir).list()
        archive.writestr(
            "mods.txt",
            "\n".join(f"{name}\t{'enabled' if enabled else 'disabled'}" for name, enabled in mods),
        )
    return target


def restore_backup(paths: Paths, source: str | Path) -> int:
    restored = 0
    with zipfile.ZipFile(source) as archive:
        names = set(archive.namelist())
        for name in FILES:
            if name in names:
                (paths.root / name).write_bytes(archive.read(name))
                restored += 1
    return restored


def list_backups(paths: Paths) -> list[Path]:
    folder = paths.root / "backups"
    if not folder.exists():
        return []
    return sorted(folder.glob("backup-*.zip"), reverse=True)
