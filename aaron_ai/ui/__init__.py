# -*- coding: utf-8 -*-
"""Пакет графического интерфейса CustomTkinter, управления потоками и онбординга."""
from __future__ import annotations

from aaron_ai.ui.app_window import AaronDesktopApp
from aaron_ai.ui.onboarding_wizard import FirstRunWizard
from aaron_ai.ui.theme import THEMES, ThemeManager
from aaron_ai.ui.thread_manager import UIThreadExecutor

__all__ = [
    "AaronDesktopApp",
    "FirstRunWizard",
    "THEMES",
    "ThemeManager",
    "UIThreadExecutor",
]
