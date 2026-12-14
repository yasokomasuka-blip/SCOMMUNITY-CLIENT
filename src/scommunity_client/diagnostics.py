"""Ortam ve kurulum durumu raporu."""

from __future__ import annotations

import platform
import sys

import psutil

from .config import APP_VERSION, Paths, Settings
from .installer import Installer
from .launcher import find_java, java_major
from .mods import ModManager


def collect(paths: Paths, settings: Settings) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = [
        ("Uygulama", f"SCommunity Client v{APP_VERSION}"),
        ("Python", sys.version.split()[0]),
        ("Platform", platform.platform()),
        ("CPU", f"{psutil.cpu_count()} çekirdek"),
        ("RAM", f"{psutil.virtual_memory().total // (1024 ** 3)} GB"),
        ("Veri dizini", str(paths.root)),
        ("Oyun dizini", str(paths.game_dir)),
        ("Client ID", "Ayarlı" if settings.resolved_client_id() else "Eksik"),
    ]
    try:
        java = find_java(settings.java_path)
        rows.append(("Java", f"{java} · sürüm {java_major(java) or 'bilinmiyor'}"))
    except Exception as exc:  # noqa: BLE001
        rows.append(("Java", f"Bulunamadı: {exc}"))

    installed = [
        folder.name
        for folder in paths.versions_dir.glob("*")
        if folder.is_dir() and Installer(paths).is_installed(folder.name)
    ]
    rows.append(("Kurulu sürümler", ", ".join(installed) or "Yok"))
    rows.append(("Mod sayısı", str(len(ModManager(paths.game_dir).list()))))
    rows.append(("Manifest önbelleği", "Var" if paths.manifest_file.is_file() else "Yok"))
    return rows
