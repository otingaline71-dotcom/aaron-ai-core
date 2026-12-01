# -*- coding: utf-8 -*-
"""Реэкспорт модуля интеграции с ярлыками и панелью задач Windows."""
from __future__ import annotations

from aaron_ai.installer.desktop_shortcut import (
    APP_DESCRIPTION,
    APP_DISPLAY_NAME,
    APP_USER_MODEL_ID,
    apply_window_taskbar_icon,
    create_all_windows_shortcuts,
    register_taskbar_app_id_in_registry,
    set_windows_app_user_model_id,
)

__all__ = [
    "APP_DESCRIPTION",
    "APP_DISPLAY_NAME",
    "APP_USER_MODEL_ID",
    "apply_window_taskbar_icon",
    "create_all_windows_shortcuts",
    "register_taskbar_app_id_in_registry",
    "set_windows_app_user_model_id",
]
