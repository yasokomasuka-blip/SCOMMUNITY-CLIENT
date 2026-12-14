"""Sürüm jar'ı, kütüphaneler, native dosyalar ve varlıkların kurulumu."""

from __future__ import annotations

import json
import shutil
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
from typing import Callable

from .config import Paths
from .http import NetworkError, download
from .metadata import VersionInfo, VersionManifest, load_asset_index, load_manifest, load_version
from .rules import OS_NAME, matches

Progress = Callable[[str, int, int], None]  # (aşama, tamamlanan, toplam)


class InstallError(Exception):
    pass


@dataclass(frozen=True)
class DownloadTask:
    url: str
    dest: Path
    sha1: str | None = None
    size: int | None = None
    extract: dict | None = None


class Installer:
    """Resmi meta verilerden bir Minecraft sürümünü yerel dizine kurar."""

    def __init__(self, paths: Paths):
        self.paths = paths

    def is_installed(self, version_id: str) -> bool:
        return (
            self.paths.version_jar(version_id).is_file()
            and self.paths.version_json(version_id).is_file()
            and self.paths.installed_file(version_id).is_file()
        )

    def install(
        self,
        version_id: str,
        *,
        on_progress: Progress | None = None,
        manifest: VersionManifest | None = None,
    ) -> dict:
        self.paths.ensure()
        manifest = manifest or load_manifest(self.paths)
        info = manifest.find(version_id)
        if info is None:
            raise InstallError(f"Sürüm bulunamadı: {version_id}")

        version_meta = load_version(self.paths, info)
        client = version_meta.get("downloads", {}).get("client")
        if not client:
            raise InstallError(f"{version_id} için istemci indirme bağlantısı yok.")
        self._report(on_progress, "istemci", 0, 1)
        try:
            download(
                client["url"],
                self.paths.version_jar(version_id),
                sha1=client.get("sha1"),
                size=client.get("size"),
            )
        except NetworkError as exc:
            raise InstallError(str(exc)) from exc
        self._report(on_progress, "istemci", 1, 1)

        libraries = self._library_tasks(version_meta)
        self._run_tasks(libraries, "kütüphaneler", on_progress)

        asset_index = load_asset_index(self.paths, version_meta)
        assets = self._asset_tasks(asset_index)
        self._run_tasks(assets, "varlıklar", on_progress)

        native_tasks = [task for task in libraries if task.extract is not None]
        self._extract_natives(native_tasks, version_id, on_progress)

        self.paths.installed_file(version_id).write_text(
            json.dumps(
                {
                    "id": version_id,
                    "installed_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "libraries": len(libraries),
                    "assets": len(assets),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return version_meta

    def install_custom(
        self, version_id: str, version_meta: dict, on_progress: Progress | None = None
    ) -> dict:
        """Forge/Fabric gibi özel sürümlerin kütüphane ve varlıklarını kurar."""
        self.paths.ensure()
        libraries = self._library_tasks(version_meta)
        self._run_tasks(libraries, "kütüphaneler", on_progress)
        asset_index = load_asset_index(self.paths, version_meta)
        assets = self._asset_tasks(asset_index)
        self._run_tasks(assets, "varlıklar", on_progress)
        self._extract_natives([t for t in libraries if t.extract is not None], version_id, on_progress)
        self.paths.installed_file(version_id).write_text(
            json.dumps({"id": version_id, "installed_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "loader": True}),
            encoding="utf-8",
        )
        return version_meta

    def _library_tasks(self, version_meta: dict) -> list[DownloadTask]:
        tasks: dict[Path, DownloadTask] = {}
        for library in version_meta.get("libraries", []):
            if not matches(library.get("rules")):
                continue
            natives = library.get("natives") or {}
            if natives:
                classifier = natives.get(OS_NAME)
                if not classifier:
                    continue
                classifier = classifier.replace("${arch}", self._arch())
                artifact = (library.get("downloads") or {}).get(classifier)
                if not artifact:
                    continue
                extract = library.get("extract")
                if extract is None:
                    extract = {}
            else:
                artifact = (library.get("downloads") or {}).get("artifact")
                if artifact:
                    extract = None
                elif library.get("name") and library.get("url"):
                    # Fabric/Forge meta verileri bazen downloads alanı vermez.
                    path = self._maven_path(library, {})
                    dest = self.paths.libraries_dir / path
                    tasks[dest] = DownloadTask(
                        url=library["url"].rstrip("/") + "/" + path,
                        dest=dest,
                        sha1=library.get("sha1"),
                        size=library.get("size"),
                        extract=None,
                    )
                    continue
                else:
                    continue

            path = artifact.get("path") or self._maven_path(library, artifact)
            dest = self.paths.libraries_dir / path
            url = artifact.get("url") or "https://libraries.minecraft.net/" + path
            tasks[dest] = DownloadTask(
                url=url,
                dest=dest,
                sha1=artifact.get("sha1"),
                size=artifact.get("size"),
                extract=extract,
            )
        return list(tasks.values())

    def _asset_tasks(self, asset_index: dict) -> list[DownloadTask]:
        tasks: dict[Path, DownloadTask] = {}
        objects = asset_index.get("objects", {})
        for obj in objects.values():
            digest = obj.get("hash")
            if not digest:
                continue
            dest = self.paths.assets_dir / "objects" / digest[:2] / digest
            tasks[dest] = DownloadTask(
                url=f"https://resources.download.minecraft.net/{digest[:2]}/{digest}",
                dest=dest,
                sha1=digest,
                size=obj.get("size"),
            )
        return list(tasks.values())

    def _run_tasks(
        self, tasks: list[DownloadTask], stage: str, on_progress: Progress | None
    ) -> None:
        total = len(tasks)
        done = 0
        lock = threading.Lock()

        if not tasks:
            self._report(on_progress, stage, 0, 0)
            return

        self._report(on_progress, stage, 0, total)

        def work(task: DownloadTask) -> None:
            nonlocal done
            download(task.url, task.dest, sha1=task.sha1, size=task.size)
            with lock:
                done += 1
                self._report(on_progress, stage, done, total)

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(work, task) for task in tasks]
            for future in as_completed(futures):
                exc = future.exception()
                if exc is not None:
                    raise InstallError(f"İndirme başarısız ({stage}): {exc}") from exc

    def _extract_natives(
        self, tasks: list[DownloadTask], version_id: str, on_progress: Progress | None
    ) -> None:
        dest = self.paths.natives_dir(version_id)
        dest.mkdir(parents=True, exist_ok=True)
        self._report(on_progress, "native dosyalar", 0, len(tasks))
        for index, task in enumerate(tasks, start=1):
            exclude = (task.extract or {}).get("exclude", [])
            with zipfile.ZipFile(task.dest) as archive:
                for member in archive.infolist():
                    name = member.filename
                    if name.endswith("/") or _excluded(name, exclude):
                        continue
                    target = (dest / name).resolve()
                    if not str(target).startswith(str(dest.resolve())):
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(member) as source, target.open("wb") as output:
                        shutil.copyfileobj(source, output)
            self._report(on_progress, "native dosyalar", index, len(tasks))

    @staticmethod
    def _arch() -> str:
        import struct

        return "x86" if struct.calcsize("P") * 8 == 32 else "x64"

    @staticmethod
    def _maven_path(library: dict, artifact: dict) -> str:
        name = str(library.get("name", ""))
        parts = name.split(":")
        if len(parts) < 3:
            return Path(artifact.get("url", "unknown.jar")).name
        group, artifact_id, version = parts[0], parts[1], parts[2]
        classifier = parts[3] if len(parts) > 3 else ""
        suffix = f"-{classifier}" if classifier else ""
        return f"{group.replace('.', '/')}/{artifact_id}/{version}/{artifact_id}-{version}{suffix}.jar"

    @staticmethod
    def _report(on_progress: Progress | None, stage: str, done: int, total: int) -> None:
        if on_progress:
            on_progress(stage, done, total)


def _excluded(name: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if pattern.endswith("/") and (
            name.startswith(pattern) or "/" + pattern.lstrip("/") in name
        ):
            return True
        if fnmatch(name, pattern) or fnmatch(Path(name).name, pattern):
            return True
    return False
