# -*- coding: utf-8 -*-
"""Пакет конфигурации, безопасности, логирования и локализации."""
from __future__ import annotations

from aaron_ai.config.i18n import I18nService, SUPPORTED_LANGUAGES
from aaron_ai.config.logger import get_logger, setup_logging
from aaron_ai.config.security import SecretVault
from aaron_ai.config.settings import AppConfig, ConfigManager, get_app_data_dir

__all__ = [
    "AppConfig",
    "ConfigManager",
    "I18nService",
    "SUPPORTED_LANGUAGES",
    "SecretVault",
    "get_app_data_dir",
    "get_logger",
    "setup_logging",
]
