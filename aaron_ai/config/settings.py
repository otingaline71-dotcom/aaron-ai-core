# -*- coding: utf-8 -*-
"""Управление пользовательской конфигурацией (AppData / ~/.config, user_config.json и .env)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import os
import platform
from pathlib import Path
from typing import Dict

from aaron_ai.config.logger import get_logger
from aaron_ai.config.security import SecretVault

logger = get_logger("config.settings")


def get_app_data_dir(app_name: str = "AaronAI") -> Path:
    """Возвращает платформозависимую директорию конфигурации в AppData (Windows) или ~/.config (Linux/macOS)."""
    system = platform.system().lower()
    if system == "windows":
        base = os.environ.get("APPDATA") or os.path.expanduser("~\\AppData\\Roaming")
        path = Path(base) / app_name
    elif system == "darwin":
        path = Path.home() / "Library" / "Application Support" / app_name
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
        path = Path(base) / app_name.lower()
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_dotenv_file(dotenv_path: Path) -> Dict[str, str]:
    """Читает переменные из файла `.env` без внешних зависимостей."""
    env_vars: Dict[str, str] = {}
    if not dotenv_path.is_file():
        return env_vars
    try:
        for line in dotenv_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, val = stripped.split("=", 1)
            k = key.strip()
            v = val.strip().strip("'").strip('"')
            env_vars[k] = v
            os.environ.setdefault(k, v)
    except Exception as exc:
        logger.warning("Ошибка чтения .env (%s): %s", dotenv_path, exc)
    return env_vars


@dataclass
class AppConfig:
    """Строго типизированная модель конфигурации приложения."""

    language: str = "ru"                  # 'kz' | 'ru' | 'en'
    theme: str = "vortex_aurora"          # 'vortex_aurora' | 'aurora_midnight' | 'obsidian_slate' | 'cyber_emerald' | 'solar_warmth'
    ai_mode: str = "api"                  # 'api' | 'local' | 'offline'
    local_tier: str = "weak"              # 'weak' | 'medium' | 'strong'
    openrouter_model: str = "google/gemma-3-27b-it:free"
    openrouter_api_key_enc: str = ""      # Хранится в зашифрованном виде через SecretVault
    openai_api_key_enc: str = ""          # Хранится в зашифрованном виде через SecretVault
    colab_url: str = ""                   # Cloudflare/ngrok tunnel to the Colab Ollama server
    colab_model: str = "auto"             # auto | huihui-coder | huihui-qwen | huihui-27b
    colab_auto: bool = True               # auto-select the model for Colab/PC hardware
    colab_folder: str = "/home/ronimakaroni/Документы/гугл колаб"
    network_timeout_sec: int = 30
    max_tokens: int = 8192
    min_ram_gb_for_local: float = 4.0
    auto_backup_on_start: bool = True
    first_run_completed: bool = False
    extra: Dict[str, str] = field(default_factory=dict)


class ConfigManager:
    """Менеджер чтения/сохранения `user_config.json`, `.env` и зашифрованных API-ключей."""

    def __init__(self, app_dir: Path | None = None) -> None:
        self.app_dir: Path = app_dir or get_app_data_dir()
        self.logs_dir: Path = self.app_dir / "logs"
        self.backups_dir: Path = self.app_dir / "backups"
        self.models_dir: Path = self.app_dir / "models"
        self.mods_dir: Path = self.app_dir / "mods"
        self.db_path: Path = self.app_dir / "chats.db"
        self.vector_db_path: Path = self.app_dir / "vector_memory.db"
        self.config_file: Path = self.app_dir / "user_config.json"
        self.dotenv_file: Path = self.app_dir / ".env"

        for directory in (self.logs_dir, self.backups_dir, self.models_dir, self.mods_dir):
            directory.mkdir(parents=True, exist_ok=True)

        load_dotenv_file(self.dotenv_file)
        load_dotenv_file(Path.cwd() / ".env")

        self.vault = SecretVault(self.app_dir / ".master.key")
        self.config: AppConfig = self.load()

    def load(self) -> AppConfig:
        """Загружает конфигурацию из `user_config.json` и переменных окружения."""
        cfg = AppConfig()
        if self.config_file.is_file():
            try:
                raw = json.loads(self.config_file.read_text(encoding="utf-8"))
                for key, value in raw.items():
                    if hasattr(cfg, key):
                        setattr(cfg, key, value)
            except Exception as exc:
                logger.error("Ошибка чтения %s: %s", self.config_file, exc)

        # Поддержка ключей из переменных окружения (.env)
        env_or_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if env_or_key and not cfg.openrouter_api_key_enc:
            cfg.openrouter_api_key_enc = self.vault.encrypt(env_or_key)

        env_oa_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if env_oa_key and not cfg.openai_api_key_enc:
            cfg.openai_api_key_enc = self.vault.encrypt(env_oa_key)

        return cfg

    def save(self) -> None:
        """Атомарно сохраняет `user_config.json` в папку AppData / ~/.config."""
        try:
            tmp_path = self.config_file.with_suffix(".tmp")
            payload = json.dumps(asdict(self.config), ensure_ascii=False, indent=2)
            tmp_path.write_text(payload, encoding="utf-8")
            tmp_path.replace(self.config_file)
        except Exception as exc:
            logger.error("Не удалось сохранить конфигурацию %s: %s", self.config_file, exc)

    def get_openrouter_key(self) -> str:
        """Возвращает расшифрованный ключ OpenRouter API."""
        decrypted = self.vault.decrypt(self.config.openrouter_api_key_enc)
        return decrypted or os.environ.get("OPENROUTER_API_KEY", "")

    def set_openrouter_key(self, raw_key: str) -> None:
        """Шифрует и сохраняет ключ OpenRouter API."""
        self.config.openrouter_api_key_enc = self.vault.encrypt(raw_key.strip())
        self.save()

    def get_openai_key(self) -> str:
        """Возвращает расшифрованный ключ OpenAI API."""
        decrypted = self.vault.decrypt(self.config.openai_api_key_enc)
        return decrypted or os.environ.get("OPENAI_API_KEY", "")

    def set_openai_key(self, raw_key: str) -> None:
        """Шифрует и сохраняет ключ OpenAI API."""
        self.config.openai_api_key_enc = self.vault.encrypt(raw_key.strip())
        self.save()
