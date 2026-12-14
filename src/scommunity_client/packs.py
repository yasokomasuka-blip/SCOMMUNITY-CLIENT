"""Shader ve resource pack yönetimi."""

from __future__ import annotations

import shutil
import webbrowser
from pathlib import Path

KINDS = {"shader": "shaderpacks", "resourcepack": "resourcepacks"}
DISABLED = ".disabled"


class PackManager:
    def __init__(self, game_dir: Path):
        self.game_dir = game_dir

    def folder(self, kind: str) -> Path:
        path = self.game_dir / KINDS[kind]
        path.mkdir(parents=True, exist_ok=True)
        return path

    def list(self, kind: str) -> list[tuple[str, bool]]:
        result = []
        for path in sorted(self.folder(kind).iterdir()):
            if path.is_dir():
                continue
            name = path.name
            if name.endswith(DISABLED):
                if name[:-len(DISABLED)].endswith((".zip", ".jar")):
                    result.append((name, False))
            elif name.endswith((".zip", ".jar")):
                result.append((name, True))
        return result

    def add(self, kind: str, source: str | Path) -> str:
        source = Path(source)
        if not source.is_file():
            raise ValueError("Dosya bulunamadı.")
        if source.suffix.lower() not in (".zip", ".jar"):
            raise ValueError("Sadece .zip veya .jar paketler desteklenir.")
        target = self.folder(kind) / source.name
        if target.exists():
            raise ValueError("Bu paket zaten var.")
        shutil.copy2(source, target)
        return target.name

    def toggle(self, kind: str, name: str) -> str:
        path = self.folder(kind) / name
        if not path.exists():
            raise ValueError("Paket bulunamadı.")
        if name.endswith(DISABLED):
            target = self.folder(kind) / name[:-len(DISABLED)]
        else:
            target = self.folder(kind) / (name + DISABLED)
        if target.exists():
            raise ValueError("Hedef isim zaten var.")
        return path.rename(target).name

    def remove(self, kind: str, name: str) -> None:
        (self.folder(kind) / name).unlink(missing_ok=True)

    def open(self, kind: str) -> None:
        webbrowser.open("file:///" + str(self.folder(kind)).replace("\\", "/"))
