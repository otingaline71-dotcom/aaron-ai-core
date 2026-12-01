# -*- coding: utf-8 -*-
"""Модуль криптографической защиты API-ключей и локальных секретов БД (Fernet AES-128-CBC + HMAC-SHA256)."""
from __future__ import annotations

import base64
import hashlib
import os
import platform
from pathlib import Path
from typing import Optional

from aaron_ai.config.logger import get_logger

logger = get_logger("config.security")

try:
    from cryptography.fernet import Fernet, InvalidToken
    CRYPTO_AVAILABLE = True
except ImportError:
    Fernet = None  # type: ignore
    InvalidToken = Exception  # type: ignore
    CRYPTO_AVAILABLE = False


class SecretVault:
    """Шифрование и дешифрование API-ключей, OAuth-токенов и конфиденциальных полей SQLite."""

    ENC_PREFIX = "enc:v1:"

    def __init__(self, key_path: Path) -> None:
        self.key_path = key_path
        self._key: bytes = self._load_or_create_key()
        self._fernet = Fernet(self._key) if CRYPTO_AVAILABLE else None
        if not CRYPTO_AVAILABLE:
            logger.warning(
                "Пакет 'cryptography' не установлен. Используется резервное обфусцированное хранение PBKDF2-XOR. "
                "Для промышленного шифрования установите: pip install cryptography"
            )

    def _derive_machine_salt(self) -> bytes:
        machine_id = f"{platform.node()}|{platform.system()}|{os.environ.get('USERNAME', os.environ.get('USER', 'aaron'))}"
        return hashlib.sha256(machine_id.encode("utf-8")).digest()

    def _load_or_create_key(self) -> bytes:
        self.key_path.parent.mkdir(parents=True, exist_ok=True)
        if self.key_path.exists():
            try:
                raw = self.key_path.read_bytes().strip()
                if len(raw) == 44:
                    return raw
            except Exception as exc:
                logger.error("Не удалось прочитать мастер-ключ %s: %s", self.key_path, exc)

        if CRYPTO_AVAILABLE:
            key = Fernet.generate_key()
        else:
            dk = hashlib.pbkdf2_hmac("sha256", os.urandom(32), self._derive_machine_salt(), 100_000, dklen=32)
            key = base64.urlsafe_b64encode(dk)

        try:
            self.key_path.write_bytes(key)
        except Exception as exc:
            logger.error("Ошибка сохранения мастер-ключа: %s", exc)
        return key

    def encrypt(self, plaintext: Optional[str]) -> str:
        """Шифрует строку и добавляет префикс `enc:v1:`."""
        if not plaintext:
            return ""
        if plaintext.startswith(self.ENC_PREFIX):
            return plaintext
        raw_bytes = plaintext.encode("utf-8")
        if self._fernet is not None:
            token = self._fernet.encrypt(raw_bytes).decode("ascii")
            return f"{self.ENC_PREFIX}{token}"
        # Fallback XOR с ключом при отсутствии пакета cryptography
        key_stream = hashlib.sha256(self._key).digest()
        xored = bytes(b ^ key_stream[i % len(key_stream)] for i, b in enumerate(raw_bytes))
        return f"{self.ENC_PREFIX}{base64.urlsafe_b64encode(xored).decode('ascii')}"

    def decrypt(self, ciphertext: Optional[str]) -> str:
        """Дешифрует строку с префиксом `enc:v1:`. Если строка не зашифрована, возвращает как есть."""
        if not ciphertext:
            return ""
        if not ciphertext.startswith(self.ENC_PREFIX):
            return ciphertext
        payload = ciphertext[len(self.ENC_PREFIX):]
        try:
            if self._fernet is not None:
                return self._fernet.decrypt(payload.encode("ascii")).decode("utf-8")
            raw = base64.urlsafe_b64decode(payload.encode("ascii"))
            key_stream = hashlib.sha256(self._key).digest()
            plain = bytes(b ^ key_stream[i % len(key_stream)] for i, b in enumerate(raw))
            return plain.decode("utf-8")
        except (InvalidToken, Exception) as exc:
            logger.warning("Не удалось расшифровать секрет: %s", exc)
            return ""
