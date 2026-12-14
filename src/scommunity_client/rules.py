"""Mojang sürüm meta verilerindeki `rules` dizilerinin değerlendirilmesi."""

from __future__ import annotations

import platform
import re
import struct
from typing import Any, Mapping, Sequence

OS_NAMES = {"win32": "windows", "darwin": "osx"}
OS_NAME = OS_NAMES.get(sys_platform := platform.system().lower(), sys_platform)
ARCH = "x86" if struct.calcsize("P") * 8 == 32 else "x64"


def _os_matches(condition: Mapping[str, Any] | None) -> bool:
    if not condition:
        return True
    name = condition.get("name")
    if name:
        if isinstance(name, str) and name.startswith("/") and name.endswith("/") and len(name) > 2:
            if not re.search(name[1:-1], OS_NAME):
                return False
        elif name != OS_NAME:
            return False
    arch = condition.get("arch")
    if arch and arch != ARCH:
        return False
    version = condition.get("version")
    if version:
        try:
            if not re.search(str(version), platform.version()):
                return False
        except re.error:
            return False
    return True


def matches(rules: Sequence[Mapping[str, Any]] | None, features: Mapping[str, bool] | None = None) -> bool:
    """Mojang kural listesi bu platform için geçerliyse True döner."""
    if not rules:
        return True
    features = features or {}
    allowed = False
    for rule in rules:
        if not _os_matches(rule.get("os")):
            continue
        feature_conditions = rule.get("features") or {}
        if any(bool(features.get(key)) is not bool(value) for key, value in feature_conditions.items()):
            continue
        allowed = rule.get("action") == "allow"
    return allowed
