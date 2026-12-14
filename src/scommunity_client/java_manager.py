"""Java algılama ve sürüme göre otomatik Java indirme (Adoptium)."""

from __future__ import annotations

import os
import shutil
import urllib.request
import zipfile
from pathlib import Path

from .config import Paths
from .launcher import java_major

ADOPTIUM = (
    "https://api.adoptium.net/v3/binary/latest/{major}/ga/"
    "windows/x64/jdk/hotspot/normal/eclipse"
)


def required_java(version_meta: dict) -> int:
    return int((version_meta.get("javaVersion") or {}).get("majorVersion", 8))


def detect_java() -> list[tuple[str, int]]:
    found: dict[str, int] = {}
    candidates = []
    which = shutil.which("java")
    if which:
        candidates.append(which)
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidates.append(str(Path(java_home) / "bin" / "java.exe"))
    for base in (Path("C:/Program Files/Java"), Path("C:/Program Files/Eclipse Adoptium")):
        if base.exists():
            candidates.extend(str(p / "bin" / "java.exe") for p in base.glob("*"))
    for path in candidates:
        if os.path.isfile(path):
            major = java_major(path)
            if major:
                found[str(path)] = major
    return sorted(found.items())


def download_java(paths: Paths, major: int, on_progress=None) -> str:
    """Adoptium'dan JDK indirir, launcher veri dizinine açar."""
    target_dir = paths.root / "java" / f"jdk{major}"
    executable = target_dir / "bin" / "java.exe"
    if executable.is_file():
        return str(executable)
    cache = paths.root / "cache" / f"jdk{major}.zip"
    cache.parent.mkdir(parents=True, exist_ok=True)
    if not cache.is_file():
        url = ADOPTIUM.format(major=major)
        try:
            with urllib.request.urlopen(url, timeout=60) as response, cache.open("wb") as out:
                total = int(response.headers.get("Content-Length") or 0)
                done = 0
                while True:
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    if on_progress:
                        on_progress("Java indiriliyor", done, total)
        except OSError as exc:
            raise RuntimeError(f"Java indirilemedi: {exc}") from exc
    target_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(cache) as archive:
        for member in archive.infolist():
            parts = Path(member.filename).parts
            if len(parts) < 2:
                continue
            relative = Path(*parts[1:])
            dest = target_dir / relative
            if member.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(archive.read(member))
    if not executable.is_file():
        raise RuntimeError("Java açılamadı.")
    return str(executable)


def ensure_java(paths: Paths, version_meta: dict, configured: str, on_progress=None) -> str:
    """Sürüm için uygun Java'yı bulur, yoksa indirir."""
    required = required_java(version_meta)
    if configured and configured != "java" and os.path.isfile(configured):
        if (java_major(configured) or 0) >= required:
            return configured
    for path, major in detect_java():
        if major >= required:
            return path
    return download_java(paths, required, on_progress)
