"""Dizin düzeni, ayarlar ve oturum önbelleği yolları."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

APP_NAME = "SCommunity Client"
APP_VERSION = "0.10.0"
CLIENT_ID_ENV = "SCOMMUNITY_MSA_CLIENT_ID"
HOME_ENV = "SCOMMUNITY_HOME"


def default_home() -> Path:
    """Kullanıcı verilerinin tutulacağı kök dizini."""
    override = os.environ.get(HOME_ENV)
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home())
        return Path(base) / "SCommunityClient"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "SCommunityClient"
    return Path.home() / ".scommunity-client"


@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def settings_file(self) -> Path:
        return self.root / "settings.json"

    @property
    def token_file(self) -> Path:
        return self.root / "session.json"

    @property
    def manifest_file(self) -> Path:
        return self.root / "cache" / "version_manifest.json"

    @property
    def versions_dir(self) -> Path:
        return self.root / "versions"

    @property
    def libraries_dir(self) -> Path:
        return self.root / "libraries"

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"

    @property
    def game_dir(self) -> Path:
        return self.root / "game"

    def version_dir(self, version_id: str) -> Path:
        return self.versions_dir / version_id

    def version_json(self, version_id: str) -> Path:
        return self.version_dir(version_id) / f"{version_id}.json"

    def version_jar(self, version_id: str) -> Path:
        return self.version_dir(version_id) / f"{version_id}.jar"

    def natives_dir(self, version_id: str) -> Path:
        return self.version_dir(version_id) / "natives"

    def installed_file(self, version_id: str) -> Path:
        return self.version_dir(version_id) / "installed.json"

    def ensure(self) -> None:
        for directory in (
            self.root,
            self.root / "cache",
            self.versions_dir,
            self.libraries_dir,
            self.assets_dir,
            self.game_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


@dataclass
class Settings:
    msa_client_id: str = ""
    java_path: str = "java"
    memory_mb: int = 2048
    width: int = 1280
    height: int = 720
    fullscreen: bool = False
    selected_version: str = ""
    show_snapshots: bool = False
    version_type: str = APP_NAME
    appearance: str = "System"  # System / Dark / Light
    ui_scale: float = 1.0
    notifications: bool = True
    language: str = "tr"  # tr / en
    curseforge_api_key: str = ""
    jvm_profile: str = "default"  # default / performance

    def resolved_client_id(self) -> str:
        return os.environ.get(CLIENT_ID_ENV, "").strip() or self.msa_client_id.strip()


def load_settings(paths: Paths) -> Settings:
    defaults = Settings()
    try:
        raw = json.loads(paths.settings_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defaults
    if not isinstance(raw, dict):
        return defaults
    values: dict[str, Any] = {}
    for field in defaults.__dataclass_fields__:
        if field in raw and isinstance(raw[field], type(getattr(defaults, field))):
            values[field] = raw[field]
    result = Settings(**values)
    result.memory_mb = max(512, min(result.memory_mb, 16384))
    return result


def save_settings(paths: Paths, settings: Settings) -> None:
    paths.ensure()
    paths.settings_file.write_text(
        json.dumps(asdict(settings), indent=2, ensure_ascii=False), encoding="utf-8"
    )
