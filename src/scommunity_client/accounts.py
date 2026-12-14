"""Birden fazla Microsoft hesabını yerel olarak saklama."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .auth import MinecraftProfile, Session


class AccountStore:
    def __init__(self, path: Path):
        self.path = path

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("accounts"), dict):
                return data
        except (OSError, ValueError):
            pass
        return {"active": "", "accounts": {}}

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def list(self) -> list[dict]:
        data = self._read()
        return [
            {
                "uuid": uuid,
                "name": entry.get("profile", {}).get("name", "Player"),
                "active": uuid == data.get("active"),
            }
            for uuid, entry in data["accounts"].items()
        ]

    def add(self, profile: MinecraftProfile, refresh_token: str = "") -> None:
        data = self._read()
        data["accounts"][profile.uuid] = {
            "profile": asdict(profile),
            "refresh_token": refresh_token,
        }
        data["active"] = profile.uuid
        self._write(data)

    def get(self, uuid: str) -> Session | None:
        entry = self._read()["accounts"].get(uuid)
        if not entry:
            return None
        try:
            return Session(
                profile=MinecraftProfile(**entry["profile"]),
                refresh_token=entry.get("refresh_token", ""),
            )
        except (KeyError, TypeError):
            return None

    def set_active(self, uuid: str) -> None:
        data = self._read()
        data["active"] = uuid
        self._write(data)

    def remove(self, uuid: str) -> None:
        data = self._read()
        data["accounts"].pop(uuid, None)
        if data.get("active") == uuid:
            data["active"] = ""
        self._write(data)
