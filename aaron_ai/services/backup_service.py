# -*- coding: utf-8 -*-
"""Сервис резервного копирования базы данных и синхронизации с Google Drive OAuth 2.0."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Optional
import zipfile

import requests

from aaron_ai.config.logger import get_logger
from aaron_ai.config.settings import ConfigManager

logger = get_logger("services.backup_service")


class BackupService:
    """Создание подписанных SHA-256 архивов `.aaronpkg` и облачная выгрузка в Google Drive."""

    def __init__(self, config_mgr: ConfigManager, project_root: Optional[Path] = None) -> None:
        self.config_mgr = config_mgr
        self.project_root = project_root or Path.cwd()

    def find_credentials_json(self) -> Optional[Path]:
        for candidate in (
            self.project_root / "credentials.json",
            self.project_root / "credentials.json.json",
            self.config_mgr.app_dir / "credentials.json",
        ):
            if candidate.is_file():
                return candidate
        return None

    def create_backup_archive(self, note: str = "Scheduled Backup") -> Dict[str, Any]:
        """Упаковывает SQLite БД и `user_config.json` в архив `.aaronpkg` с контрольной суммой SHA-256."""
        try:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            archive_path = self.config_mgr.backups_dir / f"aaron_backup_{stamp}.aaronpkg"

            with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for db_file in (self.config_mgr.db_path, self.config_mgr.vector_db_path, self.config_mgr.config_file):
                    if db_file.is_file():
                        zf.write(db_file, arcname=db_file.name)
                manifest = {
                    "app": "Aaron AI Core v6.1",
                    "timestamp": datetime.now().isoformat(),
                    "note": note,
                }
                zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

            sha256_hash = hashlib.sha256(archive_path.read_bytes()).hexdigest()
            logger.info("Создан архив резервной копии: %s (SHA-256: %s)", archive_path.name, sha256_hash[:16])
            return {
                "success": True,
                "filepath": str(archive_path),
                "filename": archive_path.name,
                "sha256": sha256_hash,
            }
        except Exception as exc:
            logger.error("Ошибка создания архива резервной копии: %s", exc)
            return {"success": False, "error": str(exc)}

    def upload_to_google_drive(self, archive_path: Path, access_token: str) -> Dict[str, Any]:
        """Выгружает `.aaronpkg` в Google Drive API v3 с таймаутом 30 секунд."""
        if not archive_path.is_file():
            return {"success": False, "error": "Файл бэкапа не найден"}
        try:
            boundary = "===aaron_drive_multipart==="
            metadata = json.dumps({"name": archive_path.name, "mimeType": "application/zip"}).encode("utf-8")
            file_bytes = archive_path.read_bytes()
            body = (
                f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode("utf-8")
                + metadata
                + f"\r\n--{boundary}\r\nContent-Type: application/zip\r\n\r\n".encode("utf-8")
                + file_bytes
                + f"\r\n--{boundary}--\r\n".encode("utf-8")
            )
            resp = requests.post(
                "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": f"multipart/related; boundary={boundary}",
                },
                data=body,
                timeout=30,
            )
            resp.raise_for_status()
            return {"success": True, "drive_id": resp.json().get("id", "")}
        except requests.RequestException as exc:
            logger.warning("Ошибка выгрузки бэкапа в Google Drive: %s", exc)
            return {"success": False, "error": str(exc)}
