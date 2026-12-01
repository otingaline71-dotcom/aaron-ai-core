# -*- coding: utf-8 -*-
"""Трёхъязычный сервис локализации (Қазақша / Русский / English)."""
from __future__ import annotations

from typing import Dict

SUPPORTED_LANGUAGES: Dict[str, str] = {
    "kz": "🇰🇿 Қазақша",
    "ru": "🇷🇺 Русский",
    "en": "🇬🇧 English",
}


class I18nService:
    """Потокобезопасный переводчик строк интерфейса и системных промптов без глобальных переменных."""

    def __init__(self, lang: str = "ru") -> None:
        self._lang = lang if lang in SUPPORTED_LANGUAGES else "ru"

    @property
    def lang(self) -> str:
        return self._lang

    def set_lang(self, lang: str) -> None:
        if lang in SUPPORTED_LANGUAGES:
            self._lang = lang

    def tr(self, kz: str, ru: str, en: str) -> str:
        """Возвращает строку на текущем активном языке."""
        if self._lang == "kz":
            return kz
        if self._lang == "en":
            return en
        return ru

    def language_system_instruction(self) -> str:
        """Возвращает системную инструкцию для ИИ на выбранном языке."""
        if self._lang == "kz":
            return "Пайдаланушымен қазақ тілінде сөйлес. Нақты, құрылымды және толық жауап бер."
        if self._lang == "en":
            return "Respond in English clearly, thoroughly, and with well-structured formatting."
        return "Отвечай на русском языке чётко, подробно и с качественным форматированием."
