# -*- coding: utf-8 -*-
"""Потокобезопасная база данных SQLite с прозрачным шифрованием секретов (Fernet) и авто-бэкапом при запуске."""
from __future__ import annotations

import contextlib
from datetime import datetime
from pathlib import Path
import shutil
import sqlite3
import threading
from typing import Iterator, List, Optional

from aaron_ai.config.logger import get_logger
from aaron_ai.config.security import SecretVault
from aaron_ai.core.models import ChatMessage, ChatSession

logger = get_logger("core.database")

SENSITIVE_KEY_MARKERS = ("key", "token", "secret", "password", "oauth")


class CoreDatabase:
    """Потокобезопасное хранилище чатов, протоколов и зашифрованных настроек (`check_same_thread=False`)."""

    def __init__(
        self,
        db_path: Path,
        vault: SecretVault,
        backups_dir: Optional[Path] = None,
        auto_backup: bool = True,
    ) -> None:
        self.db_path = db_path
        self.vault = vault
        self.backups_dir = backups_dir
        self.lock = threading.Lock()
        self._rlock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None

        if auto_backup and self.db_path.is_file() and self.backups_dir is not None:
            self.create_startup_backup(self.backups_dir)

        self._init_schema()

    def _get_connection(self) -> sqlite3.Connection:
        if self._conn is None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False,
                timeout=30.0,
            )
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
        return self._conn

    @contextlib.contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Потокобезопасный контекстный менеджер транзакций."""
        with self._rlock:
            with self.lock:
                conn = self._get_connection()
                try:
                    yield conn
                    conn.commit()
                except Exception as exc:
                    conn.rollback()
                    logger.error("Ошибка транзакции SQLite (%s): %s", self.db_path.name, exc)
                    raise

    def create_startup_backup(self, backups_dir: Path, max_snapshots: int = 10) -> Optional[Path]:
        """Создаёт консистентный бэкап SQLite при каждом запуске приложения и ротирует старые копии."""
        try:
            backups_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            dst_path = backups_dir / f"chats_startup_{stamp}.db"
            with self._rlock:
                with self.lock:
                    if self.db_path.is_file():
                        src_conn = sqlite3.connect(str(self.db_path), timeout=15.0)
                        dst_conn = sqlite3.connect(str(dst_path), timeout=15.0)
                        with dst_conn:
                            src_conn.backup(dst_conn)
                        dst_conn.close()
                        src_conn.close()
                    else:
                        return None

            snapshots = sorted(backups_dir.glob("chats_startup_*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
            for old_file in snapshots[max_snapshots:]:
                try:
                    old_file.unlink()
                except OSError:
                    pass
            logger.info("Автоматический бэкап БД при запуске создан: %s", dst_path)
            return dst_path
        except Exception as exc:
            logger.warning("Не удалось создать стартовый бэкап SQLite, резервное копирование файлом: %s", exc)
            try:
                dst_fallback = backups_dir / f"chats_startup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                shutil.copy2(self.db_path, dst_fallback)
                return dst_fallback
            except Exception:
                return None

    def _init_schema(self) -> None:
        with self.transaction() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    session_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content_enc TEXT NOT NULL,
                    has_attachment INTEGER DEFAULT 0,
                    attachment_meta TEXT DEFAULT '',
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def _is_sensitive_key(self, key: str) -> bool:
        k_low = key.lower()
        return any(marker in k_low for marker in SENSITIVE_KEY_MARKERS)

    def set_setting(self, key: str, value: str) -> None:
        """Сохраняет настройку; чувствительные ключи автоматически шифруются через SecretVault."""
        stored = self.vault.encrypt(str(value)) if self._is_sensitive_key(key) else str(value)
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value;",
                (key, stored),
            )

    def get_setting(self, key: str, default: str = "") -> str:
        with self.transaction() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?;", (key,)).fetchone()
            if not row:
                return default
            raw_val = str(row["value"])
            if raw_val.startswith(SecretVault.ENC_PREFIX) or self._is_sensitive_key(key):
                return self.vault.decrypt(raw_val) or default
            return raw_val

    def create_session(self, session_id: str, title: str = "Новый диалог") -> None:
        with self.transaction() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO chat_sessions (session_id, title) VALUES (?, ?);",
                (session_id, title),
            )

    def rename_session(self, session_id: str, new_title: str) -> None:
        with self.transaction() as conn:
            conn.execute(
                "UPDATE chat_sessions SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE session_id = ?;",
                (new_title, session_id),
            )

    def delete_session(self, session_id: str) -> None:
        with self.transaction() as conn:
            conn.execute("DELETE FROM chat_messages WHERE session_id = ?;", (session_id,))
            conn.execute("DELETE FROM chat_sessions WHERE session_id = ?;", (session_id,))

    def clear_session_messages(self, session_id: str) -> None:
        with self.transaction() as conn:
            conn.execute("DELETE FROM chat_messages WHERE session_id = ?;", (session_id,))

    def list_sessions(self) -> List[ChatSession]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT session_id, title, updated_at FROM chat_sessions ORDER BY updated_at DESC;"
            ).fetchall()
            return [
                ChatSession(
                    session_id=row["session_id"],
                    title=row["title"],
                    updated_at=str(row["updated_at"]),
                )
                for row in rows
            ]

    def log_message(
        self,
        session_id: str,
        role: str,
        content: str,
        has_attachment: bool = False,
        attachment_meta: str = "",
    ) -> None:
        """Сохраняет сообщение в БД, шифруя текст сообщения через SecretVault (Fernet)."""
        encrypted_content = self.vault.encrypt(content)
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO chat_messages (session_id, role, content_enc, has_attachment, attachment_meta) "
                "VALUES (?, ?, ?, ?, ?);",
                (session_id, role, encrypted_content, int(has_attachment), attachment_meta),
            )
            conn.execute(
                "UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE session_id = ?;",
                (session_id,),
            )

    def get_history(self, session_id: str, limit: int = 80) -> List[ChatMessage]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT role, content_enc, timestamp, has_attachment, attachment_meta "
                "FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT ?;",
                (session_id, limit),
            ).fetchall()
            messages: List[ChatMessage] = []
            for row in reversed(rows):
                decrypted = self.vault.decrypt(row["content_enc"])
                messages.append(
                    ChatMessage(
                        role=row["role"],
                        content=decrypted,
                        timestamp=str(row["timestamp"]),
                        has_attachment=bool(row["has_attachment"]),
                        attachment_meta=row["attachment_meta"] or "",
                    )
                )
            return messages

    def close(self) -> None:
        """Корректно фиксирует транзакции и закрывает соединение SQLite при выходе из приложения."""
        with self._rlock:
            with self.lock:
                if self._conn is not None:
                    try:
                        self._conn.commit()
                        self._conn.close()
                        logger.info("Соединение с базой данных %s закрыто.", self.db_path.name)
                    except Exception as exc:
                        logger.error("Ошибка при закрытии БД: %s", exc)
                    finally:
                        self._conn = None
