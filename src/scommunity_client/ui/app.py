"""Ana uygulama penceresi, gezinme ve arka plan iş yönetimi."""

from __future__ import annotations

import queue
import shutil
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Callable

import customtkinter as ctk
from tkinter import filedialog

from ..accounts import AccountStore
from ..auth import AuthManager
from ..backup import create_backup, restore_backup
from ..config import APP_VERSION, Paths, default_home, load_settings, save_settings
from ..installer import Installer
from ..launcher import build_command, launch, redact
from ..metadata import load_manifest, load_version
from ..mods import ModManager
from ..updater import check_latest
from . import theme
from .pages import (
    AboutPage,
    AccountPage,
    DashboardPage,
    DiagnosticsPage,
    ModsPage,
    SettingsPage,
    VersionsPage,
)

def resource_path(relative: str) -> Path:
    """PyInstaller tek-dosya paketinde de çalışan kaynak yolu."""
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle) / relative
    return Path(__file__).resolve().parents[3] / relative


NAV = [
    ("dashboard", "Genel Bakış"),
    ("versions", "Sürümler"),
    ("mods", "Modlar"),
    ("account", "Hesap"),
    ("settings", "Ayarlar"),
    ("diagnostics", "Tanılama"),
    ("about", "Hakkında"),
]


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.paths = Paths(default_home())
        self.paths.ensure()
        self.settings = load_settings(self.paths)
        mode = self.settings.appearance if self.settings.appearance in ("Dark", "Light") else "Dark"
        ctk.set_appearance_mode(mode)
        ctk.set_default_color_theme("blue")
        ctk.set_widget_scaling(self.settings.ui_scale)
        ctk.set_window_scaling(self.settings.ui_scale)
        self.c = theme.get(mode)

        self.title(f"SCommunity Client  ·  v{APP_VERSION}")
        self.geometry("1120x740")
        self.minsize(980, 660)
        try:
            self.iconbitmap(str(resource_path("assets/icon.ico")))
        except Exception:  # noqa: BLE001
            pass

        self.events: queue.Queue = queue.Queue()
        self._profile = None
        self._busy = False
        self._game_running = False
        self._manifest = None
        self._versions: list[tuple[str, str, str]] = []
        self._log_lines: list[str] = []
        self.current_page = ""

        self._build_ui()
        self._bind_shortcuts()
        self.after(80, self._drain_events)
        self._run_task(self._bootstrap, quiet=True)

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-l>", lambda _: self.login(self.refresh_current))
        self.bind("<Control-i>", lambda _: self.pages["dashboard"]._install_selected())
        self.bind("<Control-Return>", lambda _: self.pages["dashboard"]._play_selected())
        self.bind("<Control-comma>", lambda _: self.show("settings"))
        self.bind("<F5>", lambda _: self.refresh_current())

    def refresh_current(self) -> None:
        self.pages[self.current_page].refresh()

    # ---------------- kurulum ----------------
    def _build_ui(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, width=232, corner_radius=0, fg_color=self.c["sidebar"])
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(9, weight=1)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=20, pady=(26, 22))
        logo = ctk.CTkFrame(brand, width=46, height=46, corner_radius=13, fg_color=self.c["accent"])
        logo.pack(side="left")
        logo.pack_propagate(False)
        ctk.CTkLabel(
            logo, text="SC", font=theme.font(17, "bold"), text_color=self.c["accent_text"]
        ).place(relx=0.5, rely=0.5, anchor="center")
        title_box = ctk.CTkFrame(brand, fg_color="transparent")
        title_box.pack(side="left", padx=(12, 0))
        ctk.CTkLabel(
            title_box, text="SCommunity", font=theme.font(15, "bold"), text_color=self.c["text"]
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box, text=f"Client  v{APP_VERSION}", font=theme.font(11), text_color=self.c["muted"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            sidebar, text="MENÜ", font=theme.font(10, "bold"), text_color=self.c["muted"]
        ).grid(row=1, column=0, sticky="w", padx=26, pady=(4, 8))

        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        for index, (key, label) in enumerate(NAV, start=2):
            button = ctk.CTkButton(
                sidebar,
                text=label,
                height=42,
                anchor="w",
                fg_color="transparent",
                hover_color=self.c["card_alt"],
                text_color=self.c["muted"],
                font=theme.font(13, "bold"),
                command=lambda item=key: self.show(item),
            )
            button.grid(row=index, column=0, sticky="ew", padx=14, pady=3)
            self.nav_buttons[key] = button

        ctk.CTkLabel(
            sidebar,
            text="Resmi Mojang servisleri kullanılır.\nBu proje Mojang ile bağlantılı değildir.",
            font=theme.font(10),
            text_color=self.c["muted"],
            justify="left",
        ).grid(row=9, column=0, sticky="sw", padx=22, pady=(0, 22))

        main = ctk.CTkFrame(self, corner_radius=0, fg_color=self.c["bg"])
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=1)

        self.pages = {
            "dashboard": DashboardPage(main, self),
            "versions": VersionsPage(main, self),
            "mods": ModsPage(main, self),
            "account": AccountPage(main, self),
            "settings": SettingsPage(main, self),
            "diagnostics": DiagnosticsPage(main, self),
            "about": AboutPage(main, self),
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        status = ctk.CTkFrame(main, height=44, corner_radius=0, fg_color=self.c["sidebar"])
        status.grid(row=1, column=0, sticky="ew")
        status.grid_propagate(False)
        self.status_var = ctk.StringVar(value="Hazır")
        ctk.CTkLabel(status, textvariable=self.status_var, font=theme.font(11), text_color=self.c["muted"]).pack(
            side="left", padx=18
        )
        self.progress = ctk.CTkProgressBar(status, width=230, height=8, fg_color=self.c["card_alt"])
        self.progress.set(0)
        self.progress.pack(side="right", padx=18)

        self.show("dashboard")

    def show(self, key: str) -> None:
        for name, page in self.pages.items():
            if name == key:
                page.grid(row=0, column=0, sticky="nsew")
            else:
                page.grid_forget()
        for name, button in self.nav_buttons.items():
            active = name == key
            button.configure(
                fg_color=self.c["accent"] if active else "transparent",
                text_color=self.c["accent_text"] if active else self.c["muted"],
            )
        self.current_page = key
        self.pages[key].on_show()

    # ---------------- olay kuyruğu ----------------
    def _post(self, callback: Callable[[], None]) -> None:
        self.events.put(callback)

    def _drain_events(self) -> None:
        while not self.events.empty():
            try:
                callback = self.events.get_nowait()
            except queue.Empty:
                break
            callback()
        self.after(80, self._drain_events)

    def _status(self, text: str) -> None:
        self.status_var.set(text)

    # ---------------- arka plan işleri ----------------
    def _run_task(self, function: Callable, *, done: Callable | None = None, quiet: bool = False) -> None:
        if self._busy:
            if not quiet:
                self.toast("Başka bir işlem sürüyor, biraz bekle.", "warning")
            return
        self._busy = True
        self.progress.configure(mode="indeterminate")
        self.progress.start()

        def runner() -> None:
            result = None
            try:
                result = function()
            except Exception as exc:  # noqa: BLE001
                message = str(exc)
                self._post(lambda: self.log(message, "error"))
                self._post(lambda: self.toast(message, "error"))
            finally:
                if done is not None:
                    self._post(lambda: done(result))
                self._post(self._finish_task)

        threading.Thread(target=runner, daemon=True).start()

    def _finish_task(self) -> None:
        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(0)
        self._busy = False
        self._status("Hazır")
        for page in self.pages.values():
            page.refresh()

    def _progress(self, stage: str, done: int, total: int) -> None:
        def update() -> None:
            self._status(f"{stage} · {done}/{total}")
            self.progress.configure(mode="determinate", maximum=max(total, 1), value=done)

        self._post(update)

    def _bootstrap(self) -> None:
        self._manifest = load_manifest(self.paths)
        self._versions = [
            (version.id, version.type, version.release_time) for version in self._manifest.versions
        ]
        self.log(f"Sürüm listesi yüklendi: {len(self._versions)} sürüm", "success")
        newer, tag, url = check_latest(APP_VERSION)
        if newer:
            self.log(f"Yeni sürüm mevcut: {tag} — {url}", "warning")
            self._post(lambda: self.toast(f"Yeni sürüm yayınlandı: {tag}", "info"))

    def account_store(self) -> AccountStore:
        return AccountStore(self.paths.root / "accounts.json")

    def auth(self) -> AuthManager:
        return AuthManager(self.paths, self.settings.resolved_client_id(), self.account_store())

    def switch_account(self, uuid: str) -> None:
        profile = self.auth().use(uuid)
        if profile:
            self._profile = profile
            self.log(f"Hesap değiştirildi: {profile.name}", "success")
            self.toast(f"Aktif hesap: {profile.name}", "success")
        else:
            self.toast("Hesap bulunamadı.", "error")
        for page in self.pages.values():
            page.refresh()

    def remove_account(self, uuid: str) -> None:
        self.account_store().remove(uuid)
        self.log("Hesap listeden kaldırıldı.", "warning")
        for page in self.pages.values():
            page.refresh()

    def create_backup(self) -> None:
        target = create_backup(self.paths)
        self.log(f"Yedek oluşturuldu: {target.name}", "success")
        self.toast("Yedek oluşturuldu.", "success")

    def restore_backup(self) -> None:
        source = filedialog.askopenfilename(
            title="Yedek zip seç", filetypes=[("Zip dosyası", "*.zip")]
        )
        if not source:
            return
        try:
            count = restore_backup(self.paths, source)
            self.log(f"Yedek geri yüklendi ({count} dosya).", "success")
            self.toast("Yedek geri yüklendi.", "success")
        except Exception as exc:  # noqa: BLE001
            self.toast(f"Yedek hatası: {exc}", "error")
        for page in self.pages.values():
            page.refresh()

    # ---------------- ortak işlemler ----------------
    def log(self, message: str, level: str = "info") -> None:
        stamp = time.strftime("%H:%M:%S")
        line = f"[{stamp}] {message}"
        self._log_lines.append(line)
        if len(self._log_lines) > 500:
            self._log_lines.pop(0)
        dashboard = self.pages.get("dashboard")
        if dashboard is not None:
            dashboard.append_log(line, level)

    def toast(self, message: str, kind: str = "info") -> None:
        if not self.settings.notifications:
            return
        color = {
            "info": self.c["accent"],
            "success": self.c["success"],
            "warning": self.c["warning"],
            "error": self.c["danger"],
        }.get(kind, self.c["accent"])
        window = ctk.CTkToplevel(self)
        window.withdraw()
        window.overrideredirect(True)
        window.attributes("-topmost", True)
        card = ctk.CTkFrame(window, fg_color=color, corner_radius=10)
        card.pack(fill="both", expand=True, padx=8, pady=8)
        ctk.CTkLabel(
            card, text=message, font=theme.font(12, "bold"), text_color="#ffffff", wraplength=280
        ).pack(padx=12, pady=10)
        window.update_idletasks()
        x = self.winfo_x() + self.winfo_width() - 356
        y = self.winfo_y() + self.winfo_height() - 96
        window.geometry(f"330x62+{max(x, 0)}+{max(y, 0)}")
        window.deiconify()
        window.after(4200, window.destroy)

    def _show_code(self, code: str, uri: str) -> None:
        window = ctk.CTkToplevel(self)
        window.title("Microsoft girişi")
        window.geometry("440x300")
        window.resizable(False, False)
        window.transient(self)
        window.after(100, lambda: (window.lift(), window.focus_force()))
        ctk.CTkLabel(
            window, text="Microsoft hesabına giriş", font=theme.font(18, "bold")
        ).pack(pady=(24, 6))
        ctk.CTkLabel(
            window,
            text="Tarayıcıda açılan sayfada bu kodu onayla.",
            font=theme.font(12),
            text_color=self.c["muted"],
        ).pack()
        code_box = ctk.CTkFrame(window, fg_color=self.c["card_alt"], corner_radius=10)
        code_box.pack(pady=18, padx=30, fill="x")
        ctk.CTkLabel(
            code_box, text=code, font=theme.mono(24), text_color=self.c["accent"]
        ).pack(pady=14)
        buttons = ctk.CTkFrame(window, fg_color="transparent")
        buttons.pack()
        ctk.CTkButton(
            buttons,
            text="Kodu kopyala",
            command=lambda: (self.clipboard_clear(), self.clipboard_append(code), self.toast("Kod kopyalandı", "success")),
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            buttons, text="Tarayıcıyı aç", command=lambda: webbrowser.open(uri), fg_color=self.c["card_alt"]
        ).pack(side="left")

    def login(self, on_done: Callable | None = None) -> None:
        def task():
            profile = self.auth().login(self._show_code)
            self._profile = profile
            self.log(f"Giriş başarılı: {profile.name}", "success")
            return profile

        self._run_task(task, done=on_done)

    def logout(self) -> None:
        self.auth().logout()
        self._profile = None
        self.log("Oturum silindi.", "warning")

    def ensure_profile(self) -> object:
        auth = self.auth()
        profile = auth.ensure_profile(self._show_code)
        self._profile = profile
        return profile

    def install(self, version: str, on_done: Callable | None = None) -> None:
        def task():
            Installer(self.paths).install(version, on_progress=self._progress)
            self.log(f"{version} kuruldu.", "success")
            return version

        self._run_task(task, done=on_done)

    def uninstall(self, version: str) -> None:
        folder = self.paths.version_dir(version)
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)
        self.log(f"{version} kaldırıldı.", "warning")
        self.toast(f"{version} kaldırıldı.", "info")
        for page in self.pages.values():
            page.refresh()

    def mod_manager(self) -> ModManager:
        return ModManager(self.paths.game_dir)

    def play(self, version: str) -> None:
        if self._game_running:
            self.toast("Oyun zaten açık.", "warning")
            return
        self._game_running = True

        def runner() -> None:
            try:
                self._post(lambda: self._status("Oyun hazırlanıyor..."))
                profile = self.ensure_profile()
                installer = Installer(self.paths)
                if not installer.is_installed(version):
                    self._post(lambda: self.log(f"{version} kuruluyor...", "info"))
                    installer.install(version, on_progress=self._progress)
                manifest = self._manifest or load_manifest(self.paths)
                info = manifest.find(version)
                if info is None:
                    raise ValueError(f"Sürüm bulunamadı: {version}")
                meta = load_version(self.paths, info)
                command = build_command(
                    meta,
                    profile,
                    self.paths,
                    self.settings,
                    client_id=self.settings.resolved_client_id(),
                )
                self._post(lambda: self.log(" ".join(redact(command, profile.access_token)), "debug"))
                process = launch(command, self.paths)
                self._post(lambda: self.log(f"Oyun başlatıldı (PID {process.pid})", "success"))
                self._post(lambda: self._status(f"Oyun açık · {version}"))
                code = process.wait()
                self._post(lambda: self.log(f"Oyun kapandı (çıkış kodu {code})", "info"))
            except Exception as exc:  # noqa: BLE001
                message = str(exc)
                self._post(lambda: self.log(message, "error"))
                self._post(lambda: self.toast(message, "error"))
            finally:
                self._post(self._release_game)

        threading.Thread(target=runner, daemon=True).start()

    def _release_game(self) -> None:
        self._game_running = False
        self._status("Hazır")
        for page in self.pages.values():
            page.refresh()

    def apply_appearance(self, mode: str) -> None:
        self.settings.appearance = mode
        ctk.set_appearance_mode(mode)
        self.c = theme.get(mode)
        save_settings(self.paths, self.settings)
        self.toast("Tema güncellendi.", "success")

    def apply_scale(self, value: float) -> None:
        self.settings.ui_scale = round(float(value), 2)
        ctk.set_widget_scaling(self.settings.ui_scale)
        ctk.set_window_scaling(self.settings.ui_scale)
        save_settings(self.paths, self.settings)

    def open_folder(self, folder=None) -> None:
        target = folder or self.paths.root
        target.mkdir(parents=True, exist_ok=True)
        webbrowser.open("file:///" + str(target).replace("\\", "/"))

    def browse_java(self) -> str:
        return filedialog.askopenfilename(
            title="Java çalıştırılabilirini seç",
            filetypes=[("Java exe", "java.exe"), ("Tüm dosyalar", "*.*")],
        )


def run() -> int:
    app = App()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
