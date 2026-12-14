"""GitHub releases üzerinden sürüm kontrolü."""

from __future__ import annotations

import re

from .http import HttpError, NetworkError, get_json

REPOSITORY = "yasokomasuka-blip/SCOMMUNITY-CLIENT"
LATEST_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"


def version_tuple(value: str) -> tuple[int, ...]:
    numbers = re.findall(r"\d+", value)
    return tuple(int(number) for number in numbers[:4]) or (0,)


def check_latest(current: str) -> tuple[bool, str, str]:
    """(yeni sürüm var mı, sürüm etiketi, bağlantı) döner."""
    try:
        data = get_json(LATEST_URL, timeout=10)
    except (HttpError, NetworkError, ValueError):
        return False, "", ""
    tag = str(data.get("tag_name", ""))
    url = str(data.get("html_url", ""))
    if not tag:
        return False, "", ""
    return version_tuple(tag) > version_tuple(current), tag, url
