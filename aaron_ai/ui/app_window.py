# -*- coding: utf-8 -*-
"""
Главное окно десктопного приложения Aaron AI Core v6.1.

Современный интерфейс:
- Левая боковая панель (Sidebar): история диалогов, переключение сессий, создание нового чата, удаление, темы оформления, статус ОЗУ/сети.
- Верхняя панель управления (Header): текущий диалог, селектор режима ИИ (Облако / Локально / Оффлайн), выбор модели, экспорт документов (Word, Excel, PDF).
- Лента сообщений (Chat Feed): стильные карточки пользователя и ассистента с кнопками копирования и экспорта.
- Область ввода: прикрепление файлов (мультивыбор), теги вложений с удалением, поддержка Enter / Shift+Enter.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import time
from tkinter import filedialog, messagebox, simpledialog
from typing import Dict, List, Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None  # type: ignore

from aaron_ai.config.i18n import I18nService
from aaron_ai.config.logger import get_logger
from aaron_ai.config.settings import ConfigManager
from aaron_ai.core.ai_engine import AIEngine
from aaron_ai.core.database import CoreDatabase
from aaron_ai.core.hardware_guard import HardwareGuard
from aaron_ai.core.models import AIResponse, ChatMessage
from aaron_ai.core.vector_memory import VectorMemorySystem
from aaron_ai.services.backup_service import BackupService
from aaron_ai.services.model_downloader import ModelDownloaderService
from aaron_ai.tools.context_parser import ContextParser
from aaron_ai.tools.document_creator import UniversalDocumentCreator
from aaron_ai.platform_compat import GITHUB_REPO_URL, desktop_dir, open_url
from aaron_ai.ui.colab_dialog import ColabDialog
from aaron_ai.ui.memory_dialog import MemoryDialog
from aaron_ai.ui.onboarding_wizard import FirstRunWizard
from aaron_ai.ui.theme import ThemeManager
from aaron_ai.ui.thread_manager import UIThreadExecutor
from aaron_ai.ui.tools_center import ToolsCenter

logger = get_logger("ui.app_window")

AVAILABLE_MODELS = [
    ("free:auto", "⚡ Vortex Free Pool (auto)"),
    ("google/gemma-3-27b-it:free", "Gemma 3 27B (Free)"),
    ("qwen/qwen-2.5-coder-32b-instruct:free", "Qwen 2.5 Coder 32B (Free)"),
    ("meta-llama/llama-3.3-70b-instruct:free", "LLaMA 3.3 70B (Free)"),
    ("gpt-4o-mini", "OpenAI GPT-4o-mini"),
    ("local:huihui4b", "🕊 Huihui NeoHorse 4B — uncensored"),
    ("local:huihui_e2b", "🕊 Huihui Gemma E2B — uncensored"),
    ("local:weak", "Локальный Qwen 2.5 (0.5B ≤ 1.2 ГБ)"),
    ("local:medium", "Локальный Qwen 2.5 (1.5B ≤ 2.2 ГБ)"),
    ("local:strong", "Локальный Qwen 2.5 (3B ≤ 3.5 ГБ)"),
]


class AaronDesktopApp(ctk.CTk if ctk else object):
    """Премиальный десктопный клиент Aaron AI Core v6.1."""

    def __init__(
        self,
        config_mgr: ConfigManager,
        db: CoreDatabase,
        vector_memory: VectorMemorySystem,
        ai_engine: AIEngine,
        i18n: I18nService,
        backup_service: BackupService,
        downloader: ModelDownloaderService,
        start_in_tools: bool = False,
    ) -> None:
        if not ctk:
            raise RuntimeError("Пакет customtkinter не установлен. Запустите: pip install customtkinter")
        super().__init__()

        self.config_mgr = config_mgr
        self.db = db
        self.vector_memory = vector_memory
        self.ai_engine = ai_engine
        self.i18n = i18n
        self.backup_service = backup_service
        self.downloader = downloader
        self.theme = ThemeManager(config_mgr.config.theme)
        self.executor = UIThreadExecutor(self, max_workers=4)
        self._is_closing = False
        self._thinking_card: Optional[ctk.CTkFrame] = None

        self.attached_files: List[Dict[str, str]] = []
        self.session_buttons: Dict[str, ctk.CTkButton] = {}
        self._last_attach_dir = desktop_dir()

        # Инициализация сессий
        sessions = self.db.list_sessions()
        if sessions:
            self.session_id = sessions[0].session_id
            self.session_title = sessions[0].title
        else:
            self.session_id = f"session_{int(time.time())}"
            self.session_title = "Основной диалог"
            self.db.create_session(self.session_id, self.session_title)

        # Конфигурация окна
        self.title("Aaron AI Core v6.1 — Free Edition · VortexCode APIs")
        self.geometry("1240x780")
        self.minsize(1020, 640)
        self.configure(fg_color=self.theme.color("bg"))

        self._build_main_layout()
        self._refresh_sessions_list()
        self._load_active_chat_history()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        if start_in_tools:
            self.after(350, self.open_tools_center)
        elif not self.config_mgr.config.first_run_completed:
            self.after(300, self.open_onboarding_wizard)

    # =========================================================================
    # ПОСТРОЕНИЕ ГРАФИЧЕСКОГО ИНТЕРФЕЙСА
    # =========================================================================

    def _build_main_layout(self) -> None:
        """Создает двухколоночный адаптивный макет: Sidebar + Workspace."""
        # 1. Левая боковая панель
        self.sidebar = ctk.CTkFrame(
            self,
            width=270,
            fg_color=self.theme.color("sidebar_bg"),
            corner_radius=0,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self._build_sidebar_content()

        # 2. Основная рабочая область
        self.workspace = ctk.CTkFrame(
            self,
            fg_color=self.theme.color("bg"),
            corner_radius=0,
        )
        self.workspace.pack(side="right", fill="both", expand=True)

        self._build_workspace_content()

    def _build_sidebar_content(self) -> None:
        """Наполняет боковую панель: логотип, новый чат, список истории и футер."""
        # Логотип и заголовок
        brand_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_frame.pack(fill="x", padx=16, pady=(16, 12))

        logo_title = ctk.CTkLabel(
            brand_frame,
            text="⚡ Aaron AI",
            font=("Segoe UI", 18, "bold"),
            text_color=self.theme.color("accent"),
        )
        logo_title.pack(side="left")

        ver_badge = ctk.CTkLabel(
            brand_frame,
            text="v6.1 Free",
            font=("Segoe UI", 10, "bold"),
            fg_color=self.theme.color("badge_bg"),
            text_color=self.theme.color("cyan"),
            corner_radius=6,
            padx=6,
            pady=2,
        )
        ver_badge.pack(side="right")

        # Кнопка создания нового диалога
        self.btn_new_chat = ctk.CTkButton(
            self.sidebar,
            text="➕  Новый диалог",
            height=38,
            font=("Segoe UI", 13, "bold"),
            fg_color=self.theme.color("accent"),
            hover_color=self.theme.color("accent_hover"),
            text_color=self.theme.color("accent_text"),
            corner_radius=10,
            command=self.create_new_chat,
        )
        self.btn_new_chat.pack(fill="x", padx=14, pady=(0, 14))

        # Заголовок истории диалогов
        hist_label_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        hist_label_frame.pack(fill="x", padx=16, pady=(4, 6))

        ctk.CTkLabel(
            hist_label_frame,
            text="ДИАЛОГИ",
            font=("Segoe UI", 11, "bold"),
            text_color=self.theme.color("text_dim"),
        ).pack(side="left")

        self.lbl_sessions_count = ctk.CTkLabel(
            hist_label_frame,
            text="0",
            font=("Consolas", 10, "bold"),
            text_color=self.theme.color("text_dim"),
        )
        self.lbl_sessions_count.pack(side="right")

        # Список сессий чатов (скроллируемый)
        self.sessions_scroll = ctk.CTkScrollableFrame(
            self.sidebar,
            fg_color="transparent",
            scrollbar_button_color=self.theme.color("panel"),
            scrollbar_button_hover_color=self.theme.color("panel_hover"),
        )
        self.sessions_scroll.pack(fill="both", expand=True, padx=8, pady=4)

        # Разделитель перед футером
        sep = ctk.CTkFrame(self.sidebar, height=1, fg_color=self.theme.color("border"))
        sep.pack(fill="x", padx=14, pady=(8, 8))

        # Нижняя информационная карточка (Hardware Guard & Tools)
        footer_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer_frame.pack(fill="x", padx=12, pady=(0, 14))

        # Виджет мониторинга оборудования
        hw = HardwareGuard.inspect_system()
        hw_str = f"💻 ОЗУ: {hw.available_ram_gb}/{hw.total_ram_gb} ГБ  •  {'🟢 В сети' if hw.is_online else '🟠 Оффлайн'}"
        self.lbl_hw_status = ctk.CTkLabel(
            footer_frame,
            text=hw_str,
            font=("Segoe UI", 10),
            text_color=self.theme.color("text_dim"),
            anchor="w",
        )
        self.lbl_hw_status.pack(fill="x", padx=4, pady=(0, 8))

        # Кнопки нижнего бара: Тема, Бэкап, Настройки
        btns_row1 = ctk.CTkFrame(footer_frame, fg_color="transparent")
        btns_row1.pack(fill="x", pady=2)

        self.theme_menu = ctk.CTkOptionMenu(
            btns_row1,
            values=[name for _, name in self.theme.list_theme_names()],
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            button_color=self.theme.color("panel_hover"),
            button_hover_color=self.theme.color("panel_2"),
            text_color=self.theme.color("text"),
            height=28,
            command=self._on_theme_selected,
        )
        cur_theme_name = next(
            (name for key, name in self.theme.list_theme_names() if key == self.theme.active_theme),
            "🌌 Aurora Midnight",
        )
        self.theme_menu.set(cur_theme_name)
        self.theme_menu.pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            btns_row1,
            text="☁️ Бэкап",
            width=70,
            height=28,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            command=self.create_instant_backup,
        ).pack(side="right")

        self.lbl_neurons = ctk.CTkLabel(
            footer_frame,
            text="🧠 50 neurons: ожидание локальной модели",
            font=("Segoe UI", 10),
            text_color=self.theme.color("cyan"),
            anchor="w",
        )
        self.lbl_neurons.pack(fill="x", padx=4, pady=(2, 6))

        btns_row2 = ctk.CTkFrame(footer_frame, fg_color="transparent")
        btns_row2.pack(fill="x", pady=2)
        ctk.CTkButton(
            btns_row2,
            text="⚙️ Настройки",
            height=30,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            command=self.open_onboarding_wizard,
        ).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ctk.CTkButton(
            btns_row2,
            text="🧰 Tools",
            height=30,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("accent"),
            hover_color=self.theme.color("accent_hover"),
            text_color=self.theme.color("accent_text"),
            command=self.open_tools_center,
        ).pack(side="left", fill="x", expand=True, padx=(3, 0))

        btns_row3 = ctk.CTkFrame(footer_frame, fg_color="transparent")
        btns_row3.pack(fill="x", pady=(4, 0))
        ctk.CTkButton(
            btns_row3,
            text="🧠 Память",
            height=28,
            font=("Segoe UI", 10, "bold"),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            command=self.open_memory_dialog,
        ).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ctk.CTkButton(
            btns_row3,
            text="🛰 Colab",
            height=28,
            font=("Segoe UI", 10, "bold"),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            command=self.open_colab_dialog,
        ).pack(side="left", fill="x", expand=True, padx=(3, 0))

        ctk.CTkButton(
            footer_frame,
            text="🐙 GitHub VortexCode · бесплатные API",
            height=28,
            font=("Segoe UI", 10),
            fg_color="transparent",
            hover_color=self.theme.color("panel_hover"),
            text_color=self.theme.color("text_dim"),
            command=self.open_github_page,
        ).pack(fill="x", pady=(4, 0))

    def _build_workspace_content(self) -> None:
        """Наполняет рабочую область: верхний бар, лента чата, вложения и поле ввода."""
        # 1. Верхний бар инструментов
        self.topbar = ctk.CTkFrame(
            self.workspace,
            height=54,
            fg_color=self.theme.color("surface"),
            corner_radius=0,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        self.topbar.pack(fill="x", side="top")
        self.topbar.pack_propagate(False)

        # Текущее имя диалога (кликабельно для переименования)
        self.lbl_active_title = ctk.CTkLabel(
            self.topbar,
            text=self.session_title,
            font=("Segoe UI", 14, "bold"),
            text_color=self.theme.color("text"),
        )
        self.lbl_active_title.pack(side="left", padx=16)

        btn_rename = ctk.CTkButton(
            self.topbar,
            text="✏️",
            width=28,
            height=28,
            font=("Segoe UI", 12),
            fg_color="transparent",
            hover_color=self.theme.color("panel"),
            command=self.rename_active_chat,
        )
        btn_rename.pack(side="left", padx=(0, 10))

        # Правая группа управления: выбор режима, экспорт, очистка
        ctk.CTkButton(
            self.topbar,
            text="🗑️ Очистить",
            width=80,
            height=30,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("danger_hover"),
            command=self.clear_current_chat,
        ).pack(side="right", padx=(4, 14), pady=12)

        ctk.CTkButton(
            self.topbar,
            text="📊 Excel",
            width=76,
            height=30,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            command=lambda: self.export_active_chat(".xlsx"),
        ).pack(side="right", padx=4, pady=12)

        ctk.CTkButton(
            self.topbar,
            text="📝 Word",
            width=76,
            height=30,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            command=lambda: self.export_active_chat(".docx"),
        ).pack(side="right", padx=4, pady=12)

        # Выбор модели
        model_names = [label for _, label in AVAILABLE_MODELS]
        self.model_selector = ctk.CTkOptionMenu(
            self.topbar,
            values=model_names,
            width=180,
            height=30,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            button_color=self.theme.color("panel_hover"),
            button_hover_color=self.theme.color("panel_2"),
            command=self._on_model_selected,
        )
        cur_model_label = next(
            (label for m_id, label in AVAILABLE_MODELS if m_id == self.config_mgr.config.openrouter_model),
            "⚡ Vortex Free Pool (auto)",
        )
        if self.config_mgr.config.ai_mode == "api" and not self.config_mgr.get_openrouter_key():
            cur_model_label = "⚡ Vortex Free Pool (auto)"
        elif self.config_mgr.config.ai_mode == "local":
            cur_model_label = next(
                (label for m_id, label in AVAILABLE_MODELS if m_id == f"local:{self.config_mgr.config.local_tier}"),
                cur_model_label,
            )
        elif self.config_mgr.config.ai_mode == "colab":
            cur_model_label = f"🛰 Colab · {self.config_mgr.config.colab_model}"
        self.model_selector.set(cur_model_label)
        self.model_selector.pack(side="right", padx=6, pady=12)

        # Селектор режима работы ИИ
        self.mode_selector = ctk.CTkSegmentedButton(
            self.topbar,
            values=["☁️ API", "💻 Local", "🛰 Colab", "🔌 Offline"],
            font=("Segoe UI", 11, "bold"),
            height=30,
            selected_color=self.theme.color("accent"),
            selected_hover_color=self.theme.color("accent_hover"),
            command=self._on_mode_selected,
        )
        mode_map = {"api": "☁️ API", "local": "💻 Local", "colab": "🛰 Colab", "offline": "🔌 Offline"}
        self.mode_selector.set(mode_map.get(self.config_mgr.config.ai_mode, "☁️ API"))
        self.mode_selector.pack(side="right", padx=6, pady=12)

        # 2. Полоса уведомлений / деградации
        self.notice_banner = ctk.CTkLabel(
            self.workspace,
            text="",
            font=("Segoe UI", 11, "bold"),
            text_color=self.theme.color("warning"),
            height=0,
        )
        self.notice_banner.pack(fill="x", padx=16, pady=0)

        # 3. Лента сообщений диалога
        self.messages_scroll = ctk.CTkScrollableFrame(
            self.workspace,
            fg_color="transparent",
            scrollbar_button_color=self.theme.color("panel"),
            scrollbar_button_hover_color=self.theme.color("panel_hover"),
        )
        self.messages_scroll.pack(fill="both", expand=True, padx=16, pady=(6, 4))

        # 4. Трей прикреплённых файлов
        self.attachment_tray = ctk.CTkFrame(self.workspace, fg_color="transparent", height=0)
        self.attachment_tray.pack(fill="x", padx=16, pady=0)

        # 5. Нижняя область ввода сообщений
        bottom_container = ctk.CTkFrame(
            self.workspace,
            fg_color=self.theme.color("surface"),
            corner_radius=14,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        bottom_container.pack(fill="x", padx=16, pady=(4, 12))

        self.btn_attach = ctk.CTkButton(
            bottom_container,
            text="📎  Файл",
            width=86,
            height=42,
            font=("Segoe UI", 12, "bold"),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            corner_radius=10,
            command=self.attach_files,
        )
        self.btn_attach.pack(side="left", padx=8, pady=8)

        self.input_box = ctk.CTkTextbox(
            bottom_container,
            height=48,
            font=("Segoe UI", 13),
            fg_color="transparent",
            text_color=self.theme.color("text"),
            wrap="word",
        )
        self.input_box.pack(side="left", fill="x", expand=True, padx=6, pady=6)
        self.input_box.bind("<Return>", self._handle_return_key)
        self.input_box.bind("<Shift-Return>", self._handle_shift_return_key)

        self.btn_send = ctk.CTkButton(
            bottom_container,
            text="🚀  Отправить",
            width=120,
            height=42,
            font=("Segoe UI", 13, "bold"),
            fg_color=self.theme.color("accent"),
            hover_color=self.theme.color("accent_hover"),
            text_color=self.theme.color("accent_text"),
            corner_radius=10,
            command=self.send_message,
        )
        self.btn_send.pack(side="right", padx=8, pady=8)

        # Подсказка по горячим клавишам
        hint_lbl = ctk.CTkLabel(
            self.workspace,
            text="Enter — отправить сообщение  •  Shift+Enter — новая строка  •  Поддержка PDF, Word, Excel, кода",
            font=("Segoe UI", 10),
            text_color=self.theme.color("text_dim"),
        )
        hint_lbl.pack(side="bottom", pady=(0, 6))

    # =========================================================================
    # РАБОТА С СЕССИЯМИ ЧАТОВ
    # =========================================================================

    def _refresh_sessions_list(self) -> None:
        """Перерисовывает список диалогов в боковой панели."""
        for widget in self.sessions_scroll.winfo_children():
            widget.destroy()
        self.session_buttons.clear()

        sessions = self.db.list_sessions()
        self.lbl_sessions_count.configure(text=str(len(sessions)))

        for sess in sessions:
            is_active = sess.session_id == self.session_id
            bg_col = self.theme.color("sidebar_item_active") if is_active else self.theme.color("sidebar_item")
            border_col = self.theme.color("accent") if is_active else self.theme.color("border")

            row_frame = ctk.CTkFrame(
                self.sessions_scroll,
                fg_color=bg_col,
                corner_radius=8,
                border_width=1,
                border_color=border_col,
                height=38,
            )
            row_frame.pack(fill="x", pady=2)
            row_frame.pack_propagate(False)

            title_cut = sess.title if len(sess.title) <= 24 else sess.title[:22] + "…"
            btn_sess = ctk.CTkButton(
                row_frame,
                text=f"💬 {title_cut}",
                anchor="w",
                font=("Segoe UI", 12, "bold" if is_active else "normal"),
                fg_color="transparent",
                hover_color=self.theme.color("sidebar_item_hover"),
                text_color=self.theme.color("text"),
                command=lambda s_id=sess.session_id, s_title=sess.title: self.switch_session(s_id, s_title),
            )
            btn_sess.pack(side="left", fill="both", expand=True, padx=(4, 0))

            btn_del = ctk.CTkButton(
                row_frame,
                text="✕",
                width=26,
                font=("Segoe UI", 11),
                fg_color="transparent",
                hover_color=self.theme.color("danger_hover"),
                text_color=self.theme.color("text_dim"),
                command=lambda s_id=sess.session_id: self.delete_session(s_id),
            )
            btn_del.pack(side="right", padx=(0, 4))

            self.session_buttons[sess.session_id] = btn_sess

    def create_new_chat(self) -> None:
        """Создает новую сессию диалога и переключается на неё."""
        new_id = f"session_{int(time.time())}"
        new_title = "Новый диалог"
        self.db.create_session(new_id, new_title)
        self.switch_session(new_id, new_title)

    def switch_session(self, session_id: str, title: str) -> None:
        """Переключает активный диалог."""
        self.session_id = session_id
        self.session_title = title
        self.lbl_active_title.configure(text=title)
        self._refresh_sessions_list()
        self._load_active_chat_history()

    def delete_session(self, session_id: str) -> None:
        """Удаляет сессию диалога из базы данных."""
        all_sessions = self.db.list_sessions()
        if len(all_sessions) <= 1:
            # Если это единственный диалог, просто очищаем сообщения
            self.db.clear_session_messages(session_id)
            self._load_active_chat_history()
            return

        self.db.delete_session(session_id)
        if self.session_id == session_id:
            remaining = self.db.list_sessions()
            if remaining:
                self.switch_session(remaining[0].session_id, remaining[0].title)
            else:
                self.create_new_chat()
        else:
            self._refresh_sessions_list()

    def rename_active_chat(self) -> None:
        """Диалог переименования текущей сессии."""
        new_name = simpledialog.askstring("Переименование", "Введите новое название диалога:", initialvalue=self.session_title)
        if new_name and new_name.strip():
            self.session_title = new_name.strip()
            self.db.rename_session(self.session_id, self.session_title)
            self.lbl_active_title.configure(text=self.session_title)
            self._refresh_sessions_list()

    def clear_current_chat(self) -> None:
        """Очищает историю текущего диалога с подтверждением."""
        if messagebox.askyesno("Очистить чат", "Удалить все сообщения из текущего диалога?"):
            self.db.clear_session_messages(self.session_id)
            self._load_active_chat_history()

    # =========================================================================
    # ОТОБРАЖЕНИЕ СООБЩЕНИЙ В ЛЕНТЕ
    # =========================================================================

    def _load_active_chat_history(self) -> None:
        """Загружает сообщения текущего диалога в виде карточек."""
        for w in self.messages_scroll.winfo_children():
            w.destroy()

        history = self.db.get_history(self.session_id, limit=60)
        if not history:
            self._render_welcome_screen()
            return

        for msg in history:
            self._render_message_card(msg)

        self._scroll_to_bottom()

    def _render_welcome_screen(self) -> None:
        """Отображает стильный приветственный экран при пустом чате."""
        welcome_frame = ctk.CTkFrame(self.messages_scroll, fg_color="transparent")
        welcome_frame.pack(fill="both", expand=True, padx=20, pady=30)

        card = ctk.CTkFrame(
            welcome_frame,
            fg_color=self.theme.color("surface"),
            corner_radius=16,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        card.pack(fill="x", padx=30, pady=10)

        ctk.CTkLabel(
            card,
            text="✨ Aaron AI Core v6.1 · Free Edition",
            font=("Segoe UI", 22, "bold"),
            text_color=self.theme.color("accent"),
        ).pack(anchor="w", padx=24, pady=(20, 4))

        sub_text = (
            "Бесплатный мультимодальный ассистент: пул LLM API VortexCode из коробки (без подписок),\n"
            "локальные Qwen 2.5 с активацией 50 нейронов, векторная память и документы .docx / .xlsx / .pdf.\n"
            "Кроссплатформенность: Windows 7+, Linux 5.x+, macOS. Исходники и CLI — на GitHub."
        )
        ctk.CTkLabel(
            card,
            text=sub_text,
            font=("Segoe UI", 12),
            text_color=self.theme.color("text_dim"),
            justify="left",
        ).pack(anchor="w", padx=24, pady=(0, 16))

        # Быстрые стартовые подсказки (Chips)
        prompts_label = ctk.CTkLabel(
            card,
            text="💡 Быстрый старт:",
            font=("Segoe UI", 12, "bold"),
            text_color=self.theme.color("text"),
        )
        prompts_label.pack(anchor="w", padx=24, pady=(4, 6))

        chips = [
            ("📑 Составь технический отчёт", "Составь подробный технический отчёт с описанием архитектуры и ключевых преимуществ проекта."),
            ("📊 Создай таблицу для Excel", "Сгенерируй структурированную таблицу для Excel с финансовым анализом и расчётом рентабельности."),
            ("💻 Напиши скрипт на Python", "Напиши чистый асинхронный скрипт на Python для обработки данных с логированием и обработкой ошибок."),
        ]

        chips_frame = ctk.CTkFrame(card, fg_color="transparent")
        chips_frame.pack(fill="x", padx=20, pady=(0, 20))

        for chip_title, chip_prompt in chips:
            btn = ctk.CTkButton(
                chips_frame,
                text=chip_title,
                height=32,
                font=("Segoe UI", 11),
                fg_color=self.theme.color("panel"),
                hover_color=self.theme.color("panel_hover"),
                corner_radius=8,
                command=lambda p=chip_prompt: self._fill_and_send_prompt(p),
            )
            btn.pack(side="left", padx=4, pady=4)

        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkButton(
            actions,
            text="🧰 Открыть Tools Center",
            height=34,
            font=("Segoe UI", 12, "bold"),
            fg_color=self.theme.color("accent"),
            hover_color=self.theme.color("accent_hover"),
            text_color=self.theme.color("accent_text"),
            command=self.open_tools_center,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            actions,
            text="🐙 GitHub VortexCode",
            height=34,
            font=("Segoe UI", 12),
            fg_color=self.theme.color("panel"),
            hover_color=self.theme.color("panel_hover"),
            command=self.open_github_page,
        ).pack(side="left")

    def _render_message_card(self, msg: ChatMessage) -> ctk.CTkFrame:
        """Создает стильную карточку сообщения (пользователь или ИИ)."""
        is_user = msg.role == "user"
        card_bg = self.theme.color("card_user") if is_user else self.theme.color("card_bot")
        border_col = self.theme.color("border") if not is_user else self.theme.color("accent_dim")

        outer = ctk.CTkFrame(
            self.messages_scroll,
            fg_color=card_bg,
            corner_radius=12,
            border_width=1,
            border_color=border_col,
        )
        outer.pack(fill="x", padx=(40 if is_user else 10, 10 if is_user else 40), pady=6)

        # Верхняя панель карточки (Имя + Вложения + Таймстэмп)
        header = ctk.CTkFrame(outer, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(10, 4))

        role_name = "👤 Вы" if is_user else "🤖 Aaron AI"
        ctk.CTkLabel(
            header,
            text=role_name,
            font=("Segoe UI", 12, "bold"),
            text_color=self.theme.color("accent") if not is_user else self.theme.color("cyan"),
        ).pack(side="left")

        if msg.has_attachment and msg.attachment_meta:
            ctk.CTkLabel(
                header,
                text=f"📎 {msg.attachment_meta}",
                font=("Consolas", 10),
                fg_color=self.theme.color("badge_bg"),
                corner_radius=4,
                padx=6,
                pady=1,
                text_color=self.theme.color("text_dim"),
            ).pack(side="left", padx=8)

        stamp = msg.timestamp or datetime.now().strftime("%H:%M")
        ctk.CTkLabel(
            header,
            text=stamp,
            font=("Segoe UI", 10),
            text_color=self.theme.color("text_dim"),
        ).pack(side="right")

        # Текст сообщения
        body = ctk.CTkTextbox(
            outer,
            font=("Segoe UI", 12),
            fg_color="transparent",
            text_color=self.theme.color("text"),
            wrap="word",
            activate_scrollbars=False,
        )
        body.insert("1.0", msg.content.strip())
        body.configure(state="disabled")

        # Динамический расчёт высоты для аккуратного отображения
        line_count = max(2, min(35, msg.content.count("\n") + len(msg.content) // 65 + 1))
        body.configure(height=line_count * 20 + 8)
        body.pack(fill="x", padx=12, pady=(0, 6))

        # Нижняя панель действий для ответа ассистента (Копировать, Word, Excel)
        if not is_user and msg.content.strip():
            actions = ctk.CTkFrame(outer, fg_color="transparent")
            actions.pack(fill="x", padx=12, pady=(0, 8))

            btn_copy = ctk.CTkButton(
                actions,
                text="📋 Копировать",
                width=100,
                height=24,
                font=("Segoe UI", 10),
                fg_color=self.theme.color("panel"),
                hover_color=self.theme.color("panel_hover"),
                corner_radius=6,
            )
            btn_copy.configure(command=lambda c=msg.content, b=btn_copy: self.copy_to_clipboard(c, b))
            btn_copy.pack(side="left", padx=(0, 6))

            ctk.CTkButton(
                actions,
                text="📝 В Word",
                width=80,
                height=24,
                font=("Segoe UI", 10),
                fg_color=self.theme.color("panel"),
                hover_color=self.theme.color("panel_hover"),
                corner_radius=6,
                command=lambda c=msg.content: self.export_snippet(c, ".docx"),
            ).pack(side="left", padx=4)

            ctk.CTkButton(
                actions,
                text="📊 В Excel",
                width=80,
                height=24,
                font=("Segoe UI", 10),
                fg_color=self.theme.color("panel"),
                hover_color=self.theme.color("panel_hover"),
                corner_radius=6,
                command=lambda c=msg.content: self.export_snippet(c, ".xlsx"),
            ).pack(side="left", padx=4)

        return outer

    def _scroll_to_bottom(self) -> None:
        """Плавный скролл к последнему сообщению."""
        try:
            self.messages_scroll.after(60, lambda: self.messages_scroll._parent_canvas.yview_moveto(1.0))
        except Exception:
            pass

    # =========================================================================
    # ВЛОЖЕНИЯ И ОТПРАВКА СООБЩЕНИЙ
    # =========================================================================

    def attach_files(self) -> None:
        """Позволяет выбрать несколько файлов (PDF, DOCX, XLSX, TXT, PY и др.)."""
        code_patterns = (
            "*.py *.pyw *.js *.mjs *.ts *.tsx *.jsx *.c *.h *.cpp *.hpp *.cc *.cs *.java *.go *.rs "
            "*.rb *.php *.swift *.kt *.kts *.sql *.sh *.bash *.zsh *.bat *.ps1 *.yaml *.yml *.toml "
            "*.ini *.cfg *.conf *.xml *.tex *.json *.md *.html *.htm *.css *.scss *.vue *.svelte "
            "*.ipynb *.log"
        )
        filetypes = [
            ("Все поддерживаемые", "*.pdf *.docx *.rtf *.odt *.xlsx *.xlsm *.xls *.csv *.txt " + code_patterns),
            ("Документы Word / PDF", "*.pdf *.docx *.rtf *.odt"),
            ("Таблицы Excel / CSV", "*.xlsx *.xlsm *.xls *.csv"),
            ("Исходный код и текст", "*.txt " + code_patterns),
            ("Все файлы", "*"),
        ]
        initial = self._last_attach_dir if self._last_attach_dir.is_dir() else desktop_dir()
        paths = filedialog.askopenfilenames(
            title="Выберите файлы для анализа",
            initialdir=str(initial),
            filetypes=filetypes,
        )
        if not paths:
            return
        self._last_attach_dir = Path(paths[0]).parent

        for p_str in paths:
            p = Path(p_str)
            text_extracted = ContextParser.extract_text(p)
            if not text_extracted.strip():
                messagebox.showwarning("Файл", f"Не удалось извлечь текст из файла:\n{p.name}")
                continue
            self.attached_files.append({"name": p.name, "content": text_extracted})

        self._refresh_attachment_tray()

    def _refresh_attachment_tray(self) -> None:
        """Отображает прикрепленные файлы в виде удобных плашек с крестиком удаления."""
        for w in self.attachment_tray.winfo_children():
            w.destroy()

        if not self.attached_files:
            return

        tray_inner = ctk.CTkFrame(
            self.attachment_tray,
            fg_color=self.theme.color("surface"),
            corner_radius=8,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        tray_inner.pack(fill="x", pady=(2, 4))

        ctk.CTkLabel(
            tray_inner,
            text=f"📎 Вложения ({len(self.attached_files)}):",
            font=("Segoe UI", 11, "bold"),
            text_color=self.theme.color("accent"),
        ).pack(side="left", padx=(10, 6), pady=4)

        for idx, item in enumerate(self.attached_files):
            pill = ctk.CTkFrame(tray_inner, fg_color=self.theme.color("panel"), corner_radius=6)
            pill.pack(side="left", padx=4, pady=4)

            name_cut = item["name"] if len(item["name"]) <= 20 else item["name"][:18] + "…"
            ctk.CTkLabel(
                pill,
                text=name_cut,
                font=("Consolas", 10),
                text_color=self.theme.color("text"),
            ).pack(side="left", padx=(6, 4))

            ctk.CTkButton(
                pill,
                text="✕",
                width=18,
                height=18,
                font=("Segoe UI", 9),
                fg_color="transparent",
                hover_color=self.theme.color("danger_hover"),
                command=lambda i=idx: self._remove_attachment(i),
            ).pack(side="right", padx=(0, 4))

    def _remove_attachment(self, index: int) -> None:
        if 0 <= index < len(self.attached_files):
            self.attached_files.pop(index)
            self._refresh_attachment_tray()

    def _handle_return_key(self, event: object) -> str:
        self.send_message()
        return "break"

    def _handle_shift_return_key(self, event: object) -> None:
        self.input_box.insert("insert", "\n")

    def _fill_and_send_prompt(self, prompt_text: str) -> None:
        self.input_box.delete("1.0", "end")
        self.input_box.insert("1.0", prompt_text)
        self.send_message()

    def send_message(self) -> None:
        """Отправляет запрос пользователя и запускает фоновый процесс генерации ответа."""
        prompt = self.input_box.get("1.0", "end-1c").strip()
        if not prompt and not self.attached_files:
            return

        self.input_box.delete("1.0", "end")
        files_snapshot = list(self.attached_files)
        context_parts = []
        try:
            memory_matches = self.vector_memory.search_relevant(prompt, top_k=5) if prompt else []
        except Exception:
            memory_matches = []
        if memory_matches:
            memory_lines = [
                f"• {node.title} ({node.category}): {node.content}" for node, _score in memory_matches
            ]
            context_parts.append("=== ДОЛГОСРОЧНАЯ ПАМЯТЬ (используй, если уместно) ===\n" + "\n".join(memory_lines))
        context_parts.extend(
            f"--- ФАЙЛ: {item['name']} ---\n{item['content']}" for item in files_snapshot
        )
        context_block = "\n\n".join(context_parts)
        attachment_meta = ", ".join(item["name"] for item in files_snapshot)

        # Сохраняем сообщение пользователя в зашифрованную БД
        self.db.log_message(
            self.session_id,
            "user",
            prompt,
            has_attachment=bool(files_snapshot),
            attachment_meta=attachment_meta,
        )

        # Автоматическое имя диалога по первому сообщению
        history_before = self.db.get_history(self.session_id, limit=2)
        if len(history_before) <= 1 and (self.session_title == "Новый диалог" or self.session_title == "Основной диалог"):
            auto_title = prompt[:28].replace("\n", " ") + ("…" if len(prompt) > 28 else "")
            self.session_title = auto_title
            self.db.rename_session(self.session_id, auto_title)
            self.lbl_active_title.configure(text=auto_title)
            self._refresh_sessions_list()

        # Отображаем сообщение пользователя в ленте
        user_msg = ChatMessage(
            role="user",
            content=prompt,
            timestamp=datetime.now().strftime("%H:%M"),
            has_attachment=bool(files_snapshot),
            attachment_meta=attachment_meta,
        )
        self._render_message_card(user_msg)

        # Карточка ожидания ответа
        self._thinking_card = ctk.CTkFrame(
            self.messages_scroll,
            fg_color=self.theme.color("card_bot"),
            corner_radius=12,
            border_width=1,
            border_color=self.theme.color("accent"),
        )
        self._thinking_card.pack(fill="x", padx=(10, 40), pady=6)
        ctk.CTkLabel(
            self._thinking_card,
            text="🤖 Aaron AI генерирует ответ...",
            font=("Segoe UI", 12, "bold"),
            text_color=self.theme.color("accent"),
        ).pack(padx=16, pady=12)

        self._scroll_to_bottom()

        # Блокируем кнопки на время генерации
        self.btn_send.configure(state="disabled", text="⏳ Ожидание...")
        self.btn_attach.configure(state="disabled")

        prior_history = self.db.get_history(self.session_id, limit=30)

        def _task() -> AIResponse:
            res = self.ai_engine.generate(
                prompt=prompt or "Проанализируй прикреплённые документы.",
                history=prior_history,
                context_block=context_block,
            )
            self.db.log_message(self.session_id, "assistant", res.text)
            return res

        def _on_done(res: AIResponse) -> None:
            if self._thinking_card:
                try:
                    self._thinking_card.destroy()
                except Exception:
                    pass
                self._thinking_card = None

            self.attached_files.clear()
            self._refresh_attachment_tray()

            if res.fallback_notice:
                self.notice_banner.configure(text=f"⚠️ {res.fallback_notice}")
            else:
                self.notice_banner.configure(text="")

            bot_msg = ChatMessage(
                role="assistant",
                content=res.text,
                timestamp=datetime.now().strftime("%H:%M"),
            )
            self._render_message_card(bot_msg)
            self._scroll_to_bottom()
            self._refresh_hw_status()

        def _on_err(exc: Exception) -> None:
            if self._thinking_card:
                try:
                    self._thinking_card.destroy()
                except Exception:
                    pass
                self._thinking_card = None

            err_msg = ChatMessage(
                role="assistant",
                content=f"⚠️ Произошла ошибка при выполнении запроса: {exc}",
                timestamp=datetime.now().strftime("%H:%M"),
            )
            self._render_message_card(err_msg)
            self._scroll_to_bottom()

        def _on_finally() -> None:
            self.btn_send.configure(state="normal", text="🚀  Отправить")
            self.btn_attach.configure(state="normal")

        self.executor.submit_task(
            task_fn=_task,
            on_success=_on_done,
            on_error=_on_err,
            on_finally=_on_finally,
        )

    # =========================================================================
    # ЭКСПОРТ И БУФЕР ОБМЕНА
    # =========================================================================

    def copy_to_clipboard(self, text: str, button_widget: Optional[ctk.CTkButton] = None) -> None:
        """Копирует текст в буфер обмена операционной системы с визуальным подтверждением."""
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            if button_widget:
                orig_text = button_widget.cget("text")
                button_widget.configure(text="✅ Скопировано!")
                self.after(1400, lambda: button_widget.configure(text=orig_text))
        except Exception as exc:
            logger.warning("Не удалось скопировать в буфер: %s", exc)

    def export_snippet(self, content: str, ext: str) -> None:
        """Экспортирует отдельный фрагмент ответа в документ."""
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = desktop_dir() / f"Aaron_AI_{stamp}{ext}"
        saved = UniversalDocumentCreator.save_document(target, content, title="Aaron AI Document")
        messagebox.showinfo("Экспорт завершён", f"Файл успешно сохранён на Рабочий стол:\n{saved.name}")

    def export_active_chat(self, ext: str) -> None:
        """Экспортирует весь текущий диалог в Word или Excel."""
        history = self.db.get_history(self.session_id, limit=100)
        if not history:
            messagebox.showwarning("Экспорт", "В текущем диалоге нет сообщений для экспорта.")
            return

        lines: List[str] = []
        for msg in history:
            role = "Пользователь" if msg.role == "user" else "Aaron AI"
            lines.append(f"### {role} ({msg.timestamp}):\n{msg.content}\n")

        full_content = "\n".join(lines)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = "".join(c for c in self.session_title if c.isalnum() or c in " _-")[:30].strip() or "Chat"
        target = desktop_dir() / f"Aaron_{safe_title}_{stamp}{ext}"

        saved = UniversalDocumentCreator.save_document(target, full_content, title=self.session_title)
        messagebox.showinfo("Экспорт завершён", f"Диалог успешно экспортирован:\n{saved}")

    def create_instant_backup(self) -> None:
        """Создает мгновенный защищенный архив бэкапа базы данных."""
        res = self.backup_service.create_backup_archive(note=f"Manual Backup ({self.session_title})")
        if res.get("success"):
            messagebox.showinfo(
                "Резервная копия создана",
                f"Архив успешно сохранён в AppData:\n{res.get('filename')}\n\nSHA-256:\n{res.get('sha256')[:24]}…",
            )
        else:
            messagebox.showerror("Ошибка", "Не удалось создать резервную копию.")

    # =========================================================================
    # СЕЛЕКТОРЫ И НАСТРОЙКИ
    # =========================================================================

    def _on_mode_selected(self, value: str) -> None:
        mode_map = {"☁️ API": "api", "💻 Local": "local", "🛰 Colab": "colab", "🔌 Offline": "offline"}
        chosen = mode_map.get(value, "api")
        self.config_mgr.config.ai_mode = chosen
        self.config_mgr.save()
        if chosen == "colab" and not self.config_mgr.config.colab_url:
            self.open_colab_dialog()
        self._refresh_hw_status()

    def _on_model_selected(self, label: str) -> None:
        for model_id, m_label in AVAILABLE_MODELS:
            if m_label == label:
                if model_id.startswith("local:"):
                    tier = model_id.split(":", 1)[1]
                    self.config_mgr.config.ai_mode = "local"
                    self.config_mgr.config.local_tier = tier
                elif model_id == "free:auto":
                    self.config_mgr.config.ai_mode = "api"
                    try:
                        self.ai_engine.free_router.set_preferred_model("auto")
                    except Exception:
                        pass
                else:
                    self.config_mgr.config.ai_mode = "api"
                    self.config_mgr.config.openrouter_model = model_id
                self.config_mgr.save()
                self._refresh_hw_status()
                break

    def _on_theme_selected(self, theme_label: str) -> None:
        for key, name in self.theme.list_theme_names():
            if name == theme_label:
                self.theme.set_theme(key)
                self.config_mgr.config.theme = key
                self.config_mgr.save()
                self._apply_theme_colors()
                break

    def _apply_theme_colors(self) -> None:
        """Мгновенно обновляет палитру открытого окна при смене темы."""
        self.configure(fg_color=self.theme.color("bg"))
        self.sidebar.configure(
            fg_color=self.theme.color("sidebar_bg"),
            border_color=self.theme.color("border"),
        )
        self.workspace.configure(fg_color=self.theme.color("bg"))
        self.topbar.configure(
            fg_color=self.theme.color("surface"),
            border_color=self.theme.color("border"),
        )
        self.btn_new_chat.configure(
            fg_color=self.theme.color("accent"),
            hover_color=self.theme.color("accent_hover"),
            text_color=self.theme.color("accent_text"),
        )
        self.btn_send.configure(
            fg_color=self.theme.color("accent"),
            hover_color=self.theme.color("accent_hover"),
            text_color=self.theme.color("accent_text"),
        )
        self._refresh_sessions_list()
        self._load_active_chat_history()

    def _refresh_hw_status(self) -> None:
        hw = HardwareGuard.inspect_system()
        mode = self.config_mgr.config.ai_mode
        mode_str = mode.upper()
        self.lbl_hw_status.configure(
            text=f"💻 {mode_str}  •  ОЗУ: {hw.available_ram_gb}/{hw.total_ram_gb} ГБ  •  {'🟢 В сети' if hw.is_online else '🟠 Оффлайн'}"
        )
        try:
            mode_value = {"api": "☁️ API", "local": "💻 Local", "colab": "🛰 Colab", "offline": "🔌 Offline"}.get(mode, "☁️ API")
            self.mode_selector.set(mode_value)
            if mode == "colab":
                self.model_selector.set(f"🛰 Colab · {self.config_mgr.config.colab_model}")
            elif mode == "local":
                label = next(
                    (lbl for mid, lbl in AVAILABLE_MODELS if mid == f"local:{self.config_mgr.config.local_tier}"),
                    None,
                )
                if label:
                    self.model_selector.set(label)
        except Exception:
            pass
        try:
            status = self.ai_engine.graft_status()
            current = status.get("current") or {}
            if current:
                self.lbl_neurons.configure(
                    text=f"🧠 50 neurons: активны · {status.get('model', 'local')}",
                    text_color=self.theme.color("success"),
                )
            else:
                self.lbl_neurons.configure(
                    text="🧠 50 neurons: ожидание локальной модели",
                    text_color=self.theme.color("cyan"),
                )
        except Exception:
            pass

    def open_tools_center(self) -> None:
        try:
            ToolsCenter(
                self,
                config_mgr=self.config_mgr,
                downloader=self.downloader,
                ai_engine=self.ai_engine,
                theme=self.theme,
                on_model_downloaded=self._refresh_hw_status,
            )
        except Exception as exc:
            messagebox.showerror("Tools Center", f"Не удалось открыть Tools Center:\n{exc}")

    def open_github_page(self) -> None:
        open_url(GITHUB_REPO_URL)

    def open_memory_dialog(self) -> None:
        try:
            MemoryDialog(
                self,
                config_mgr=self.config_mgr,
                vector_memory=self.vector_memory,
                db=self.db,
                theme=self.theme,
                on_changed=self._refresh_sessions_list,
            )
        except Exception as exc:
            messagebox.showerror("Память", f"Не удалось открыть память:\n{exc}")

    def open_colab_dialog(self) -> None:
        try:
            ColabDialog(
                self,
                config_mgr=self.config_mgr,
                ai_engine=self.ai_engine,
                downloader=self.downloader,
                theme=self.theme,
                on_model_downloaded=self._refresh_hw_status,
                on_mode_changed=self._refresh_hw_status,
            )
        except Exception as exc:
            messagebox.showerror("Google Colab", f"Не удалось открыть каталог Colab:\n{exc}")

    def open_onboarding_wizard(self) -> None:
        FirstRunWizard(
            master=self,
            config_mgr=self.config_mgr,
            i18n=self.i18n,
            theme=self.theme,
            executor=self.executor,
            downloader=self.downloader,
            on_complete=self._refresh_hw_status,
        )

    def on_closing(self) -> None:
        """Корректно останавливает потоки и освобождает память перед закрытием."""
        if self._is_closing:
            return
        self._is_closing = True
        logger.info("Завершение работы Aaron AI Desktop Suite...")
        try:
            self.executor.shutdown()
        except Exception:
            pass
        try:
            self.ai_engine.unload_local_model()
        except Exception:
            pass
        try:
            self.db.close()
        except Exception:
            pass
        try:
            self.vector_memory.close()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass
