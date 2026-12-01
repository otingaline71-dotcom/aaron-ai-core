# -*- coding: utf-8 -*-
"""Мастер первичной настройки (First-Run Onboarding Wizard) при первом запуске приложения."""
from __future__ import annotations

from typing import Callable, Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None  # type: ignore

from aaron_ai.config.i18n import I18nService
from aaron_ai.config.settings import ConfigManager
from aaron_ai.core.hardware_guard import HardwareGuard
from aaron_ai.platform_compat import GITHUB_REPO_URL, open_url
from aaron_ai.services.model_downloader import ModelDownloaderService
from aaron_ai.services.system_probe import detect_system
from aaron_ai.ui.theme import ThemeManager
from aaron_ai.ui.thread_manager import UIThreadExecutor


class FirstRunWizard(ctk.CTkToplevel if ctk else object):
    """Интерактивный мастер первого запуска: выбор языка, диагностика ОЗУ, ввод API-ключа или скачивание модели."""

    def __init__(
        self,
        master: object,
        config_mgr: ConfigManager,
        i18n: I18nService,
        theme: ThemeManager,
        executor: UIThreadExecutor,
        downloader: ModelDownloaderService,
        on_complete: Optional[Callable[[], None]] = None,
    ) -> None:
        if not ctk:
            return
        super().__init__(master)
        self.config_mgr = config_mgr
        self.i18n = i18n
        self.theme = theme
        self.executor = executor
        self.downloader = downloader
        self.on_complete = on_complete

        self.title("Aaron AI Core v6.1 — Free First-Run Setup")
        self.geometry("720x640")
        self.configure(fg_color=self.theme.color("bg"))
        self.transient(master)
        self.grab_set()

        hw = HardwareGuard.inspect_system()

        card = ctk.CTkFrame(
            self,
            fg_color=self.theme.color("surface"),
            corner_radius=16,
            border_width=1,
            border_color=self.theme.color("accent"),
        )
        card.pack(fill="both", expand=True, padx=20, pady=20)

        self.title_lbl = ctk.CTkLabel(
            card,
            text=self.i18n.tr(
                "🚀 Aaron AI Core v6.1 (тегін) — Бастапқы баптау шебері",
                "🚀 Добро пожаловать в Aaron AI Core v6.1 (Free) — Первичная настройка",
                "🚀 Welcome to Aaron AI Core v6.1 (Free) — First-Run Setup",
            ),
            font=("Segoe UI", 17, "bold"),
            text_color=self.theme.color("accent"),
        )
        self.title_lbl.pack(anchor="w", padx=20, pady=(18, 6))

        try:
            sys_profile = detect_system()
            sys_text = sys_profile.pretty()
        except Exception:
            sys_text = "Система: автоматически"
        hw_text = (
            f"🖥️ {sys_text}\n"
            f"ОЗУ {hw.total_ram_gb} ГБ (свободно {hw.available_ram_gb} ГБ) • "
            f"CPU: {hw.cpu_cores} ядер • Сеть: {'Online' if hw.is_online else 'Offline'} • "
            f"Рекомендация: {'Локальная модель ≤ 4 ГБ + 50 нейронов' if hw.recommended_mode == 'local' else 'Бесплатный пул VortexCode (лёгкий режим)'}"
        )
        ctk.CTkLabel(
            card,
            text=hw_text,
            font=("Consolas", 11),
            text_color=self.theme.color("dim"),
        ).pack(anchor="w", padx=20, pady=(0, 12))

        # 1. Выбор языка интерфейса (KZ / RU / EN)
        ctk.CTkLabel(
            card,
            text="1. Язык интерфейса и ответов ИИ / Interface Language:",
            font=("Segoe UI", 13, "bold"),
            text_color=self.theme.color("text"),
        ).pack(anchor="w", padx=20, pady=(6, 4))

        self.lang_seg = ctk.CTkSegmentedButton(
            card,
            values=["🇰🇿 KZ", "🇷🇺 RU", "🇬🇧 EN"],
            command=self._on_lang_select,
        )
        lang_map = {"kz": "🇰🇿 KZ", "ru": "🇷🇺 RU", "en": "🇬🇧 EN"}
        self.lang_seg.set(lang_map.get(self.config_mgr.config.language, "🇷🇺 RU"))
        self.lang_seg.pack(anchor="w", padx=20, pady=(0, 12))

        # 2. Режим работы и API-ключ (шифруется через Fernet)
        ctk.CTkLabel(
            card,
            text="2. Выберите режим работы ИИ:",
            font=("Segoe UI", 13, "bold"),
            text_color=self.theme.color("text"),
        ).pack(anchor="w", padx=20, pady=(4, 4))

        self.mode_var = ctk.StringVar(value=hw.recommended_mode if hw.recommended_mode in ("api", "local") else "api")
        ctk.CTkRadioButton(
            card,
            text="☁️ Облачный режим — бесплатный пул VortexCode (0 МБ ОЗУ, ключ не обязателен)",
            variable=self.mode_var,
            value="api",
        ).pack(anchor="w", padx=24, pady=3)
        ctk.CTkRadioButton(
            card,
            text="💻 Локальная оффлайн-модель с Hugging Face (Qwen 2.5 GGUF — гарантированно < 4 ГБ ОЗУ)",
            variable=self.mode_var,
            value="local",
        ).pack(anchor="w", padx=24, pady=3)

        ctk.CTkLabel(
            card,
            text="3. API-ключ OpenRouter / OpenAI (необязательно, шифруется алгоритмом Fernet AES-128):",
            font=("Segoe UI", 12, "bold"),
            text_color=self.theme.color("text"),
        ).pack(anchor="w", padx=20, pady=(12, 4))

        self.api_key_entry = ctk.CTkEntry(
            card,
            placeholder_text="sk-or-v1-... (оставьте пустым для бесплатного облачного канала)",
            width=580,
            show="•",
        )
        existing_key = self.config_mgr.get_openrouter_key()
        if existing_key:
            self.api_key_entry.insert(0, existing_key)
        self.api_key_entry.pack(anchor="w", padx=20, pady=(0, 6))

        links = ctk.CTkFrame(card, fg_color="transparent")
        links.pack(fill="x", padx=20, pady=(0, 4))
        ctk.CTkButton(
            links,
            text="🐙 GitHub VortexCode",
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            width=170,
            command=lambda: open_url(GITHUB_REPO_URL),
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            links,
            text="🧰 Tools Center (CLI, 50 нейронов, API)",
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            width=260,
            command=self._open_tools,
        ).pack(side="left")

        # 4. Опциональная предзагрузка лёгкой оффлайн-модели
        dl_row = ctk.CTkFrame(card, fg_color="transparent")
        dl_row.pack(fill="x", padx=20, pady=6)

        self.dl_btn = ctk.CTkButton(
            dl_row,
            text="⬇️ Скачать лёгкую оффлайн-модель Qwen 0.5B (~490 МБ)",
            fg_color=self.theme.color("panel_2"),
            hover_color=self.theme.color("border"),
            command=self._start_model_download,
        )
        self.dl_btn.pack(side="left")

        self.dl_status_lbl = ctk.CTkLabel(
            dl_row,
            text="✓ Готова к скачиванию" if not self.downloader.is_downloaded("weak") else "✓ Модель уже скачана",
            font=("Segoe UI", 11),
            text_color=self.theme.color("dim"),
        )
        self.dl_status_lbl.pack(side="left", padx=12)

        # Кнопка завершения онбординга
        ctk.CTkButton(
            card,
            text="✅ Сохранить настройки и начать работу",
            fg_color=self.theme.color("accent"),
            hover_color=self.theme.color("accent_hover"),
            height=40,
            font=("Segoe UI", 13, "bold"),
            command=self._finish_wizard,
        ).pack(fill="x", padx=20, pady=(18, 16), side="bottom")

    def _on_lang_select(self, value: str) -> None:
        code = "kz" if "KZ" in value else ("en" if "EN" in value else "ru")
        self.i18n.set_lang(code)
        self.config_mgr.config.language = code

    def _start_model_download(self) -> None:
        self.dl_btn.configure(state="disabled", text="⏳ Загрузка GGUF...")

        def _progress(ratio: float, done: int, total: int) -> None:
            pct = int(ratio * 100)
            self.executor.run_in_ui(
                lambda p=pct: self.dl_status_lbl.configure(text=f"Скачано: {p}%")
            )

        self.executor.submit_task(
            task_fn=lambda: self.downloader.download_model("weak", progress_cb=_progress),
            on_success=lambda p: self.dl_status_lbl.configure(text=f"✅ Скачана: {p.name} · 🧠 50 нейронов активированы"),
            on_error=lambda e: self.dl_status_lbl.configure(text=f"⚠️ Ошибка: {e}"),
            on_finally=lambda: self.dl_btn.configure(state="normal", text="⬇️ Скачать лёгкую оффлайн-модель Qwen 0.5B"),
        )

    def _open_tools(self) -> None:
        try:
            if hasattr(self.master, "open_tools_center"):
                self.master.open_tools_center()
            else:
                open_url(GITHUB_REPO_URL)
        except Exception:
            open_url(GITHUB_REPO_URL)

    def _finish_wizard(self) -> None:
        raw_key = self.api_key_entry.get().strip()
        if raw_key:
            self.config_mgr.set_openrouter_key(raw_key)
        self.config_mgr.config.ai_mode = self.mode_var.get()
        self.config_mgr.config.first_run_completed = True
        self.config_mgr.save()
        if self.on_complete:
            self.on_complete()
        self.destroy()
