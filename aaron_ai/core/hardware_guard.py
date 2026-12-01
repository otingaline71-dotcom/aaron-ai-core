# -*- coding: utf-8 -*-
"""Мониторинг аппаратных ресурсов (RAM/CPU/GPU) и сети с автоматическим переключением режимов."""
from __future__ import annotations

import ctypes
import os
import platform
import shutil
import socket
from typing import Tuple

from aaron_ai.config.i18n import I18nService
from aaron_ai.config.logger import get_logger
from aaron_ai.core.models import HardwareProfile, LOCAL_MODEL_CATALOG

logger = get_logger("core.hardware_guard")


class HardwareGuard:
    """Контроллер отказоустойчивости: диагностика ОЗУ, GPU и интернет-соединения."""

    @staticmethod
    def get_ram_stats_gb() -> Tuple[float, float]:
        """Возвращает (total_ram_gb, available_ram_gb) кроссплатформенно."""
        total_gb, avail_gb = 8.0, 4.0
        try:
            if platform.system().lower() == "windows":
                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]

                stat = MEMORYSTATUSEX()
                stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
                total_gb = round(stat.ullTotalPhys / (1024 ** 3), 2)
                avail_gb = round(stat.ullAvailPhys / (1024 ** 3), 2)
            elif os.path.exists("/proc/meminfo"):
                with open("/proc/meminfo", "r", encoding="utf-8") as fp:
                    meminfo = fp.read()
                for line in meminfo.splitlines():
                    if line.startswith("MemTotal:"):
                        total_gb = round(int(line.split()[1]) / (1024 ** 2), 2)
                    elif line.startswith("MemAvailable:"):
                        avail_gb = round(int(line.split()[1]) / (1024 ** 2), 2)
        except Exception as exc:
            logger.debug("Не удалось получить точную статистику ОЗУ: %s", exc)
        return total_gb, avail_gb

    @staticmethod
    def detect_gpu() -> bool:
        """Проверяет наличие дискретного ускорителя NVIDIA/AMD/Apple Silicon."""
        if platform.system().lower() == "darwin" and platform.machine() == "arm64":
            return True
        return shutil.which("nvidia-smi") is not None or shutil.which("rocm-smi") is not None

    @staticmethod
    def check_internet(timeout: float = 3.0) -> bool:
        """Быстрая неблокирующая проверка доступности сети (Cloudflare / Google DNS)."""
        for host, port in (("1.1.1.1", 443), ("8.8.8.8", 53)):
            try:
                with socket.create_connection((host, port), timeout=timeout):
                    return True
            except OSError:
                continue
        return False

    @classmethod
    def inspect_system(cls, min_ram_for_local_gb: float = 4.0) -> HardwareProfile:
        total_gb, avail_gb = cls.get_ram_stats_gb()
        cores = os.cpu_count() or 2
        has_gpu = cls.detect_gpu()
        is_online = cls.check_internet()

        if not is_online:
            rec_mode = "offline"
        elif total_gb >= 8.0 and avail_gb >= min_ram_for_local_gb:
            rec_mode = "local"
        else:
            rec_mode = "api"

        return HardwareProfile(
            total_ram_gb=total_gb,
            available_ram_gb=avail_gb,
            cpu_cores=cores,
            has_gpu=has_gpu,
            is_online=is_online,
            recommended_mode=rec_mode,
        )

    @classmethod
    def resolve_safe_execution_mode(
        cls,
        requested_mode: str,
        local_tier: str,
        i18n: I18nService,
    ) -> Tuple[str, str]:
        """
        Автоматически корректирует режим работы:
        1. Если выбрана локальная модель, но не хватает свободной ОЗУ или нет GPU на тяжёлом тире —
           переключает на лёгкую облачную модель (если есть сеть) или самый лёгкий локальный профиль.
        2. Если выбран облачный режим (`api`), но пропал интернет — вежливо уведомляет и переводит в `offline`.
        """
        profile = cls.inspect_system()
        spec = LOCAL_MODEL_CATALOG.get(local_tier, LOCAL_MODEL_CATALOG["weak"])

        if requested_mode == "local":
            # Use the same conservative budget as the model auto-selector: free RAM or
            # total RAM minus the OS reserve. This avoids false "not enough RAM"
            # switches on 8 GB PCs that can still run a 4B Q4 model.
            budget = max(profile.available_ram_gb, profile.total_ram_gb - 2.5)
            if budget < spec.ram_required_gb:
                if profile.is_online:
                    notice = i18n.tr(
                        f"ℹ️ Жедел жады аз ({profile.available_ram_gb} ГБ бос, бюджет {budget:.1f} ГБ < {spec.ram_required_gb} ГБ). Жеңіл бұлтты модель қосылды.",
                        f"ℹ️ Недостаточно ОЗУ для локальной модели ({profile.available_ram_gb} ГБ свободно, бюджет {budget:.1f} ГБ < {spec.ram_required_gb} ГБ). Выполнен переход на облачную модель.",
                        f"ℹ️ Not enough RAM for the local model ({profile.available_ram_gb} GB free, budget {budget:.1f} GB < {spec.ram_required_gb} GB). Switched to the cloud model.",
                    )
                    logger.warning(notice)
                    return "api", notice
                notice = i18n.tr(
                    "ℹ️ Жедел жады шектеулі және интернет жоқ — автономды векторлық жады режимі қосылды.",
                    "ℹ️ Мало свободной ОЗУ и отсутствует интернет — включён автономный оффлайн-режим по локальной базе знаний.",
                    "ℹ️ Low RAM and no internet connection — switched to offline knowledge base mode.",
                )
                logger.warning(notice)
                return "offline", notice
            if profile.available_ram_gb < spec.ram_required_gb:
                notice = i18n.tr(
                    f"ℹ️ Бос ЖЖҚ аз ({profile.available_ram_gb} ГБ), бірақ жалпы бюджет жетеді — модель қосылады. Қосымшаларды жабыңыз.",
                    f"ℹ️ Свободной ОЗУ мало ({profile.available_ram_gb} ГБ), но общего бюджета хватает — модель запускается. Закройте лишние приложения.",
                    f"ℹ️ Low free RAM ({profile.available_ram_gb} GB) but the total budget fits — the local model is enabled. Close extra apps.",
                )
                return "local", notice

        if requested_mode == "api" and not profile.is_online:
            notice = i18n.tr(
                "📡 Интернет байланысы үзілді. Қолданба автоматты түрде оффлайн режимге көшті.",
                "📡 Интернет-соединение недоступно. Приложение бережно переключилось в автономный оффлайн-режим.",
                "📡 Internet connection lost. Gracefully switched to offline mode.",
            )
            logger.warning(notice)
            return "offline", notice

        return requested_mode, ""
