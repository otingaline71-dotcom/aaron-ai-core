# -*- coding: utf-8 -*-
"""
Палитры оформления и типографика для современного интерфейса Aaron AI Core v6.1.
"""
from __future__ import annotations

from typing import Dict

THEMES: Dict[str, Dict[str, str]] = {
    "aurora_midnight": {
        "name": "🌌 Aurora Midnight",
        "bg": "#080c16",
        "sidebar_bg": "#0d1322",
        "sidebar_item": "#141c30",
        "sidebar_item_hover": "#1c2742",
        "sidebar_item_active": "#223154",
        "surface": "#0f1627",
        "panel": "#172138",
        "panel_hover": "#212e4d",
        "panel_2": "#1e2942",
        "card_user": "#16223b",
        "card_bot": "#10182b",
        "border": "#212f4d",
        "border_light": "#2d3e63",
        "text": "#f1f5f9",
        "text_dim": "#94a3b8",
        "accent": "#10b981",
        "accent_hover": "#059669",
        "accent_dim": "#064e3b",
        "accent_text": "#ecfdf5",
        "cyan": "#38bdf8",
        "cyan_dim": "#0c4a6e",
        "danger": "#ef4444",
        "danger_hover": "#dc2626",
        "warning": "#f59e0b",
        "success": "#10b981",
        "code_bg": "#060911",
        "badge_bg": "#1e293b",
    },
    "obsidian_slate": {
        "name": "🖤 Obsidian Violet",
        "bg": "#09090b",
        "sidebar_bg": "#101014",
        "sidebar_item": "#18181f",
        "sidebar_item_hover": "#242430",
        "sidebar_item_active": "#2f2d42",
        "surface": "#121217",
        "panel": "#1c1c24",
        "panel_hover": "#272733",
        "panel_2": "#21212b",
        "card_user": "#242138",
        "card_bot": "#15151c",
        "border": "#272733",
        "border_light": "#38384a",
        "text": "#fafafa",
        "text_dim": "#a1a1aa",
        "accent": "#8b5cf6",
        "accent_hover": "#7c3aed",
        "accent_dim": "#4c1d95",
        "accent_text": "#f5f3ff",
        "cyan": "#60a5fa",
        "cyan_dim": "#1e3a8a",
        "danger": "#f43f5e",
        "danger_hover": "#e11d48",
        "warning": "#fbbf24",
        "success": "#22c55e",
        "code_bg": "#050507",
        "badge_bg": "#27272a",
    },
    "cyber_emerald": {
        "name": "🌱 Cyber Emerald",
        "bg": "#06130e",
        "sidebar_bg": "#0a1d16",
        "sidebar_item": "#0f2b20",
        "sidebar_item_hover": "#163d2e",
        "sidebar_item_active": "#1c4d3a",
        "surface": "#0c2119",
        "panel": "#123025",
        "panel_hover": "#184233",
        "panel_2": "#173d2f",
        "card_user": "#163f30",
        "card_bot": "#0b1f17",
        "border": "#1a4637",
        "border_light": "#26634e",
        "text": "#ecfdf5",
        "text_dim": "#a7f3d0",
        "accent": "#00f098",
        "accent_hover": "#00c980",
        "accent_dim": "#064e3b",
        "accent_text": "#042f1a",
        "cyan": "#2dd4bf",
        "cyan_dim": "#134e4a",
        "danger": "#fb7185",
        "danger_hover": "#f43f5e",
        "warning": "#fde047",
        "success": "#34d399",
        "code_bg": "#040d0a",
        "badge_bg": "#134e4a",
    },
    "solar_warmth": {
        "name": "🔥 Solar Titanium",
        "bg": "#120f0d",
        "sidebar_bg": "#1a1613",
        "sidebar_item": "#241f1a",
        "sidebar_item_hover": "#332c25",
        "sidebar_item_active": "#42382e",
        "surface": "#181411",
        "panel": "#26201b",
        "panel_hover": "#362e27",
        "panel_2": "#2e2721",
        "card_user": "#3d2f23",
        "card_bot": "#1c1714",
        "border": "#382e26",
        "border_light": "#4f4136",
        "text": "#fffbeb",
        "text_dim": "#d6d3d1",
        "accent": "#f59e0b",
        "accent_hover": "#d97706",
        "accent_dim": "#78350f",
        "accent_text": "#fffbeb",
        "cyan": "#38bdf8",
        "cyan_dim": "#075985",
        "danger": "#ef4444",
        "danger_hover": "#dc2626",
        "warning": "#f59e0b",
        "success": "#10b981",
        "code_bg": "#0a0807",
        "badge_bg": "#292524",
    },
    "vortex_aurora": {
        "name": "🌊 Vortex Aurora",
        "bg": "#060b14",
        "sidebar_bg": "#0a1220",
        "sidebar_item": "#101b2e",
        "sidebar_item_hover": "#17263f",
        "sidebar_item_active": "#1e3354",
        "surface": "#0c1524",
        "panel": "#142138",
        "panel_hover": "#1e304f",
        "panel_2": "#1a2a45",
        "card_user": "#12324a",
        "card_bot": "#0a1626",
        "border": "#1b2c47",
        "border_light": "#2a4368",
        "text": "#eaf6ff",
        "text_dim": "#8fb2cf",
        "accent": "#22d3ee",
        "accent_hover": "#06b6d4",
        "accent_dim": "#0e7490",
        "accent_text": "#03141a",
        "cyan": "#67e8f9",
        "cyan_dim": "#164e63",
        "danger": "#fb7185",
        "danger_hover": "#f43f5e",
        "warning": "#fbbf24",
        "success": "#34d399",
        "code_bg": "#050a12",
        "badge_bg": "#123047",
    },
}


class ThemeManager:
    """Управляет темами оформления десктопного приложения."""

    def __init__(self, active_theme: str = "vortex_aurora") -> None:
        self.active_theme = active_theme if active_theme in THEMES else "vortex_aurora"

    def set_theme(self, theme_name: str) -> bool:
        if theme_name in THEMES:
            self.active_theme = theme_name
            return True
        return False

    def list_theme_keys(self) -> list[str]:
        return list(THEMES.keys())

    def list_theme_names(self) -> list[tuple[str, str]]:
        return [(k, THEMES[k]["name"]) for k in THEMES]

    def color(self, key: str) -> str:
        palette = THEMES.get(self.active_theme, THEMES["vortex_aurora"])
        return palette.get(key, palette.get("text", "#ffffff"))
