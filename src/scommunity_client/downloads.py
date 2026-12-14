"""Duraklatma/iptal/devam destekli indirme kuyruğu."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path

from .http import download


@dataclass
class DownloadJob:
    url: str
    dest: Path
    pause: threading.Event = field(default_factory=threading.Event)
    cancel: threading.Event = field(default_factory=threading.Event)
    status: str = "bekliyor"
    done: int = 0
    total: int = 0
    speed: float = 0.0


class DownloadManager:
    def __init__(self):
        self.jobs: list[DownloadJob] = []

    def add(self, url: str, dest: Path, sha1: str | None = None) -> DownloadJob:
        job = DownloadJob(url=url, dest=dest)
        self.jobs.append(job)

        def runner() -> None:
            try:
                download(
                    url,
                    dest,
                    sha1=sha1,
                    progress=lambda d, t: setattr(job, "done", d) or setattr(job, "total", t),
                    pause=job.pause,
                    cancel=job.cancel,
                    speed=lambda value: setattr(job, "speed", value),
                )
                job.status = "tamam"
            except Exception as exc:  # noqa: BLE001
                job.status = "iptal" if job.cancel.is_set() else f"hata: {exc}"

        threading.Thread(target=runner, daemon=True).start()
        return job
