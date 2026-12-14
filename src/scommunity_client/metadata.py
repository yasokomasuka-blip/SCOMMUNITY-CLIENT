"""Mojang sürüm manifestosu, sürüm JSON'u ve asset index erişimi."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Iterator

from .config import Paths
from .http import fetch_json_cached

MANIFEST_URL = "https://launchermeta.mojang.com/mc/game/version_manifest_v2.json"


@dataclass(frozen=True)
class VersionInfo:
    id: str
    type: str
    url: str
    time: str
    release_time: str
    sha1: str = ""


class VersionManifest:
    def __init__(self, data: dict):
        self.latest_release: str = data.get("latest", {}).get("release", "")
        self.latest_snapshot: str = data.get("latest", {}).get("snapshot", "")
        self.versions: list[VersionInfo] = []
        for item in data.get("versions", []):
            self.versions.append(
                VersionInfo(
                    id=item["id"],
                    type=item.get("type", "release"),
                    url=item["url"],
                    time=item.get("time", ""),
                    release_time=item.get("releaseTime", ""),
                    sha1=item.get("sha1", ""),
                )
            )

    def find(self, version_id: str) -> VersionInfo | None:
        return next((v for v in self.versions if v.id == version_id), None)

    def ids(self, include_snapshots: bool = False) -> list[str]:
        return [
            v.id
            for v in self.versions
            if include_snapshots or v.type == "release"
        ]


def load_manifest(paths: Paths, max_age: float = 86400) -> VersionManifest:
    cache = paths.manifest_file
    stale = not cache.is_file() or (time.time() - cache.stat().st_mtime) > max_age
    data = fetch_json_cached(MANIFEST_URL, cache, force=stale)
    return VersionManifest(data)


def merge_versions(parent: dict, child: dict) -> dict:
    """`inheritsFrom` kullanan Forge/Fabric profillerini ana sürümle birleştirir."""
    merged = dict(parent)
    merged.update({key: value for key, value in child.items() if key not in ("libraries", "arguments")})
    merged["id"] = child.get("id", parent.get("id", ""))
    merged["libraries"] = list(parent.get("libraries", [])) + list(child.get("libraries", []))
    parent_args = parent.get("arguments") or {}
    child_args = child.get("arguments") or {}
    merged["arguments"] = {
        key: list(parent_args.get(key, [])) + list(child_args.get(key, []))
        for key in ("jvm", "game")
    }
    return merged


def load_version(paths: Paths, info: VersionInfo) -> dict:
    data = fetch_json_cached(info.url, paths.version_json(info.id), sha1=info.sha1)
    parent_id = data.get("inheritsFrom")
    if parent_id:
        manifest = load_manifest(paths)
        parent_info = manifest.find(parent_id)
        if parent_info:
            data = merge_versions(load_version(paths, parent_info), data)
    return data


def load_asset_index(paths: Paths, version_meta: dict) -> dict:
    asset = version_meta.get("assetIndex")
    if not asset or not asset.get("url"):
        return {"objects": {}}
    dest = paths.root / "cache" / "asset_indexes" / f"{asset['id']}.json"
    return fetch_json_cached(asset["url"], dest, sha1=asset.get("sha1"))


def iter_releases(manifest: VersionManifest, limit: int | None = None) -> Iterator[str]:
    for index, version_id in enumerate(manifest.ids()):
        if limit is not None and index >= limit:
            return
        yield version_id
