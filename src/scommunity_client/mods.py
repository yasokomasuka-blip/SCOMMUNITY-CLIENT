"""Oyun klasöründeki mod jar'larını yönetme."""

from __future__ import annotations

import shutil
from pathlib import Path

DISABLED_SUFFIX = ".disabled"
MOD_EXTENSIONS = (".jar",)


class ModManager:
    def __init__(self, game_dir: Path):
        self.mods_dir = game_dir / "mods"
        self.mods_dir.mkdir(parents=True, exist_ok=True)

    def list(self) -> list[tuple[str, bool]]:
        entries: list[tuple[str, bool]] = []
        for path in sorted(self.mods_dir.iterdir()):
            if path.is_dir():
                continue
            name = path.name
            if name.endswith(DISABLED_SUFFIX):
                if Path(name[:-len(DISABLED_SUFFIX)]).suffix.lower() in MOD_EXTENSIONS:
                    entries.append((name, False))
            elif path.suffix.lower() in MOD_EXTENSIONS:
                entries.append((name, True))
        return entries

    def add(self, source: str | Path) -> str:
        source_path = Path(source)
        if not source_path.is_file():
            raise ValueError(f"Dosya bulunamadı: {source_path}")
        if source_path.suffix.lower() not in MOD_EXTENSIONS:
            raise ValueError("Sadece .jar mod dosyaları eklenebilir.")
        target = self.mods_dir / source_path.name
        if target.exists():
            raise ValueError(f"{target.name} zaten var.")
        shutil.copy2(source_path, target)
        return target.name

    def set_enabled(self, name: str, enabled: bool) -> str:
        path = self.mods_dir / name
        if not path.exists():
            raise ValueError(f"Mod bulunamadı: {name}")
        if enabled and name.endswith(DISABLED_SUFFIX):
            target = self.mods_dir / name[:-len(DISABLED_SUFFIX)]
        elif not enabled and not name.endswith(DISABLED_SUFFIX):
            target = self.mods_dir / (name + DISABLED_SUFFIX)
        else:
            return path.name
        if target.exists():
            raise ValueError(f"{target.name} zaten var.")
        return path.rename(target).name

    def remove(self, name: str) -> None:
        path = self.mods_dir / name
        if path.is_file():
            path.unlink()

    def open_folder(self) -> None:
        import webbrowser

        webbrowser.open("file:///" + str(self.mods_dir).replace("\\", "/"))
