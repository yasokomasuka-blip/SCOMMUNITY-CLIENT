"""Yerel veri dizininin hızlı bütünlük kontrolü."""

from __future__ import annotations

import json

from .config import Paths

REQUIRED_DIRS = ("cache", "versions", "libraries", "assets", "game")


def check(paths: Paths) -> list[str]:
    problems: list[str] = []
    for name in REQUIRED_DIRS:
        if not (paths.root / name).is_dir():
            problems.append(f"Eksik dizin: {name}")
    if paths.manifest_file.is_file():
        try:
            json.loads(paths.manifest_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            problems.append("Sürüm manifestosu bozuk")
    if paths.settings_file.is_file():
        try:
            json.loads(paths.settings_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            problems.append("Ayar dosyası bozuk")
    for jar in paths.versions_dir.glob("*/*.jar"):
        if jar.stat().st_size == 0:
            problems.append(f"Boş jar dosyası: {jar.name}")
    return problems
