# -*- coding: utf-8 -*-
"""Централизованная система логирования с ротацией лог-файлов в AppData / ~/.config."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys


def setup_logging(log_dir: Path, level: int = logging.INFO) -> logging.Logger:
    """Инициализирует корневой логгер приложения с записью в файл и поток вывода."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "aaron_ai.log"

    logger = logging.getLogger("aaron_ai")
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(threadName)-14s | %(name)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    if sys.stderr is not None:
        try:
            if hasattr(sys.stderr, "reconfigure"):
                sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Возвращает дочерний логгер модуля."""
    return logging.getLogger(f"aaron_ai.{name}")
