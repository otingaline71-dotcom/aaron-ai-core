# -*- coding: utf-8 -*-
"""Потокобезопасный диспетчер фоновых задач для CustomTkinter (UIThreadExecutor)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import threading
from typing import Any, Callable, Optional

from aaron_ai.config.logger import get_logger

logger = get_logger("ui.thread_manager")


class UIThreadExecutor:
    """
    Выполняет блокирующие операции (сеть, диск, ИИ-инференс) в пуле фоновых потоков
    и доставляет коллбэки строго в главный поток GUI через `widget.after(0, ...)`.
    """

    def __init__(self, root_widget: Any, max_workers: int = 4) -> None:
        self._root = root_widget
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="AaronWorker")
        self._shutdown_event = threading.Event()

    def run_in_ui(self, callback: Callable[[], None]) -> None:
        """Безопасно планирует выполнение функции в главном потоке CustomTkinter."""
        if self._shutdown_event.is_set():
            return
        try:
            self._root.after(0, callback)
        except Exception as exc:
            logger.debug("Не удалось запланировать UI-коллбэк: %s", exc)

    def submit_task(
        self,
        task_fn: Callable[[], Any],
        on_success: Optional[Callable[[Any], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
        on_finally: Optional[Callable[[], None]] = None,
    ) -> None:
        """Запускает `task_fn` в фоновом потоке и вызывает обработчики в UI-потоке."""
        if self._shutdown_event.is_set():
            return

        def _worker() -> None:
            try:
                result = task_fn()
                if on_success and not self._shutdown_event.is_set():
                    self.run_in_ui(lambda r=result: on_success(r))
            except Exception as exc:
                logger.error("Ошибка в фоновой задаче: %s", exc, exc_info=True)
                if on_error and not self._shutdown_event.is_set():
                    self.run_in_ui(lambda e=exc: on_error(e))
            finally:
                if on_finally and not self._shutdown_event.is_set():
                    self.run_in_ui(on_finally)

        self._pool.submit(_worker)

    def shutdown(self) -> None:
        """Останавливает приём новых задач и освобождает пул потоков при выходе."""
        self._shutdown_event.set()
        try:
            self._pool.shutdown(wait=False, cancel_futures=True)
        except Exception as exc:
            logger.debug("Ошибка при остановке пула потоков: %s", exc)
