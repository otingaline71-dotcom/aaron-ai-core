# -*- coding: utf-8 -*-
"""Пакет внешних сервисов: загрузчик GGUF-моделей и облачное резервное копирование."""
from __future__ import annotations

from aaron_ai.services.backup_service import BackupService
from aaron_ai.services.model_downloader import ModelDownloaderService

__all__ = ["BackupService", "ModelDownloaderService"]
