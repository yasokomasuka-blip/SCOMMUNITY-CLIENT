"""Renk paleti ve yazı tipleri."""

from __future__ import annotations

import customtkinter as ctk

DARK = {
    "bg": "#0b1120",
    "sidebar": "#0e1629",
    "card": "#141f36",
    "card_alt": "#1a2742",
    "border": "#233554",
    "text": "#eaf1ff",
    "muted": "#93a4c4",
    "accent": "#3b82f6",
    "accent_hover": "#2563eb",
    "accent_text": "#ffffff",
    "success": "#22c55e",
    "warning": "#f59e0b",
    "danger": "#ef4444",
    "log_bg": "#0a1020",
}

LIGHT = {
    "bg": "#eef2f9",
    "sidebar": "#ffffff",
    "card": "#ffffff",
    "card_alt": "#f3f6fc",
    "border": "#d7dfed",
    "text": "#111827",
    "muted": "#5b6b85",
    "accent": "#2563eb",
    "accent_hover": "#1d4ed8",
    "accent_text": "#ffffff",
    "success": "#16a34a",
    "warning": "#d97706",
    "danger": "#dc2626",
    "log_bg": "#f8fafc",
}


def get(mode: str) -> dict[str, str]:
    return LIGHT if mode == "Light" else DARK


def font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=size, weight=weight)


def mono(size: int = 12) -> ctk.CTkFont:
    return ctk.CTkFont(family="Consolas", size=size)
