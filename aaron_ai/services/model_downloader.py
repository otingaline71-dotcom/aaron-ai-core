# -*- coding: utf-8 -*-
"""Потоковый загрузчик локальных GGUF-моделей с Hugging Face (с проверкой лимита < 4 ГБ ОЗУ)."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

import requests

from aaron_ai.config.logger import get_logger
from aaron_ai.core.models import LOCAL_MODEL_CATALOG, LocalModelSpec

logger = get_logger("services.model_downloader")

MAX_ALLOWED_MODEL_BYTES = 4 * (1024 ** 3)  # Строгий потолок 4 ГБ


class ModelDownloaderService:
    """Сервис проверки и скачивания квантованных GGUF-моделей."""

    def __init__(self, models_dir: Path, timeout_sec: int = 30) -> None:
        self.models_dir = models_dir
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.timeout_sec = timeout_sec

    def get_spec(self, tier: str) -> LocalModelSpec:
        return LOCAL_MODEL_CATALOG.get(tier, LOCAL_MODEL_CATALOG["weak"])

    def model_path(self, tier: str) -> Path:
        spec = self.get_spec(tier)
        return self.models_dir / spec.filename

    def is_downloaded(self, tier: str) -> bool:
        path = self.model_path(tier)
        return path.is_file() and path.stat().st_size > 10_000_000

    def download_url(self, tier: str) -> str:
        spec = self.get_spec(tier)
        return f"https://huggingface.co/{spec.repo}/resolve/main/{spec.filename}?download=true"

    def download_model(
        self,
        tier: str,
        progress_cb: Optional[Callable[[float, int, int], None]] = None,
    ) -> Path:
        spec = self.get_spec(tier)
        if spec.size_bytes >= MAX_ALLOWED_MODEL_BYTES:
            raise ValueError(f"Модель {spec.title} превышает допустимый лимит 4 ГБ.")

        target_path = self.model_path(tier)
        tmp_path = target_path.with_suffix(".gguf.part")
        url = self.download_url(tier)

        logger.info("Старт загрузки модели %s из %s", spec.title, url)
        with requests.get(
            url,
            headers={"User-Agent": "AaronAI-Desktop/6.1"},
            stream=True,
            timeout=self.timeout_sec,
        ) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("Content-Length") or spec.size_bytes)
            if total >= MAX_ALLOWED_MODEL_BYTES:
                raise ValueError("Размер файла на сервере превышает лимит 4 ГБ ОЗУ.")
            downloaded = 0
            with open(tmp_path, "wb") as fp:
                for chunk in resp.iter_content(chunk_size=512 * 1024):
                    if not chunk:
                        continue
                    fp.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb and total > 0:
                        progress_cb(min(1.0, downloaded / total), downloaded, total)

        tmp_path.replace(target_path)
        logger.info("Модель успешно сохранена: %s", target_path)
        self.activate_neurons(spec)
        return target_path

    def activate_neurons(self, spec: LocalModelSpec) -> None:
        """Applies the special 50-neuron Python pack right after the download."""
        try:
            from aaron_ai.core.neural_graft import apply_graft_after_download

            status = apply_graft_after_download(self.models_dir, spec.filename, spec.title)
            logger.info(
                "NeuralGraft: 50 neurons activated for %s (pack: %s)",
                spec.title,
                status.pack_path,
            )
        except Exception as exc:
            logger.warning("NeuralGraft activation failed for %s: %s", spec.title, exc)
