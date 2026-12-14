"""Forge ve Fabric profil kurulumu (resmi API'ler)."""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Callable

from .config import Paths, Settings
from .http import HttpError, NetworkError, download, get_json
from .installer import Installer
from .launcher import find_java
from .metadata import VersionManifest, load_manifest, load_version, merge_versions

FABRIC_LOADERS = "https://meta.fabricmc.net/v2/versions/loader/{mc}"
FABRIC_PROFILE = "https://meta.fabricmc.net/v2/versions/loader/{mc}/{loader}/profile/json"
FORGE_PROMOS = "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json"
FORGE_INSTALLER = (
    "https://maven.minecraftforge.net/net/minecraftforge/forge/"
    "{mc}-{forge}/forge-{mc}-{forge}-installer.jar"
)
QUILT_LOADERS = "https://meta.quiltmc.org/v3/versions/loader/{mc}"
QUILT_PROFILE = "https://meta.quiltmc.org/v3/versions/loader/{mc}/{loader}/profile/json"
NEO_LATEST = (
    "https://maven.neoforged.net/api/maven/latest/version/releases/{group}?filter={filter}"
)
NEO_INSTALLER = "https://maven.neoforged.net/releases/{group}/{version}/{artifact}-{version}-installer.jar"

MOD_SOURCES = [
    ("Modrinth", "https://modrinth.com/mods"),
    ("CurseForge", "https://www.curseforge.com/minecraft/mc-mods"),
    ("Fabric Mods", "https://fabricmc.net/use/"),
    ("Forge Files", "https://files.minecraftforge.net/net/minecraftforge/forge/"),
]

Progress = Callable[[str, int, int], None]


class LoaderError(Exception):
    pass


def fabric_loaders(mc_version: str) -> list[str]:
    try:
        data = get_json(FABRIC_LOADERS.format(mc=mc_version), timeout=20)
    except (HttpError, NetworkError) as exc:
        raise LoaderError(f"Fabric listesi alınamadı: {exc}") from exc
    result: list[str] = []
    if isinstance(data, list):
        for entry in data:
            version = (entry.get("loader") or {}).get("version") if isinstance(entry, dict) else None
            if version and version not in result:
                result.append(str(version))
    return result


def forge_version(mc_version: str, recommended: bool = True) -> str:
    try:
        data = get_json(FORGE_PROMOS, timeout=20)
    except (HttpError, NetworkError) as exc:
        raise LoaderError(f"Forge listesi alınamadı: {exc}") from exc
    promos = data.get("promos", {})
    key = f"{mc_version}-recommended" if recommended else f"{mc_version}-latest"
    version = promos.get(key) or promos.get(f"{mc_version}-latest")
    if not version:
        raise LoaderError(f"{mc_version} için Forge sürümü bulunamadı.")
    return str(version)


def quilt_loaders(mc_version: str) -> list[str]:
    try:
        data = get_json(QUILT_LOADERS.format(mc=mc_version), timeout=20)
    except (HttpError, NetworkError) as exc:
        raise LoaderError(f"Quilt listesi alınamadı: {exc}") from exc
    result: list[str] = []
    if isinstance(data, list):
        for entry in data:
            version = (entry.get("loader") or {}).get("version") if isinstance(entry, dict) else None
            if version and version not in result:
                result.append(str(version))
    return result


def _neo_target(mc_version: str) -> tuple[str, str, str]:
    if mc_version == "1.20.1":
        return "net/neoforged/forge", "20.1.", "forge"
    if mc_version.startswith("1."):
        return "net/neoforged/neoforge", mc_version[2:] + ".", "neoforge"
    return "net/neoforged/neoforge", mc_version + ".", "neoforge"


def neoforge_version(mc_version: str) -> str:
    group, filter_text, _ = _neo_target(mc_version)
    try:
        data = get_json(
            NEO_LATEST.format(group=group, filter=filter_text), timeout=20
        )
    except (HttpError, NetworkError) as exc:
        raise LoaderError(f"NeoForge sürümü alınamadı: {exc}") from exc
    version = data.get("version")
    if not version:
        raise LoaderError(f"{mc_version} için NeoForge bulunamadı.")
    return str(version)


def install_fabric(
    paths: Paths,
    mc_version: str,
    loader_version: str,
    manifest: VersionManifest,
    on_progress: Progress | None = None,
) -> str:
    parent = manifest.find(mc_version)
    if parent is None:
        raise LoaderError(f"Sürüm bulunamadı: {mc_version}")
    source_jar = paths.version_jar(mc_version)
    if not source_jar.is_file():
        raise LoaderError(f"Önce {mc_version} sürümünü kurmalısın.")

    try:
        profile = get_json(
            FABRIC_PROFILE.format(mc=mc_version, loader=loader_version), timeout=30
        )
    except (HttpError, NetworkError) as exc:
        raise LoaderError(f"Fabric profili alınamadı: {exc}") from exc
    child_id = str(profile.get("id") or f"fabric-loader-{loader_version}-{mc_version}")
    merged = merge_versions(load_version(paths, parent), profile)

    folder = paths.version_dir(child_id)
    folder.mkdir(parents=True, exist_ok=True)
    target_jar = paths.version_jar(child_id)
    if not target_jar.is_file():
        shutil.copy2(source_jar, target_jar)
    paths.version_json(child_id).write_text(json.dumps(merged, indent=2), encoding="utf-8")

    Installer(paths).install_custom(child_id, merged, on_progress)
    return child_id


def install_forge(
    paths: Paths,
    mc_version: str,
    forge: str,
    settings: Settings,
    manifest: VersionManifest,
    on_progress: Progress | None = None,
) -> str:
    parent = manifest.find(mc_version)
    if parent is None:
        raise LoaderError(f"Sürüm bulunamadı: {mc_version}")
    if not paths.version_jar(mc_version).is_file():
        raise LoaderError(f"Önce {mc_version} sürümünü kurmalısın.")

    java = find_java(settings.java_path)
    url = FORGE_INSTALLER.format(mc=mc_version, forge=forge)
    installer_path = paths.root / "cache" / "forge" / f"forge-{mc_version}-{forge}-installer.jar"
    try:
        download(url, installer_path, timeout=120)
    except NetworkError as exc:
        raise LoaderError(str(exc)) from exc
    if on_progress:
        on_progress("Forge indirildi", 1, 2)

    try:
        result = subprocess.run(
            [java, "-jar", str(installer_path), "--installClient", str(paths.root)],
            capture_output=True,
            text=True,
            timeout=900,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise LoaderError(f"Forge kurucusu çalıştırılamadı: {exc}") from exc
    if result.returncode != 0:
        raise LoaderError(f"Forge kurulumu başarısız: {result.stderr.strip()[:400]}")
    if on_progress:
        on_progress("Forge kuruldu", 2, 2)

    candidates = sorted(
        folder.name
        for folder in paths.versions_dir.glob(f"{mc_version}-forge-*")
        if folder.is_dir()
    )
    if not candidates:
        raise LoaderError("Forge sürüm dizini oluşturulamadı.")
    child_id = candidates[-1]
    if not paths.installed_file(child_id).exists():
        paths.installed_file(child_id).write_text(
            json.dumps({"id": child_id, "loader": True}), encoding="utf-8"
        )
    source_jar = paths.version_jar(mc_version)
    target_jar = paths.version_jar(child_id)
    if not target_jar.is_file() and source_jar.is_file():
        shutil.copy2(source_jar, target_jar)
    return child_id


def install_quilt(
    paths: Paths,
    mc_version: str,
    loader_version: str,
    manifest: VersionManifest,
    on_progress: Progress | None = None,
) -> str:
    parent = manifest.find(mc_version)
    if parent is None:
        raise LoaderError(f"Sürüm bulunamadı: {mc_version}")
    source_jar = paths.version_jar(mc_version)
    if not source_jar.is_file():
        raise LoaderError(f"Önce {mc_version} sürümünü kurmalısın.")
    try:
        profile = get_json(QUILT_PROFILE.format(mc=mc_version, loader=loader_version), timeout=30)
    except (HttpError, NetworkError) as exc:
        raise LoaderError(f"Quilt profili alınamadı: {exc}") from exc
    child_id = str(profile.get("id") or f"quilt-loader-{loader_version}-{mc_version}")
    merged = merge_versions(load_version(paths, parent), profile)
    folder = paths.version_dir(child_id)
    folder.mkdir(parents=True, exist_ok=True)
    target_jar = paths.version_jar(child_id)
    if not target_jar.is_file():
        shutil.copy2(source_jar, target_jar)
    paths.version_json(child_id).write_text(json.dumps(merged, indent=2), encoding="utf-8")
    Installer(paths).install_custom(child_id, merged, on_progress)
    return child_id


def install_neoforge(
    paths: Paths,
    mc_version: str,
    neo_version: str,
    settings: Settings,
    manifest: VersionManifest,
    on_progress: Progress | None = None,
) -> str:
    if manifest.find(mc_version) is None:
        raise LoaderError(f"Sürüm bulunamadı: {mc_version}")
    if not paths.version_jar(mc_version).is_file():
        raise LoaderError(f"Önce {mc_version} sürümünü kurmalısın.")
    group, _, artifact = _neo_target(mc_version)
    java = find_java(settings.java_path)
    url = NEO_INSTALLER.format(group=group, version=neo_version, artifact=artifact)
    installer_path = paths.root / "cache" / "forge" / f"neoforge-{neo_version}-installer.jar"
    try:
        download(url, installer_path, timeout=120)
    except NetworkError as exc:
        raise LoaderError(str(exc)) from exc
    if on_progress:
        on_progress("NeoForge indirildi", 1, 2)
    try:
        result = subprocess.run(
            [java, "-jar", str(installer_path), "--installClient", str(paths.root)],
            capture_output=True, text=True, timeout=900,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise LoaderError(f"NeoForge kurucusu çalıştırılamadı: {exc}") from exc
    if result.returncode != 0:
        raise LoaderError(f"NeoForge kurulumu başarısız: {result.stderr.strip()[:400]}")
    if on_progress:
        on_progress("NeoForge kuruldu", 2, 2)
    candidates = sorted(
        folder.name for folder in paths.versions_dir.glob(f"*{artifact}*") if folder.is_dir()
    )
    if not candidates:
        raise LoaderError("NeoForge sürüm dizini oluşturulamadı.")
    child_id = candidates[-1]
    if not paths.installed_file(child_id).exists():
        paths.installed_file(child_id).write_text(
            json.dumps({"id": child_id, "loader": True}), encoding="utf-8"
        )
    source_jar = paths.version_jar(mc_version)
    target_jar = paths.version_jar(child_id)
    if not target_jar.is_file() and source_jar.is_file():
        shutil.copy2(source_jar, target_jar)
    return child_id
