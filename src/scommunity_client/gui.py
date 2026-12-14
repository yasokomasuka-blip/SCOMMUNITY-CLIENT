"""Basit tkinter arayüzü."""

from __future__ import annotations

import queue
import threading
import webbrowser
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

from .auth import AuthManager
from .config import Paths, default_home, load_settings, save_settings
from .installer import Installer
from .launcher import build_command, launch, redact
from .metadata import load_manifest, load_version


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("SCommunity Client 0.1.0")
        self.geometry("760x580")
        self.minsize(680, 500)

        self.paths = Paths(default_home())
        self.paths.ensure()
        self.settings = load_settings(self.paths)
        self.events: queue.Queue = queue.Queue()
        self._profile = None
        self._busy = False
        self._versions: list[tuple[str, str]] = []  # (sürüm kimliği, tür)

        self._build()
        self.after(100, self._drain_events)
        threading.Thread(target=self._load_versions, daemon=True).start()

    # ---------------- arayüz ----------------
    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(6, weight=1)

        header = ttk.Frame(self, padding=(16, 12))
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="SCommunity Client", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(
            header,
            text="Microsoft hesabınla resmi Minecraft Java Edition'ı başlat.",
            foreground="#666666",
        ).pack(anchor="w")

        options = ttk.LabelFrame(self, text="Sürüm ve ayarlar", padding=12)
        options.grid(row=1, column=0, sticky="ew", padx=16)

        ttk.Label(options, text="Sürüm:").grid(row=0, column=0, sticky="w")
        self.version_var = tk.StringVar(value=self.settings.selected_version)
        self.version_combo = ttk.Combobox(options, textvariable=self.version_var, width=26)
        self.version_combo.grid(row=0, column=1, sticky="ew", padx=(8, 4))
        ttk.Button(options, text="Yenile", command=self._refresh_versions, width=10).grid(
            row=0, column=2
        )
        self.snapshot_var = tk.BooleanVar(value=self.settings.show_snapshots)
        ttk.Checkbutton(
            options,
            text="Snapshot'ları göster",
            variable=self.snapshot_var,
            command=self._fill_combo,
        ).grid(row=0, column=3, padx=(12, 0))

        ttk.Label(options, text="Bellek (MB):").grid(row=1, column=0, sticky="w", pady=(10, 0))
        self.memory_var = tk.StringVar(value=str(self.settings.memory_mb))
        ttk.Entry(options, textvariable=self.memory_var, width=10).grid(
            row=1, column=1, sticky="w", padx=(8, 0), pady=(10, 0)
        )
        ttk.Label(options, text="Genişlik:").grid(row=1, column=2, sticky="e", pady=(10, 0))
        self.width_var = tk.StringVar(value=str(self.settings.width))
        ttk.Entry(options, textvariable=self.width_var, width=8).grid(
            row=1, column=3, sticky="w", padx=(8, 0), pady=(10, 0)
        )
        ttk.Label(options, text="Yükseklik:").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.height_var = tk.StringVar(value=str(self.settings.height))
        ttk.Entry(options, textvariable=self.height_var, width=10).grid(
            row=2, column=1, sticky="w", padx=(8, 0), pady=(8, 0)
        )
        self.fullscreen_var = tk.BooleanVar(value=self.settings.fullscreen)
        ttk.Checkbutton(options, text="Tam ekran", variable=self.fullscreen_var).grid(
            row=2, column=3, sticky="w", padx=(8, 0), pady=(8, 0)
        )
        options.columnconfigure(1, weight=1)

        account = ttk.LabelFrame(self, text="Hesap", padding=12)
        account.grid(row=2, column=0, sticky="ew", padx=16, pady=(10, 0))
        self.account_var = tk.StringVar(value="Giriş yapılmadı")
        ttk.Label(account, textvariable=self.account_var).pack(side="left")
        self.login_button = ttk.Button(account, text="Giriş Yap", command=self._login)
        self.login_button.pack(side="right", padx=(6, 0))
        self.logout_button = ttk.Button(account, text="Çıkış", command=self._logout)
        self.logout_button.pack(side="right")

        actions = ttk.Frame(self, padding=(16, 10))
        actions.grid(row=3, column=0, sticky="ew")
        self.install_button = ttk.Button(actions, text="Kur / Güncelle", command=self._install)
        self.install_button.pack(side="left", padx=(0, 8))
        self.launch_button = ttk.Button(actions, text="Oynat", command=self._play)
        self.launch_button.pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Oyun klasörü", command=self._open_folder).pack(side="left")

        status_frame = ttk.Frame(self, padding=(16, 0))
        status_frame.grid(row=4, column=0, sticky="ew")
        self.status_var = tk.StringVar(value="Hazır")
        ttk.Label(status_frame, textvariable=self.status_var).pack(side="left")
        self.progress = ttk.Progressbar(status_frame, mode="determinate", length=240)
        self.progress.pack(side="right")

        log_frame = ttk.LabelFrame(self, text="Çıktı", padding=8)
        log_frame.grid(row=5, column=0, sticky="nsew", padx=16, pady=(10, 16))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = scrolledtext.ScrolledText(log_frame, height=10, state="disabled")
        self.log.grid(row=0, column=0, sticky="nsew")

    # ---------------- yardımcılar ----------------
    def _post(self, callback) -> None:
        self.events.put(callback)

    def _drain_events(self) -> None:
        while not self.events.empty():
            try:
                callback = self.events.get_nowait()
            except queue.Empty:
                break
            callback()
        self.after(100, self._drain_events)

    def _append_log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_status(self, text: str) -> None:
        self.status_var.set(text)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        for button in (self.login_button, self.logout_button, self.install_button, self.launch_button):
            button.configure(state="disabled" if busy else "normal")

    def _run(self, target) -> None:
        if self._busy:
            return
        self._set_busy(True)

        def runner() -> None:
            try:
                target()
            except Exception as exc:  # noqa: BLE001 - kullanıcıya gösteriyoruz
                self._post(lambda: self._append_log(f"Hata: {exc}"))
                self._post(lambda: messagebox.showerror("Hata", str(exc)))
            finally:
                self._post(self._release)

        threading.Thread(target=runner, daemon=True).start()

    def _release(self) -> None:
        self._collect_settings()
        self._set_busy(False)
        self._set_status("Hazır")

    def _collect_settings(self) -> None:
        def as_int(value: str, default: int) -> int:
            try:
                return int(value)
            except (TypeError, ValueError):
                return default

        self.settings.memory_mb = max(512, min(as_int(self.memory_var.get(), 2048), 16384))
        self.settings.width = as_int(self.width_var.get(), 1280)
        self.settings.height = as_int(self.height_var.get(), 720)
        self.settings.fullscreen = self.fullscreen_var.get()
        self.settings.show_snapshots = self.snapshot_var.get()
        self.settings.selected_version = self.version_var.get()
        save_settings(self.paths, self.settings)

    def _progress(self, stage: str, done: int, total: int) -> None:
        self._set_status(f"{stage}: {done}/{total}")
        self.progress.configure(maximum=max(total, 1), value=done)

    def _selected_version(self) -> str:
        version = self.version_var.get().strip()
        if not version:
            raise ValueError("Lütfen bir sürüm seç.")
        return version

    def _show_code(self, code: str, uri: str) -> None:
        window = tk.Toplevel(self)
        window.title("Microsoft girişi")
        window.resizable(False, False)
        ttk.Label(window, text="Tarayıcıda giriş yap ve bu kodu onayla:", padding=12).pack()
        code_label = ttk.Label(window, text=code, font=("Consolas", 20, "bold"), padding=12)
        code_label.pack()
        ttk.Label(window, text=uri, foreground="#666666").pack(padx=12)
        buttons = ttk.Frame(window, padding=12)
        buttons.pack()
        ttk.Button(
            buttons,
            text="Kodu kopyala",
            command=lambda: (self.clipboard_clear(), self.clipboard_append(code)),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Tarayıcıyı aç", command=lambda: webbrowser.open(uri)).pack(
            side="left"
        )
        window.lift()

    def _auth(self) -> AuthManager:
        return AuthManager(self.paths, self.settings.resolved_client_id())

    # ---------------- işlemler ----------------
    def _load_versions(self) -> None:
        try:
            manifest = load_manifest(self.paths)
            self._versions = [(v.id, v.type) for v in manifest.versions]
            self._post(lambda: self._fill_combo(manifest.latest_release))
        except Exception as exc:  # noqa: BLE001
            self._post(lambda: self._append_log(f"Sürüm listesi alınamadı: {exc}"))

    def _fill_combo(self, latest: str = "") -> None:
        visible = [
            version_id
            for version_id, version_type in self._versions
            if self.snapshot_var.get() or version_type == "release"
        ]
        self.version_combo.configure(values=visible)
        if not self.version_var.get():
            preferred = self.settings.selected_version or latest or (visible[0] if visible else "")
            if preferred:
                self.version_var.set(preferred)

    def _refresh_versions(self) -> None:
        if self._busy:
            return
        self.paths.manifest_file.unlink(missing_ok=True)
        self._set_status("Sürüm listesi yenileniyor...")
        threading.Thread(target=self._load_versions, daemon=True).start()

    def _login(self) -> None:
        def target() -> None:
            self._post(lambda: self._set_status("Microsoft girişi bekleniyor..."))
            profile = self._auth().login(self._show_code)
            self._profile = profile
            self._post(
                lambda: (
                    self.account_var.set(f"{profile.name} · giriş yapıldı"),
                    self._append_log(f"Giriş başarılı: {profile.name} ({profile.uuid})"),
                )
            )

        self._run(target)

    def _logout(self) -> None:
        self._auth().logout()
        self._profile = None
        self.account_var.set("Giriş yapılmadı")
        self._append_log("Oturum silindi.")

    def _install(self) -> None:
        version = self._selected_version()

        def target() -> None:
            self._post(lambda: self._append_log(f"{version} kuruluyor..."))
            Installer(self.paths).install(
                version, on_progress=lambda stage, done, total: self._post(
                    lambda: self._progress(stage, done, total)
                )
            )
            self._post(lambda: self._append_log(f"{version} hazır."))

        self._run(target)

    def _play(self) -> None:
        version = self._selected_version()

        def target() -> None:
            auth = self._auth()
            profile = auth.ensure_profile(self._show_code)
            self._profile = profile
            self._post(lambda: self.account_var.set(f"{profile.name} · giriş yapıldı"))

            installer = Installer(self.paths)
            if not installer.is_installed(version):
                self._post(lambda: self._append_log(f"{version} kuruluyor..."))
                installer.install(
                    version,
                    on_progress=lambda stage, done, total: self._post(
                        lambda: self._progress(stage, done, total)
                    ),
                )

            manifest = load_manifest(self.paths)
            info = manifest.find(version)
            if info is None:
                raise ValueError(f"Sürüm bulunamadı: {version}")
            version_meta = load_version(self.paths, info)
            command = build_command(
                version_meta,
                profile,
                self.paths,
                self.settings,
                client_id=self.settings.resolved_client_id(),
            )
            self._post(lambda: self._append_log(" ".join(redact(command, profile.access_token))))
            process = launch(command, self.paths)
            self._post(lambda: self._append_log(f"Oyun başlatıldı (PID {process.pid})"))
            code = process.wait()
            self._post(lambda: self._append_log(f"Oyun kapandı (çıkış kodu {code})"))

        self._run(target)

    def _open_folder(self) -> None:
        folder = self.paths.game_dir
        folder.mkdir(parents=True, exist_ok=True)
        webbrowser.open("file:///" + str(folder).replace("\\", "/"))


def run() -> int:
    app = App()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
