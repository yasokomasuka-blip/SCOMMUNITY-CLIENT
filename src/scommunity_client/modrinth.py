"""Modrinth ve CurseForge arama/indirme entegrasyonu."""

from __future__ import annotations

import json
import urllib.parse
from pathlib import Path

from .http import HttpError, NetworkError, download, get_json

MODRINTH_SEARCH = "https://api.modrinth.com/v2/search"
MODRINTH_VERSIONS = "https://api.modrinth.com/v2/project/{id}/version"
CURSE_SEARCH = "https://api.curseforge.com/v1/mods/search"


class ModSourceError(Exception):
    pass


def search_modrinth(query: str, loader: str, mc_version: str, limit: int = 20) -> list[dict]:
    params = urllib.parse.urlencode(
        {
            "query": query,
            "limit": limit,
            "loaders": json.dumps([loader]),
            "game_versions": json.dumps([mc_version]),
        }
    )
    try:
        data = get_json(f"{MODRINTH_SEARCH}?{params}", timeout=20)
    except (HttpError, NetworkError) as exc:
        raise ModSourceError(f"Modrinth araması başarısız: {exc}") from exc
    hits = data.get("hits") if isinstance(data, dict) else None
    return hits if isinstance(hits, list) else []


def download_modrinth(project_id: str, loader: str, mc_version: str, mods_dir: Path) -> str:
    try:
        versions = get_json(MODRINTH_VERSIONS.format(id=project_id), timeout=20)
    except (HttpError, NetworkError) as exc:
        raise ModSourceError(f"Modrinth sürümleri alınamadı: {exc}") from exc
    if not isinstance(versions, list):
        raise ModSourceError("Beklenmeyen Modrinth yanıtı.")
    for version in versions:
        loaders = version.get("loaders", [])
        versions_list = version.get("game_versions", [])
        if loader not in loaders or (versions_list and mc_version not in versions_list):
            continue
        files = version.get("files") or []
        primary = next((f for f in files if f.get("primary")), files[0] if files else None)
        if not primary:
            continue
        filename = primary["filename"]
        try:
            download(primary["url"], mods_dir / filename, sha1=primary.get("hashes", {}).get("sha1"))
        except NetworkError as exc:
            raise ModSourceError(str(exc)) from exc
        return filename
    raise ModSourceError("Uyumlu sürüm bulunamadı.")


def search_curseforge(query: str, api_key: str, limit: int = 20) -> list[dict]:
    if not api_key:
        raise ModSourceError("CurseForge için API anahtarı gerekir (Ayarlar).")
    params = urllib.parse.urlencode({"gameId": 432, "searchFilter": query, "pageSize": limit})
    try:
        data = get_json(f"{CURSE_SEARCH}?{params}", headers={"x-api-key": api_key}, timeout=20)
    except (HttpError, NetworkError) as exc:
        raise ModSourceError(f"CurseForge araması başarısız: {exc}") from exc
    items = data.get("data") if isinstance(data, dict) else None
    return items if isinstance(items, list) else []
