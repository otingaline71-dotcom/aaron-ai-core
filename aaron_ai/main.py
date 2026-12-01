# -*- coding: utf-8 -*-
"""
Чистая точка входа (Entry Point) десктопного продукта Aaron AI Core v6.1.

Обеспечивает:
1. Явную регистрацию `AppUserModelID` через `ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID`
   ДО создания окна CustomTkinter (для отображения фирменной иконки `.ico` на нижней Панели задач Windows).
2. Автоматический бэкап SQLite базы данных перед стартом.
3. Автоматическое создание ярлыков на Рабочем столе и в меню «Пуск».
4. Инициализацию `GoogleAuthService` (локальный сервер OAuth `localhost:8080` + Fernet-шифрование токенов).
"""

from __future__ import annotations

import ctypes
from pathlib import Path
import platform
import sys

# Поддержка прямого запуска `python aaron_ai/main.py` и `python -m aaron_ai.main`
if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr is not None and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aaron_ai import __version__
from aaron_ai.config.i18n import I18nService
from aaron_ai.config.logger import setup_logging
from aaron_ai.config.settings import ConfigManager
from aaron_ai.core.ai_engine import AIEngine
from aaron_ai.core.database import CoreDatabase
from aaron_ai.core.vector_memory import VectorMemorySystem
from aaron_ai.installer.desktop_shortcut import (
    APP_USER_MODEL_ID,
    apply_window_icon_cross_platform,
    create_all_shortcuts,
    set_windows_app_user_model_id,
)
from aaron_ai.services.auth_service import GoogleAuthService
from aaron_ai.services.backup_service import BackupService
from aaron_ai.services.model_downloader import ModelDownloaderService
from aaron_ai.ui.app_window import AaronDesktopApp


def register_windows_taskbar_identity() -> None:
    """Прописывает ExplicitAppUserModelID процесса для корректной иконки на Панели задач Windows."""
    if platform.system().lower() == "windows":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
        except Exception:
            set_windows_app_user_model_id(APP_USER_MODEL_ID)


def build_application(
    app_dir: Path | None = None,
) -> tuple[
    ConfigManager,
    CoreDatabase,
    VectorMemorySystem,
    AIEngine,
    I18nService,
    BackupService,
    ModelDownloaderService,
    GoogleAuthService,
]:
    """Инициализирует все слои приложения (Dependency Injection контейнер) без глобального состояния."""
    config_mgr = ConfigManager(app_dir=app_dir)
    logger = setup_logging(config_mgr.logs_dir)
    logger.info("Инициализация Aaron AI Core v6.1 (AppData: %s)", config_mgr.app_dir)

    i18n = I18nService(lang=config_mgr.config.language)
    db = CoreDatabase(
        db_path=config_mgr.db_path,
        vault=config_mgr.vault,
        backups_dir=config_mgr.backups_dir,
        auto_backup=config_mgr.config.auto_backup_on_start,
    )
    vector_memory = VectorMemorySystem(db_path=config_mgr.vector_db_path)
    try:
        from aaron_ai.services.legacy_migration import migrate as migrate_legacy_memory

        migrate_legacy_memory(config_mgr.app_dir, db, vector_memory)
    except Exception as exc:
        logger.warning("Импорт старой памяти пропущен: %s", exc)
    ai_engine = AIEngine(config_mgr=config_mgr, vector_memory=vector_memory, i18n=i18n)
    backup_service = BackupService(config_mgr=config_mgr)
    downloader = ModelDownloaderService(
        models_dir=config_mgr.models_dir,
        timeout_sec=config_mgr.config.network_timeout_sec,
    )
    auth_service = GoogleAuthService(config_mgr=config_mgr, preferred_port=8080)
    return config_mgr, db, vector_memory, ai_engine, i18n, backup_service, downloader, auth_service


def main() -> int:
    """Точка входа для десктопного приложения и PyInstaller-сборки."""
    if "--version" in sys.argv:
        print(f"Aaron AI Core {__version__}")
        return 0
    # 1. Регистрируем AppUserModelID ДО создания окна CustomTkinter
    register_windows_taskbar_identity()

    # 2. Инициализируем сервисы и автоматический бэкап SQLite
    (
        config_mgr,
        db,
        vector_memory,
        ai_engine,
        i18n,
        backup_service,
        downloader,
        auth_service,
    ) = build_application()

    # 3. Автоматически проверяем/создаём ярлыки на Рабочем столе и в меню «Пуск»
    project_root = Path(__file__).resolve().parent.parent
    icon_candidate = project_root / "aaron_ai" / "assets" / "logo.ico"
    if not icon_candidate.is_file():
        icon_candidate = project_root / "logo.ico"
    create_all_shortcuts(project_root=project_root, icon_path=icon_candidate)

    # 4. Запускаем графический интерфейс и назначаем иконку Панели задач
    app = AaronDesktopApp(
        config_mgr=config_mgr,
        db=db,
        vector_memory=vector_memory,
        ai_engine=ai_engine,
        i18n=i18n,
        backup_service=backup_service,
        downloader=downloader,
        start_in_tools=("--tools" in sys.argv),
    )
    setattr(app, "auth_service", auth_service)
    apply_window_icon_cross_platform(app, icon_candidate)
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
