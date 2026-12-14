"""Basit eklenti sistemi: plugins/*.py dosyalarında register(app) çağrılır."""

from __future__ import annotations

import importlib.util
from pathlib import Path


class PluginManager:
    def __init__(self, app, folder: Path):
        self.app = app
        self.folder = folder
        self.loaded: list[str] = []
        self.errors: list[str] = []

    def load_all(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        for path in sorted(self.folder.glob("*.py")):
            try:
                spec = importlib.util.spec_from_file_location(f"sc_plugin_{path.stem}", path)
                if spec is None or spec.loader is None:
                    continue
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                register = getattr(module, "register", None)
                if callable(register):
                    register(self.app)
                    self.loaded.append(path.name)
            except Exception as exc:  # noqa: BLE001
                self.errors.append(f"{path.name}: {exc}")
