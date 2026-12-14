"""Arayüz sayfaları: genel bakış, sürümler, hesap, ayarlar, hakkında."""

from __future__ import annotations

import webbrowser
from tkinter import filedialog, messagebox
from typing import TYPE_CHECKING

import customtkinter as ctk

from ..config import APP_VERSION, save_settings
from ..diagnostics import collect as collect_diagnostics
from ..i18n import t
from ..installer import Installer
from ..java_manager import detect_java
from ..loaders import MOD_SOURCES
from . import theme

if TYPE_CHECKING:
    from .app import App


class Page(ctk.CTkFrame):
    def __init__(self, master, app: "App"):
        super().__init__(master, fg_color=app.c["bg"], corner_radius=0)
        self.app = app
        self.build()

    def build(self) -> None:
        pass

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        pass

    def heading(self, title: str, subtitle: str, title_key: str = "", subtitle_key: str = "") -> None:
        self._title_key = title_key
        self._subtitle_key = subtitle_key
        self._title_label = ctk.CTkLabel(
            self, text=title, font=theme.font(24, "bold"), text_color=self.app.c["text"]
        )
        self._title_label.pack(anchor="w", padx=30, pady=(26, 2))
        self._subtitle_label = ctk.CTkLabel(
            self, text=subtitle, font=theme.font(12), text_color=self.app.c["muted"]
        )
        self._subtitle_label.pack(anchor="w", padx=30)

    def apply_language(self, language: str) -> None:
        if self._title_key:
            self._title_label.configure(text=t(self._title_key, language))
            self._subtitle_label.configure(text=t(self._subtitle_key, language))


class DashboardPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(3, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=30, pady=(22, 12))
        self.dash_title = ctk.CTkLabel(
            header, text=t("dashboard.title", self.app.lang), font=theme.font(24, "bold"), text_color=c["text"]
        )
        self.dash_title.pack(side="left")
        self.clock = ctk.CTkLabel(header, text="", font=theme.font(11), text_color=c["muted"])
        self.clock.pack(side="right")

        hero = ctk.CTkFrame(self, height=150, corner_radius=18, fg_color=(c["accent"], "#6366f1"))
        hero.grid(row=1, column=0, columnspan=2, sticky="ew", padx=30)
        hero.grid_propagate(False)
        info = ctk.CTkFrame(hero, fg_color="transparent")
        info.pack(side="left", padx=26, pady=24)
        ctk.CTkLabel(
            info, text="SCommunity Client", font=theme.font(26, "bold"), text_color="#ffffff"
        ).pack(anchor="w")
        ctk.CTkLabel(
            info,
            text="Resmi Minecraft Java Edition'ı kendi launcher'ınla başlat.",
            font=theme.font(12),
            text_color="#dbeafe",
        ).pack(anchor="w", pady=(4, 0))
        self.stat_version = self._stat(hero, "SÜRÜM", "—")
        self.stat_account = self._stat(hero, "HESAP", "Giriş yok")
        self.stat_memory = self._stat(hero, "BELLEK", "2048 MB")

        self.account_card = ctk.CTkFrame(self, corner_radius=16, fg_color=c["card"], border_width=1,
                                         border_color=c["border"])
        self.account_card.grid(row=2, column=0, sticky="nsew", padx=(30, 8), pady=14)
        self.avatar = ctk.CTkLabel(
            self.account_card, text="?", width=56, height=56, corner_radius=28,
            fg_color=c["card_alt"], font=theme.font(22, "bold"), text_color=c["accent"]
        )
        self.avatar.grid(row=0, column=0, sticky="w", padx=18, pady=(18, 6))
        account_info = ctk.CTkFrame(self.account_card, fg_color="transparent")
        account_info.grid(row=0, column=1, sticky="w")
        self.account_name = ctk.CTkLabel(account_info, text="Giriş yapılmadı", font=theme.font(15, "bold"),
                                         text_color=c["text"])
        self.account_name.pack(anchor="w")
        self.account_uuid = ctk.CTkLabel(account_info, text="Microsoft hesabınla giriş yap",
                                         font=theme.font(11), text_color=c["muted"])
        self.account_uuid.pack(anchor="w")
        self.account_state = ctk.CTkLabel(account_info, text="● Çevrimdışı", font=theme.font(11),
                                          text_color=c["muted"])
        self.account_state.pack(anchor="w", pady=(4, 0))
        self.login_btn = ctk.CTkButton(
            self.account_card, text=t("dashboard.login", self.app.lang), height=34,
            command=lambda: self.app.login(self.refresh)
        )
        self.login_btn.grid(row=1, column=0, columnspan=2, sticky="ew", padx=18, pady=(8, 18))
        self.account_card.grid_columnconfigure(1, weight=1)

        launch_card = ctk.CTkFrame(self, corner_radius=16, fg_color=c["card"], border_width=1,
                                   border_color=c["border"])
        launch_card.grid(row=2, column=1, sticky="nsew", padx=(8, 30), pady=14)
        ctk.CTkLabel(launch_card, text="Oyunu Başlat", font=theme.font(15, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=18, pady=(16, 8))
        self.version_box = ctk.CTkComboBox(launch_card, values=["—"], width=200)
        self.version_box.pack(anchor="w", padx=18)
        self.install_state = ctk.CTkLabel(launch_card, text="Kurulum durumu bilinmiyor",
                                          font=theme.font(11), text_color=c["muted"])
        self.install_state.pack(anchor="w", padx=18, pady=(8, 0))
        self.install_btn = ctk.CTkButton(
            launch_card, text=t("dashboard.install", self.app.lang), height=32, fg_color=c["card_alt"],
            command=self._install_selected,
        )
        self.install_btn.pack(anchor="w", padx=18, pady=(10, 0))
        self.play_btn = ctk.CTkButton(
            launch_card, text=t("dashboard.play", self.app.lang), height=54, font=theme.font(17, "bold"),
            corner_radius=12, command=self._play_selected,
        )
        self.play_btn.pack(fill="x", padx=18, pady=(14, 18))

        log_card = ctk.CTkFrame(self, corner_radius=16, fg_color=c["card"], border_width=1,
                                border_color=c["border"])
        log_card.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=30, pady=(0, 14))
        log_card.grid_columnconfigure(0, weight=1)
        log_card.grid_rowconfigure(1, weight=1)
        bar = ctk.CTkFrame(log_card, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))
        self.output_label = ctk.CTkLabel(
            bar, text=t("dashboard.output", self.app.lang), font=theme.font(12, "bold"), text_color=c["text"]
        )
        self.output_label.pack(side="left")
        self.log_search = ctk.CTkEntry(bar, placeholder_text="Ara...", width=150, height=26)
        self.log_search.pack(side="right", padx=(0, 8))
        self.log_search.bind("<KeyRelease>", lambda _: self._render_log())
        self.log_filter = ctk.CTkComboBox(
            bar, values=["Tümü", "Bilgi", "Başarı", "Uyarı", "Hata"], width=100, height=26,
            command=lambda _: self._render_log(),
        )
        self.log_filter.set("Tümü")
        self.log_filter.pack(side="right", padx=(0, 8))
        self.clear_btn = ctk.CTkButton(
            bar, text=t("dashboard.clear", self.app.lang), width=72, height=26,
            fg_color=c["card_alt"], command=self._clear_log
        )
        self.clear_btn.pack(side="right")
        self._lines: list[tuple[str, str]] = []
        self.logbox = ctk.CTkTextbox(log_card, fg_color=c["log_bg"], font=theme.mono(11),
                                     activate_scrollbars=True)
        self.logbox.grid(row=1, column=0, sticky="nsew", padx=16, pady=(4, 14))
        self.logbox.configure(state="disabled")
        for level, color in (
            ("info", c["text"]), ("success", c["success"]), ("warning", c["warning"]),
            ("error", c["danger"]), ("debug", c["muted"]),
        ):
            self.logbox.tag_config(level, foreground=color)

        self.after(1000, self._tick)

    def _stat(self, parent, label: str, value: str) -> ctk.CTkLabel:
        box = ctk.CTkFrame(parent, width=132, height=86, corner_radius=12, fg_color="#1e3a8a")
        box.pack(side="left", padx=(0, 10), pady=28)
        box.pack_propagate(False)
        ctk.CTkLabel(box, text=label, font=theme.font(9, "bold"), text_color="#93c5fd").pack(
            anchor="w", padx=12, pady=(12, 0)
        )
        label_widget = ctk.CTkLabel(box, text=value, font=theme.font(13, "bold"), text_color="#ffffff",
                                    wraplength=110)
        label_widget.pack(anchor="w", padx=12, pady=(4, 0))
        return label_widget

    def _tick(self) -> None:
        import time
        self.clock.configure(text=time.strftime("%d.%m.%Y  ·  %H:%M"))
        self.after(1000, self._tick)

    def _selected_version(self) -> str:
        return self.version_box.get().strip()

    def _install_selected(self) -> None:
        version = self._selected_version()
        if version:
            self.app.install(version, done=lambda _: self.refresh())

    def _play_selected(self) -> None:
        version = self._selected_version()
        if version:
            self.app.play(version)

    def _clear_log(self) -> None:
        self._lines.clear()
        self.app._log_lines.clear()
        self._render_log()

    def append_log(self, line: str, level: str) -> None:
        normalized = level if level in ("info", "success", "warning", "error", "debug") else "info"
        self._lines.append((line, normalized))
        if len(self._lines) > 500:
            self._lines.pop(0)
        self._render_log()

    def _render_log(self) -> None:
        mapping = {"Bilgi": "info", "Başarı": "success", "Uyarı": "warning", "Hata": "error"}
        wanted = mapping.get(self.log_filter.get())
        query = self.log_search.get().strip().lower()
        self.logbox.configure(state="normal")
        self.logbox.delete("1.0", "end")
        for line, level in self._lines:
            if wanted and level != wanted:
                continue
            if query and query not in line.lower():
                continue
            self.logbox.insert("end", line + "\n", tags=(level,))
        self.logbox.see("end")
        self.logbox.configure(state="disabled")

    def apply_language(self, language: str) -> None:
        self.dash_title.configure(text=t("dashboard.title", language))
        self.play_btn.configure(text=t("dashboard.play", language))
        self.install_btn.configure(text=t("dashboard.install", language))
        self.output_label.configure(text=t("dashboard.output", language))
        self.clear_btn.configure(text=t("dashboard.clear", language))
        self.refresh()

    def refresh(self) -> None:
        c = self.app.c
        profile = self.app._profile or self.app.auth().profile
        versions = self.app._versions
        visible = [v for v, kind, _ in versions if kind == "release"] or ["—"]
        self.version_box.configure(values=visible)
        if self.version_box.get() not in visible:
            preferred = self.app.settings.selected_version
            self.version_box.set(preferred if preferred in visible else (visible[0] if visible else "—"))

        version = self._selected_version()
        installed = bool(version and Installer(self.app.paths).is_installed(version))
        self.install_state.configure(
            text="● Kurulu ve hazır" if installed else "○ Kurulmadı",
            text_color=c["success"] if installed else c["muted"],
        )
        self.play_btn.configure(state="normal" if version and version != "—" else "disabled")
        self.stat_version.configure(text=version)
        self.stat_memory.configure(text=f"{self.app.settings.memory_mb} MB")

        if profile:
            self.avatar.configure(text=profile.name[:1].upper(), fg_color=c["accent"])
            self.account_name.configure(text=profile.name)
            self.account_uuid.configure(text=profile.uuid)
            self.account_state.configure(
                text="● Çevrimdışı mod" if profile.offline else "● Giriş yapıldı",
                text_color=c["warning"] if profile.offline else c["success"],
            )
            self.login_btn.configure(text=t("dashboard.logout", self.app.lang), command=self.app.logout)
            self.stat_account.configure(text=profile.name[:12])
        else:
            self.avatar.configure(text="?", fg_color=c["card_alt"])
            self.account_name.configure(text="Giriş yapılmadı")
            self.account_uuid.configure(text="Microsoft hesabınla giriş yap")
            self.account_state.configure(text="● Çevrimdışı", text_color=c["muted"])
            self.login_btn.configure(
                text=t("dashboard.login", self.app.lang), command=lambda: self.app.login(self.refresh)
            )
            self.stat_account.configure(text="Giriş yok")


class VersionsPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading("Sürümler", t("versions.subtitle", self.app.lang), "versions.title", "versions.subtitle")
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=30, pady=(20, 10))
        self.search = ctk.CTkEntry(controls, placeholder_text="Sürüm ara (ör. 1.21.4)", width=260)
        self.search.pack(side="left")
        self.search.bind("<KeyRelease>", lambda _: self._populate())
        self.filter = ctk.CTkSegmentedButton(
            controls, values=["Release", "Snapshot", "Tümü"], command=lambda _: self._populate()
        )
        self.filter.set("Release")
        self.filter.pack(side="left", padx=12)
        self.count = ctk.CTkLabel(controls, text="", font=theme.font(11), text_color=c["muted"])
        self.count.pack(side="right")
        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12, fg_color=c["card"])
        self.scroll.pack(fill="both", expand=True, padx=30, pady=(0, 8))
        self.more_btn = ctk.CTkButton(
            self, text="Daha fazla göster", fg_color=c["card_alt"], command=self._more
        )
        self.more_btn.pack(pady=(0, 18))
        self.limit = 60

    def _more(self) -> None:
        self.limit += 60
        self._populate()

    def _populate(self) -> None:
        for widget in self.scroll.winfo_children():
            widget.destroy()
        query = self.search.get().strip().lower()
        selected_filter = self.filter.get()
        rows = [
            (vid, kind, date)
            for vid, kind, date in self.app._versions
            if (not query or query in vid.lower())
            and (
                selected_filter == "Tümü"
                or (selected_filter == "Release" and kind == "release")
                or (selected_filter == "Snapshot" and kind != "release")
            )
        ]
        self.count.configure(text=f"{len(rows)} sürüm")
        c = self.app.c
        for index, (vid, kind, date) in enumerate(rows[: self.limit]):
            row = ctk.CTkFrame(self.scroll, fg_color=c["card_alt"], corner_radius=10, height=48)
            row.pack(fill="x", padx=4, pady=3)
            row.pack_propagate(False)
            ctk.CTkLabel(row, text=vid, font=theme.font(13, "bold"), text_color=c["text"]).pack(
                side="left", padx=14
            )
            badge_color = c["success"] if kind == "release" else c["warning"]
            ctk.CTkLabel(row, text="RELEASE" if kind == "release" else "SNAPSHOT",
                         font=theme.font(9, "bold"), text_color=badge_color).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=(date or "")[:10], font=theme.font(10),
                         text_color=c["muted"]).pack(side="left")
            installed = Installer(self.app.paths).is_installed(vid)
            if installed:
                ctk.CTkButton(
                    row, text="Kaldır", width=80, height=28, fg_color=c["danger"],
                    command=lambda version=vid: self._confirm_uninstall(version),
                ).pack(side="right", padx=12)
            else:
                ctk.CTkButton(
                    row, text="Kur", width=80, height=28, fg_color=c["accent"],
                    command=lambda version=vid: self.app.install(version, done=lambda _: self._populate()),
                ).pack(side="right", padx=12)
        self.more_btn.configure(state="normal" if len(rows) > self.limit else "disabled")

    def _confirm_uninstall(self, version: str) -> None:
        if messagebox.askyesno("Kaldır", f"{version} sürümünü kaldırmak istiyor musun?"):
            self.app.uninstall(version)
            self._populate()

    def refresh(self) -> None:
        self._populate()


class ModsPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading("Modlar", t("mods.subtitle", self.app.lang), "mods.title", "mods.subtitle")
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=30, pady=(20, 10))
        ctk.CTkButton(controls, text="Mod Ekle", command=self._add).pack(side="left")
        ctk.CTkButton(controls, text="Klasörü Aç", fg_color=c["card_alt"],
                      command=lambda: self.app.mod_manager().open_folder()).pack(side="left", padx=8)
        self.count = ctk.CTkLabel(controls, text="", font=theme.font(11), text_color=c["muted"])
        self.count.pack(side="right")
        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12, fg_color=c["card"])
        self.scroll.pack(fill="both", expand=True, padx=30, pady=(0, 22))

    def _add(self) -> None:
        path = filedialog.askopenfilename(title="Mod jar'ı seç", filetypes=[("Jar dosyası", "*.jar")])
        if not path:
            return
        try:
            name = self.app.mod_manager().add(path)
            self.app.log(f"Mod eklendi: {name}", "success")
            self.app.toast("Mod eklendi.", "success")
        except ValueError as exc:
            self.app.toast(str(exc), "error")
        self._populate()

    def _populate(self) -> None:
        for widget in self.scroll.winfo_children():
            widget.destroy()
        mods = self.app.mod_manager().list()
        self.count.configure(text=f"{len(mods)} mod")
        c = self.app.c
        if not mods:
            ctk.CTkLabel(
                self.scroll,
                text="Henüz mod yok. 'Mod Ekle' ile .jar dosyası ekleyebilirsin.",
                font=theme.font(12), text_color=c["muted"],
            ).pack(pady=40)
            return
        for name, enabled in mods:
            row = ctk.CTkFrame(self.scroll, fg_color=c["card_alt"], corner_radius=10, height=48)
            row.pack(fill="x", padx=4, pady=3)
            row.pack_propagate(False)
            ctk.CTkLabel(row, text=name.replace(".disabled", ""), font=theme.font(12, "bold"),
                         text_color=c["text"]).pack(side="left", padx=14)
            ctk.CTkLabel(row, text="AÇIK" if enabled else "KAPALI", font=theme.font(9, "bold"),
                         text_color=c["success"] if enabled else c["muted"]).pack(side="left", padx=8)
            ctk.CTkButton(row, text="Kapat" if enabled else "Aç", width=64, height=28,
                          fg_color=c["accent"], command=lambda n=name, e=enabled: self._toggle(n, e)).pack(
                side="right", padx=6)
            ctk.CTkButton(row, text="Sil", width=52, height=28, fg_color=c["danger"],
                          command=lambda n=name: self._remove(n)).pack(side="right")

    def _toggle(self, name: str, enabled: bool) -> None:
        try:
            new_name = self.app.mod_manager().set_enabled(name, not enabled)
            self.app.log(f"Mod {'açıldı' if not enabled else 'kapatıldı'}: {new_name}", "info")
        except ValueError as exc:
            self.app.toast(str(exc), "error")
        self._populate()

    def _remove(self, name: str) -> None:
        if messagebox.askyesno("Sil", f"{name} dosyasını silmek istiyor musun?"):
            self.app.mod_manager().remove(name)
            self.app.log(f"Mod silindi: {name}", "warning")
        self._populate()

    def refresh(self) -> None:
        self._populate()


class AccountPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading("Hesap", t("account.subtitle", self.app.lang), "account.title", "account.subtitle")
        self.card = ctk.CTkFrame(self, corner_radius=16, fg_color=c["card"], border_width=1,
                                 border_color=c["border"])
        self.card.pack(fill="x", padx=30, pady=(22, 12))
        self.card.grid_columnconfigure(1, weight=1)
        self.rows: dict[str, ctk.CTkLabel] = {}
        for index, key in enumerate(("Oyuncu adı", "UUID", "XUID", "Oturum", "Client ID")):
            ctk.CTkLabel(self.card, text=key, font=theme.font(11), text_color=c["muted"]).grid(
                row=index, column=0, sticky="w", padx=20, pady=12
            )
            value = ctk.CTkLabel(self.card, text="—", font=theme.font(12, "bold"), text_color=c["text"])
            value.grid(row=index, column=1, sticky="w", pady=12)
            self.rows[key] = value

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(anchor="w", padx=30)
        self.login_btn = ctk.CTkButton(buttons, text="Microsoft ile Giriş Yap", command=lambda: self.app.login(self.refresh))
        self.login_btn.pack(side="left")
        ctk.CTkButton(buttons, text="Çıkış Yap", fg_color=c["card_alt"],
                      command=lambda: (self.app.logout(), self.refresh())).pack(side="left", padx=10)
        ctk.CTkLabel(
            self,
            text="Giriş için kendi Azure/Entra uygulama kaydının Client ID'si gerekir.\n"
                 "Ayarlar veya SCOMMUNITY_MSA_CLIENT_ID ortam değişkeni kullanılabilir.",
            font=theme.font(11), text_color=c["muted"], justify="left",
        ).pack(anchor="w", padx=30, pady=16)

        ctk.CTkLabel(self, text="Çevrimdışı Mod", font=theme.font(13, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=30)
        offline_row = ctk.CTkFrame(self, fg_color="transparent")
        offline_row.pack(anchor="w", padx=30, pady=8)
        self.offline_name = ctk.CTkEntry(offline_row, placeholder_text="Oyuncu adı", width=180)
        self.offline_name.pack(side="left")
        ctk.CTkButton(offline_row, text="Çevrimdışı Gir", fg_color=c["warning"],
                      command=lambda: self.app.login_offline(self.offline_name.get(), self.refresh)
                      ).pack(side="left", padx=8)
        ctk.CTkLabel(self, text="Yalnızca tek oyunculu ve çevrimdışı sunucular için. Resmi sunucular çalışmaz.",
                     font=theme.font(10), text_color=c["muted"]).pack(anchor="w", padx=30)

        ctk.CTkLabel(self, text="Kayıtlı Hesaplar", font=theme.font(14, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=30, pady=(6, 8))
        self.accounts_scroll = ctk.CTkScrollableFrame(self, corner_radius=12, fg_color=c["card"], height=180)
        self.accounts_scroll.pack(fill="x", padx=30, pady=(0, 20))

    def _populate_accounts(self) -> None:
        for widget in self.accounts_scroll.winfo_children():
            widget.destroy()
        c = self.app.c
        accounts = self.app.account_store().list()
        if not accounts:
            ctk.CTkLabel(self.accounts_scroll, text="Henüz kayıtlı hesap yok.",
                         font=theme.font(11), text_color=c["muted"]).pack(pady=20)
            return
        for account in accounts:
            row = ctk.CTkFrame(self.accounts_scroll, fg_color=c["card_alt"], corner_radius=8, height=42)
            row.pack(fill="x", padx=4, pady=3)
            row.pack_propagate(False)
            ctk.CTkLabel(row, text=account["name"], font=theme.font(12, "bold"),
                         text_color=c["text"]).pack(side="left", padx=12)
            if account["active"]:
                ctk.CTkLabel(row, text="AKTİF", font=theme.font(9, "bold"),
                             text_color=c["success"]).pack(side="left", padx=6)
            else:
                ctk.CTkButton(row, text="Aktif Yap", width=84, height=26, fg_color=c["accent"],
                              command=lambda uuid=account["uuid"]: self.app.switch_account(uuid)).pack(
                    side="left", padx=6)
            ctk.CTkButton(row, text="Sil", width=52, height=26, fg_color=c["danger"],
                          command=lambda uuid=account["uuid"]: self.app.remove_account(uuid)).pack(
                side="right", padx=10)

    def refresh(self) -> None:
        profile = self.app._profile or self.app.auth().profile
        client_id = self.app.settings.resolved_client_id()
        values = {
            "Oyuncu adı": profile.name if profile else "—",
            "UUID": profile.uuid if profile else "—",
            "XUID": (profile.xuid or "—") if profile else "—",
            "Oturum": (
                "Çevrimdışı mod" if profile and profile.offline
                else ("Geçerli" if self.app.auth().current() else "Yok / süresi dolmuş")
            ),
            "Client ID": (client_id[:8] + "…" + client_id[-4:]) if len(client_id) > 14 else (client_id or "Ayarlanmadı"),
        }
        for key, label in self.rows.items():
            label.configure(text=values[key])
        self.login_btn.configure(text="Yeniden Giriş Yap" if profile else "Microsoft ile Giriş Yap")
        self._populate_accounts()


class SettingsPage(Page):
    def build(self) -> None:
        c = self.app.c
        s = self.app.settings
        self.heading("Ayarlar", t("settings.subtitle", self.app.lang), "settings.title", "settings.subtitle")
        card = ctk.CTkScrollableFrame(self, corner_radius=16, fg_color=c["card"])
        card.pack(fill="both", expand=True, padx=30, pady=(20, 10))

        ctk.CTkLabel(card, text="Görünüm", font=theme.font(13, "bold"), text_color=c["text"]).pack(anchor="w", pady=(8, 6))
        self.appearance = ctk.CTkSegmentedButton(card, values=["Dark", "Light"], command=self.app.apply_appearance)
        self.appearance.set(s.appearance if s.appearance in ("Dark", "Light") else "Dark")
        self.appearance.pack(anchor="w")

        ctk.CTkLabel(card, text="JVM profili", font=theme.font(13, "bold"),
                     text_color=c["text"]).pack(anchor="w", pady=(14, 6))
        self.jvm_profile = ctk.CTkSegmentedButton(card, values=["default", "performance"])
        self.jvm_profile.set(s.jvm_profile if s.jvm_profile in ("default", "performance") else "default")
        self.jvm_profile.pack(anchor="w")

        ctk.CTkLabel(card, text="Dil / Language", font=theme.font(13, "bold"),
                     text_color=c["text"]).pack(anchor="w", pady=(16, 6))
        self.language = ctk.CTkSegmentedButton(card, values=["tr", "en"], command=self.app.apply_language)
        self.language.set(self.app.lang)
        self.language.pack(anchor="w")

        ctk.CTkLabel(card, text="Arayüz ölçeği", font=theme.font(13, "bold"),
                     text_color=c["text"]).pack(anchor="w", pady=(18, 4))
        self.scale_label = ctk.CTkLabel(card, text=f"{s.ui_scale:.2f}", font=theme.font(11),
                                        text_color=c["accent"])
        self.scale_label.pack(anchor="w")
        self.scale = ctk.CTkSlider(card, from_=0.8, to=1.4, number_of_steps=12,
                                   command=self._scale_changed)
        self.scale.set(s.ui_scale)
        self.scale.pack(fill="x", pady=6)
        self.notifications = ctk.CTkSwitch(card, text="Bildirimleri göster")
        if s.notifications:
            self.notifications.select()
        self.notifications.pack(anchor="w", pady=8)

        ctk.CTkLabel(card, text="Bellek (MB)", font=theme.font(13, "bold"), text_color=c["text"]).pack(anchor="w", pady=(18, 4))
        self.memory_label = ctk.CTkLabel(card, text=str(s.memory_mb), font=theme.font(12), text_color=c["accent"])
        self.memory_label.pack(anchor="w")
        self.memory = ctk.CTkSlider(card, from_=512, to=16384, number_of_steps=63, command=self._memory_changed)
        self.memory.set(s.memory_mb)
        self.memory.pack(fill="x", pady=6)

        ctk.CTkLabel(card, text="Pencere boyutu", font=theme.font(13, "bold"), text_color=c["text"]).pack(anchor="w", pady=(18, 6))
        sizes = ctk.CTkFrame(card, fg_color="transparent")
        sizes.pack(anchor="w")
        self.width = ctk.CTkEntry(sizes, width=100, placeholder_text="Genişlik")
        self.width.insert(0, str(s.width))
        self.width.pack(side="left")
        self.height = ctk.CTkEntry(sizes, width=100, placeholder_text="Yükseklik")
        self.height.insert(0, str(s.height))
        self.height.pack(side="left", padx=8)
        self.fullscreen = ctk.CTkSwitch(card, text="Tam ekran başlat")
        if s.fullscreen:
            self.fullscreen.select()
        self.fullscreen.pack(anchor="w", pady=12)

        ctk.CTkLabel(card, text="Java yolu", font=theme.font(13, "bold"), text_color=c["text"]).pack(anchor="w", pady=(10, 6))
        java_row = ctk.CTkFrame(card, fg_color="transparent")
        java_row.pack(fill="x")
        self.java_path = ctk.CTkEntry(java_row, placeholder_text="java")
        self.java_path.insert(0, s.java_path)
        self.java_path.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(java_row, text="Seç", width=70, fg_color=c["card_alt"],
                      command=self._browse).pack(side="left", padx=8)

        ctk.CTkLabel(card, text="Sürüm tipi etiketi", font=theme.font(13, "bold"), text_color=c["text"]).pack(anchor="w", pady=(18, 6))
        self.version_type = ctk.CTkEntry(card, width=240)
        self.version_type.insert(0, s.version_type)
        self.version_type.pack(anchor="w")

        ctk.CTkLabel(card, text="CurseForge API anahtarı (isteğe bağlı)",
                     font=theme.font(13, "bold"), text_color=c["text"]).pack(anchor="w", pady=(16, 6))
        self.curse_key = ctk.CTkEntry(card, width=300, show="*")
        self.curse_key.insert(0, s.curseforge_api_key)
        self.curse_key.pack(anchor="w")

        ctk.CTkButton(card, text="Ayarları Kaydet", height=38, command=self._save).pack(anchor="w", pady=(22, 6))
        ctk.CTkButton(card, text="Veri klasörünü aç", fg_color=c["card_alt"],
                      command=lambda: self.app.open_folder(self.app.paths.root)).pack(anchor="w", pady=4)

        ctk.CTkLabel(card, text="Yedekleme", font=theme.font(13, "bold"),
                     text_color=c["text"]).pack(anchor="w", pady=(20, 6))
        backup_row = ctk.CTkFrame(card, fg_color="transparent")
        backup_row.pack(anchor="w")
        ctk.CTkButton(backup_row, text="Yedek Oluştur", command=self.app.create_backup).pack(side="left")
        ctk.CTkButton(backup_row, text="Yedeği Geri Yükle", fg_color=c["card_alt"],
                      command=self.app.restore_backup).pack(side="left", padx=8)

    def _memory_changed(self, value: float) -> None:
        self.memory_label.configure(text=str(int(value)))

    def _scale_changed(self, value: float) -> None:
        self.scale_label.configure(text=f"{value:.2f}")

    def _browse(self) -> None:
        selected = self.app.browse_java()
        if selected:
            self.java_path.delete(0, "end")
            self.java_path.insert(0, selected)

    def _save(self) -> None:
        s = self.app.settings
        try:
            s.memory_mb = max(512, min(int(self.memory.get()), 16384))
            s.width = int(self.width.get() or 1280)
            s.height = int(self.height.get() or 720)
        except ValueError:
            self.app.toast("Sayısal alanlarda geçersiz değer.", "error")
            return
        s.fullscreen = bool(self.fullscreen.get())
        s.java_path = self.java_path.get().strip() or "java"
        s.version_type = self.version_type.get().strip() or "SCommunity"
        s.curseforge_api_key = self.curse_key.get().strip()
        s.jvm_profile = self.jvm_profile.get()
        s.notifications = bool(self.notifications.get())
        s.language = self.language.get()
        s.ui_scale = round(float(self.scale.get()), 2)
        self.app.apply_scale(s.ui_scale)
        save_settings(self.app.paths, s)
        self.app.toast("Ayarlar kaydedildi.", "success")
        self.refresh()

    def refresh(self) -> None:
        pass


class DiagnosticsPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading("Tanılama", t("diagnostics.subtitle", self.app.lang), "diagnostics.title", "diagnostics.subtitle")
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=30, pady=(20, 8))
        ctk.CTkButton(bar, text="Yenile", command=self.refresh).pack(side="left")
        self.card = ctk.CTkScrollableFrame(self, corner_radius=14, fg_color=c["card"])
        self.card.pack(fill="both", expand=True, padx=30, pady=(0, 22))

    def refresh(self) -> None:
        for widget in self.card.winfo_children():
            widget.destroy()
        c = self.app.c
        rows = collect_diagnostics(self.app.paths, self.app.settings)
        for index, (key, value) in enumerate(rows):
            row = ctk.CTkFrame(self.card, fg_color=c["card_alt"], corner_radius=8, height=44)
            row.pack(fill="x", padx=4, pady=3)
            row.pack_propagate(False)
            ctk.CTkLabel(row, text=key, font=theme.font(11, "bold"),
                         text_color=c["muted"], width=150, anchor="w").pack(side="left", padx=12)
            ctk.CTkLabel(row, text=value, font=theme.mono(11), text_color=c["text"],
                         wraplength=620, justify="left").pack(side="left", fill="x", expand=True)


class ToolsPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading("Araçlar", t("tools.subtitle", self.app.lang), "tools.title", "tools.subtitle")
        ctk.CTkLabel(self, text="İndirme kuyruğu", font=theme.font(13, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=30, pady=(18, 6))
        self.jobs = ctk.CTkScrollableFrame(self, corner_radius=12, fg_color=c["card"], height=200)
        self.jobs.pack(fill="x", padx=30)
        ctk.CTkLabel(self, text="Eklentiler (plugins/*.py)", font=theme.font(13, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=30, pady=(16, 6))
        self.plugin_list = ctk.CTkFrame(self, fg_color=c["card"], corner_radius=12)
        self.plugin_list.pack(fill="x", padx=30, pady=(0, 22))
        self._ticking = False

    def on_show(self) -> None:
        self.refresh()
        if not self._ticking:
            self._ticking = True
            self._tick()

    def _tick(self) -> None:
        if not self.winfo_ismapped():
            self._ticking = False
            return
        self.refresh()
        self.after(600, self._tick)

    def refresh(self) -> None:
        c = self.app.c
        for widget in self.jobs.winfo_children():
            widget.destroy()
        if not self.app.downloads.jobs:
            ctk.CTkLabel(self.jobs, text="Aktif indirme yok.", font=theme.font(11),
                         text_color=c["muted"]).pack(pady=16)
        for job in self.app.downloads.jobs[-8:]:
            row = ctk.CTkFrame(self.jobs, fg_color=c["card_alt"], corner_radius=8, height=44)
            row.pack(fill="x", padx=4, pady=2)
            row.pack_propagate(False)
            label = f"{job.dest.name}  ·  {job.status}  ·  {job.speed/1024:.0f} KB/s"
            ctk.CTkLabel(row, text=label[:70], font=theme.mono(10),
                         text_color=c["text"]).pack(side="left", padx=10)
            ctk.CTkButton(row, text="Duraklat", width=72, height=24, fg_color=c["card_alt"],
                          command=lambda j=job: (j.pause.set(), j.cancel.clear())).pack(side="right", padx=4)
            ctk.CTkButton(row, text="Devam", width=60, height=24, fg_color=c["accent"],
                          command=lambda j=job: j.pause.clear()).pack(side="right", padx=2)
            ctk.CTkButton(row, text="İptal", width=52, height=24, fg_color=c["danger"],
                          command=lambda j=job: j.cancel.set()).pack(side="right", padx=2)
        for widget in self.plugin_list.winfo_children():
            widget.destroy()
        for name in self.app.plugins.loaded or ["Yüklü eklenti yok."]:
            ctk.CTkLabel(self.plugin_list, text=name, font=theme.font(11),
                         text_color=c["muted"]).pack(anchor="w", padx=12, pady=6)


class JavaPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading("Java", t("java.subtitle", self.app.lang), "java.title", "java.subtitle")
        card = ctk.CTkFrame(self, corner_radius=14, fg_color=c["card"])
        card.pack(fill="x", padx=30, pady=(20, 12))
        ctk.CTkLabel(card, text="Algılanan Java kurulumları", font=theme.font(13, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=16, pady=(14, 6))
        self.list_frame = ctk.CTkFrame(card, fg_color="transparent")
        self.list_frame.pack(fill="x", padx=16, pady=(0, 14))
        ctk.CTkLabel(card, text="Gerekirse otomatik indir (Adoptium)", font=theme.font(12, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=16, pady=(6, 6))
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(anchor="w", padx=16, pady=(0, 16))
        for major in (8, 17, 21, 25):
            ctk.CTkButton(row, text=f"Java {major}", width=90,
                          command=lambda m=major: self.app.fetch_java(m)).pack(side="left", padx=(0, 8))

    def refresh(self) -> None:
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        c = self.app.c
        for path, major in detect_java():
            ctk.CTkLabel(self.list_frame, text=f"Java {major}  ·  {path}", font=theme.mono(10),
                         text_color=c["muted"]).pack(anchor="w", pady=2)
        if not hasattr(self, "_rows") or not self.list_frame.winfo_children():
            ctk.CTkLabel(self.list_frame, text="Java bulunamadı.", font=theme.font(11),
                         text_color=c["muted"]).pack(anchor="w", pady=4)


class PacksPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading(
            "Paketler", t("packs.subtitle", self.app.lang), "packs.title", "packs.subtitle"
        )
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=30, pady=(20, 8))
        self.kind = ctk.CTkSegmentedButton(controls, values=["shader", "resourcepack"],
                                          command=lambda _: self.refresh())
        self.kind.set("shader")
        self.kind.pack(side="left")
        ctk.CTkButton(controls, text="Dosya Ekle", command=self._add).pack(side="left", padx=8)
        ctk.CTkButton(controls, text="Klasör", fg_color=c["card_alt"],
                      command=lambda: self.app.pack_manager().open(self.kind.get())).pack(side="left")
        url_row = ctk.CTkFrame(self, fg_color="transparent")
        url_row.pack(fill="x", padx=30, pady=(4, 8))
        self.url = ctk.CTkEntry(url_row, placeholder_text="Doğrudan .zip/.jar bağlantısı", width=420)
        self.url.pack(side="left")
        ctk.CTkButton(url_row, text="İndir", command=self._download).pack(side="left", padx=8)
        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12, fg_color=c["card"])
        self.scroll.pack(fill="both", expand=True, padx=30, pady=(0, 22))

    def _add(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Paket", "*.zip *.jar")])
        if not path:
            return
        try:
            name = self.app.pack_manager().add(self.kind.get(), path)
            self.app.toast(f"Eklendi: {name}", "success")
        except ValueError as exc:
            self.app.toast(str(exc), "error")
        self.refresh()

    def _download(self) -> None:
        url = self.url.get().strip()
        if not url:
            return
        from ..http import download

        filename = url.split("?")[0].rsplit("/", 1)[-1]
        if not filename.endswith((".zip", ".jar")):
            filename += ".zip"
        try:
            download(url, self.app.pack_manager().folder(self.kind.get()) / filename)
            self.app.toast(f"İndirildi: {filename}", "success")
        except Exception as exc:  # noqa: BLE001
            self.app.toast(f"İndirme hatası: {exc}", "error")
        self.refresh()

    def refresh(self) -> None:
        for widget in self.scroll.winfo_children():
            widget.destroy()
        c = self.app.c
        packs = self.app.pack_manager().list(self.kind.get())
        if not packs:
            ctk.CTkLabel(self.scroll, text="Paket yok.", font=theme.font(12),
                         text_color=c["muted"]).pack(pady=30)
            return
        for name, enabled in packs:
            row = ctk.CTkFrame(self.scroll, fg_color=c["card_alt"], corner_radius=8, height=46)
            row.pack(fill="x", padx=4, pady=3)
            row.pack_propagate(False)
            ctk.CTkLabel(row, text=name.replace(".disabled", ""), font=theme.font(12),
                         text_color=c["text"]).pack(side="left", padx=12)
            ctk.CTkLabel(row, text="AÇIK" if enabled else "KAPALI", font=theme.font(9, "bold"),
                         text_color=c["success"] if enabled else c["muted"]).pack(side="left", padx=6)
            ctk.CTkButton(row, text="Aç/Kapat", width=70, height=26, fg_color=c["accent"],
                          command=lambda n=name: (self.app.pack_manager().toggle(self.kind.get(), n), self.refresh())
                          ).pack(side="right", padx=6)
            ctk.CTkButton(row, text="Sil", width=50, height=26, fg_color=c["danger"],
                          command=lambda n=name: (self.app.pack_manager().remove(self.kind.get(), n), self.refresh())
                          ).pack(side="right")


class DiscoverPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading(
            "Mod İndir", t("discover.subtitle", self.app.lang),
            "discover.title", "discover.subtitle",
        )
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=30, pady=(20, 8))
        self.source = ctk.CTkSegmentedButton(controls, values=["Modrinth", "CurseForge"])
        self.source.set("Modrinth")
        self.source.pack(side="left")
        self.loader = ctk.CTkComboBox(controls, values=["fabric", "forge", "neoforge", "quilt"], width=110)
        self.loader.set("fabric")
        self.loader.pack(side="left", padx=8)
        self.query = ctk.CTkEntry(controls, placeholder_text="Mod ara...", width=260)
        self.query.pack(side="left")
        self.query.bind("<Return>", lambda _: self._search())
        ctk.CTkButton(controls, text="Ara", command=self._search).pack(side="left", padx=8)
        self.results = ctk.CTkScrollableFrame(self, corner_radius=12, fg_color=c["card"])
        self.results.pack(fill="both", expand=True, padx=30, pady=(4, 22))
        ctk.CTkLabel(self, text="Modrinth açık API kullanılır. CurseForge için Ayarlar → API anahtarı gerekir.",
                     font=theme.font(10), text_color=c["muted"]).pack(anchor="w", padx=30, pady=(0, 16))

    def _search(self) -> None:
        text = self.query.get().strip()
        if text:
            self.app.search_mods(
                text, self.source.get(), self.loader.get(), self.app.settings.selected_version or "1.21.4"
            )

    def show_results(self, items: list[dict], source: str) -> None:
        for widget in self.results.winfo_children():
            widget.destroy()
        c = self.app.c
        if not items:
            ctk.CTkLabel(self.results, text="Sonuç bulunamadı.", font=theme.font(12),
                         text_color=c["muted"]).pack(pady=30)
            return
        for item in items[:25]:
            row = ctk.CTkFrame(self.results, fg_color=c["card_alt"], corner_radius=8, height=52)
            row.pack(fill="x", padx=4, pady=3)
            row.pack_propagate(False)
            title = item.get("title") or item.get("name") or "Mod"
            ctk.CTkLabel(row, text=title[:46], font=theme.font(12, "bold"),
                         text_color=c["text"]).pack(side="left", padx=12)
            ctk.CTkButton(row, text="İndir", width=70, height=28,
                          command=lambda pid=str(item.get("id", "")): self.app.download_mod(
                              pid, self.loader.get(), self.app.settings.selected_version or "1.21.4", source
                          )).pack(side="right", padx=10)

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        pass


class LoadersPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading(
            "Yükleyiciler", t("loaders.subtitle", self.app.lang),
            "loaders.title", "loaders.subtitle",
        )
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=30, pady=(20, 10))
        ctk.CTkLabel(top, text=t("loaders.mc", self.app.lang), font=theme.font(12),
                     text_color=c["muted"]).pack(side="left")
        self.mc_box = ctk.CTkComboBox(top, values=["1.21.4"], width=160)
        self.mc_box.set(self.app.settings.selected_version or "1.21.4")
        self.mc_box.pack(side="left", padx=10)
        ctk.CTkButton(top, text="Tara", width=90, command=self._scan).pack(side="left")

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=30)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        self.fabric_box = self._card(grid, "Fabric", 0, 0, lambda: self.app.install_fabric(
            self._mc(), self.fabric_box.get()))
        self.forge_box = self._card(grid, "Forge", 0, 1, lambda: self.app.install_forge(
            self._mc(), self.forge_box.get()))
        self.neo_box = self._card(grid, "NeoForge", 1, 0, lambda: self.app.install_neoforge(
            self._mc(), self.neo_box.get()))
        self.quilt_box = self._card(grid, "Quilt", 1, 1, lambda: self.app.install_quilt(
            self._mc(), self.quilt_box.get()))

        sources = ctk.CTkFrame(self, fg_color="transparent")
        sources.pack(fill="x", padx=30, pady=(14, 20))
        ctk.CTkLabel(sources, text=t("loaders.sources", self.app.lang),
                     font=theme.font(12, "bold"), text_color=c["text"]).pack(anchor="w")
        row = ctk.CTkFrame(sources, fg_color="transparent")
        row.pack(anchor="w", pady=8)
        for name, url in MOD_SOURCES:
            ctk.CTkButton(row, text=name, fg_color=c["card_alt"], width=110,
                          command=lambda link=url: webbrowser.open(link)).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(sources, text="Modları yalnızca resmi kaynaklardan indir; dosyaları doğrula.",
                     font=theme.font(10), text_color=c["muted"]).pack(anchor="w")

    def _card(self, master, title: str, row: int, column: int, action) -> ctk.CTkComboBox:
        c = self.app.c
        card = ctk.CTkFrame(master, fg_color=c["card"], corner_radius=14, border_width=1,
                            border_color=c["border"])
        card.grid(row=row, column=column, sticky="nsew", padx=(0, 12) if column == 0 else (12, 0),
                  pady=(0, 12))
        ctk.CTkLabel(card, text=title, font=theme.font(16, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=16, pady=(14, 6))
        box = ctk.CTkComboBox(card, values=["—"], width=200)
        box.set("—")
        box.pack(anchor="w", padx=16)
        ctk.CTkButton(card, text=t("loaders.install", self.app.lang), height=32,
                      command=action).pack(anchor="w", padx=16, pady=(10, 16))
        return box

    def _mc(self) -> str:
        return self.mc_box.get().strip()

    def _scan(self) -> None:
        if self._mc():
            self.app.load_loader_versions(self._mc())

    def set_versions(self, fabric, quilt, forge, neo) -> None:
        for box, values in (
            (self.fabric_box, fabric), (self.quilt_box, quilt),
            (self.forge_box, [forge] if forge else []), (self.neo_box, [neo] if neo else []),
        ):
            options = list(values) or ["—"]
            box.configure(values=options)
            box.set(options[0])

    def on_show(self) -> None:
        releases = [vid for vid, kind, _ in self.app._versions if kind == "release"]
        if releases:
            self.mc_box.configure(values=releases)
        if not self.fabric_box.get() or self.fabric_box.get() == "—":
            self._scan()
        self.refresh()

    def refresh(self) -> None:
        pass


class AboutPage(Page):
    def build(self) -> None:
        c = self.app.c
        self.heading("Hakkında", t("about.subtitle", self.app.lang), "about.title", "about.subtitle")
        card = ctk.CTkFrame(self, corner_radius=16, fg_color=c["card"], border_width=1,
                            border_color=c["border"])
        card.pack(fill="x", padx=30, pady=(22, 10))
        ctk.CTkLabel(card, text=f"SCommunity Client v{APP_VERSION}", font=theme.font(20, "bold"),
                     text_color=c["text"]).pack(anchor="w", padx=20, pady=(18, 4))
        ctk.CTkLabel(
            card,
            text="Resmi Mojang servislerinden sürüm indiren, Microsoft hesabıyla giriş yapan\n"
                 "bağımsız ve açık kaynaklı bir Minecraft Java Edition launcher'ı.\n\n"
                 "Mojang Studios ve Microsoft ile bağlantısı yoktur. Minecraft markası Mojang'e aittir.",
            font=theme.font(12), text_color=c["muted"], justify="left",
        ).pack(anchor="w", padx=20, pady=(0, 18))

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(anchor="w", padx=30)
        ctk.CTkButton(buttons, text="GitHub", command=lambda: webbrowser.open(
            "https://github.com/yasokomasuka-blip/SCOMMUNITY-CLIENT")).pack(side="left")
        ctk.CTkButton(buttons, text="Oyun klasörü", fg_color=c["card_alt"],
                      command=lambda: self.app.open_folder(self.app.paths.game_dir)).pack(side="left", padx=8)
        ctk.CTkButton(buttons, text="Veri klasörü", fg_color=c["card_alt"],
                      command=lambda: self.app.open_folder(self.app.paths.root)).pack(side="left")
