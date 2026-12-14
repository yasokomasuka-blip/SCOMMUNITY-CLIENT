"""HTTP yardımcıları: JSON istekleri ve SHA-1 doğrulamalı indirmeler."""

from __future__ import annotations

import hashlib
import json
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Iterable, Mapping

Progress = Callable[[int, int], None]


class HttpError(Exception):
    def __init__(self, status: int, message: str, url: str):
        super().__init__(f"HTTP {status}: {message} ({url})")
        self.status = status
        self.message = message
        self.url = url


class NetworkError(Exception):
    pass


def request(
    method: str,
    url: str,
    *,
    form: Mapping[str, str] | None = None,
    json_body: Mapping[str, object] | None = None,
    headers: Mapping[str, str] | None = None,
    timeout: float = 30.0,
) -> dict:
    """JSON döndüren bir HTTP isteği yapar. Hata gövdesi HttpError içinde taşınır."""
    data: bytes | None = None
    request_headers = dict(headers or {})
    request_headers.setdefault("Accept", "application/json")
    request_headers.setdefault("User-Agent", "SCommunityClient/0.10")

    if form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
        request_headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        request_headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=request_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            payload = response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise HttpError(exc.code, body, url) from exc
    except urllib.error.URLError as exc:
        raise NetworkError(str(exc.reason)) from exc

    try:
        result = json.loads(payload)
    except ValueError as exc:
        raise HttpError(200, "Geçersiz JSON yanıtı", url) from exc
    return result


def get_json(url: str, **kwargs: object) -> dict:
    return request("GET", url, **kwargs)  # type: ignore[arg-type]


def post_json(url: str, body: Mapping[str, object], **kwargs: object) -> dict:
    return request("POST", url, json_body=body, **kwargs)  # type: ignore[arg-type]


def post_form(url: str, form: Mapping[str, str], **kwargs: object) -> dict:
    return request("POST", url, form=form, **kwargs)  # type: ignore[arg-type]


def _sha1(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def already_valid(dest: Path, *, sha1: str | None, size: int | None) -> bool:
    if not dest.is_file():
        return False
    if sha1:
        return _sha1(dest) == sha1
    if size is not None:
        return dest.stat().st_size == size
    return True


def download(
    url: str,
    dest: Path,
    *,
    sha1: str | None = None,
    size: int | None = None,
    progress: Progress | None = None,
    timeout: float = 60.0,
    pause=None,
    cancel=None,
    speed=None,
    resume: bool = True,
) -> Path:
    """Dosyayı indirir, doğrular ve yerine koyar; duraklatma/iptal/devam destekler."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if already_valid(dest, sha1=sha1, size=size):
        if progress:
            progress(size or dest.stat().st_size, size or dest.stat().st_size)
        return dest

    temp = dest.with_name(dest.name + ".part")
    for attempt in range(3):
        try:
            resume_from = temp.stat().st_size if (resume and temp.is_file()) else 0
            headers = {"User-Agent": "SCommunityClient/0.10"}
            if resume_from:
                headers["Range"] = f"bytes={resume_from}-"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as response:
                accepted = getattr(response, "status", 200) == 206
                if not accepted:
                    resume_from = 0
                total = int(response.headers.get("Content-Length") or 0)
                if accepted:
                    total += resume_from
                downloaded = resume_from
                last = time.time()
                last_bytes = downloaded
                with temp.open("ab" if accepted else "wb") as handle:
                    while True:
                        if pause is not None and pause.is_set():
                            time.sleep(0.2)
                            continue
                        if cancel is not None and cancel.is_set():
                            raise NetworkError("İndirme iptal edildi.")
                        chunk = response.read(256 * 1024)
                        if not chunk:
                            break
                        handle.write(chunk)
                        downloaded += len(chunk)
                        if progress:
                            progress(downloaded, total)
                        if speed:
                            now = time.time()
                            if now - last >= 1:
                                speed(max(0, downloaded - last_bytes) / (now - last))
                                last, last_bytes = now, downloaded
            if sha1 and _sha1(temp) != sha1:
                raise NetworkError(f"SHA-1 uyuşmazlığı: {url}")
            if size is not None and temp.stat().st_size != size:
                raise NetworkError(f"Beklenen boyut uyuşmadı: {url}")
            shutil.move(str(temp), str(dest))
            return dest
        except (urllib.error.URLError, NetworkError, OSError) as exc:
            if cancel is None or not cancel.is_set():
                temp.unlink(missing_ok=True)
            if cancel is not None and cancel.is_set():
                raise NetworkError("İndirme iptal edildi.") from exc
            if attempt == 2:
                raise NetworkError(f"İndirme başarısız: {url} — {exc}") from exc
            time.sleep(1 + attempt)
    return dest  # pragma: no cover


def fetch_json_cached(
    url: str, dest: Path, *, sha1: str | None = None, timeout: float = 30.0, force: bool = False
) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and not force:
        try:
            return json.loads(dest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    data = get_json(url, timeout=timeout)
    dest.write_text(json.dumps(data), encoding="utf-8")
    if sha1 and _sha1(dest) != sha1:
        dest.unlink(missing_ok=True)
        raise NetworkError(f"Meta veri SHA-1 uyuşmazlığı: {url}")
    return data


def iter_with_limit(items: Iterable, limit: int) -> Iterable:
    """Küçük yardımcı: sonsuz olmayan bir yineleyiciyi sınırlar."""
    for index, item in enumerate(items):
        if index >= limit:
            return
        yield item
