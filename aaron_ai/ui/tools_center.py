# -*- coding: utf-8 -*-
"""Tools Center: system-aware installer, Vortex CLI, 50-neuron graft, free API pool.

The window is shared by the modern Aaron desktop app and exposes every new
cross-platform tool without blocking the Tk main loop.
"""

from __future__ import annotations

import os
from pathlib import Path
import queue
from tkinter import messagebox
import subprocess
import threading
import time
from typing import List, Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None  # type: ignore

from aaron_ai.config.settings import ConfigManager
from aaron_ai.core.free_llm_router import get_free_router
from aaron_ai.core.models import LOCAL_MODEL_CATALOG
from aaron_ai.integrations import vortex_cli
from aaron_ai.platform_compat import GITHUB_REPO_URL, open_url
from aaron_ai.services.installer import build_vortex_plan, execute_plan
from aaron_ai.services.model_downloader import ModelDownloaderService
from aaron_ai.services.system_probe import detect_system, profile_from_choice
from aaron_ai.ui.theme import ThemeManager


OS_CHOICES = [
    "Автоопределение",
    "Windows 7",
    "Windows 8",
    "Windows 8.1",
    "Windows 10",
    "Windows 11",
    "Linux 4.x (legacy)",
    "Linux 5.x",
    "Linux 6.x",
    "Linux 7.x",
    "macOS 10.13",
    "macOS 11",
    "macOS 12",
    "macOS 13",
    "macOS 14",
    "macOS 15",
]


class ToolsCenter(ctk.CTkToplevel if ctk else object):
    def __init__(
        self,
        master,
        config_mgr: ConfigManager,
        downloader: ModelDownloaderService,
        ai_engine=None,
        theme: Optional[ThemeManager] = None,
        on_model_downloaded=None,
    ) -> None:
        if not ctk:
            raise RuntimeError("customtkinter не установлен")
        super().__init__(master)
        self.config_mgr = config_mgr
        self.downloader = downloader
        self.ai_engine = ai_engine
        self.theme = theme or ThemeManager(config_mgr.config.theme)
        self.router = get_free_router()
        self.on_model_downloaded = on_model_downloaded
        self._proc: Optional[subprocess.Popen] = None
        self._reader_thread: Optional[threading.Thread] = None
        self._busy = False
        self._log_queue: "queue.Queue[str]" = queue.Queue()

        self.title("Aaron AI — Tools Center")
        self.geometry("940x760")
        self.minsize(780, 600)
        self.configure(fg_color=self.theme.color("bg"))
        self.transient(master)
        self.after(80, self._pump_logs)
        self._build()
        self._refresh_status()

    # ------------------------------------------------------------------ UI

    def _card(self, parent, title: str, subtitle: str = ""):
        card = ctk.CTkFrame(
            parent,
            fg_color=self.theme.color("surface"),
            corner_radius=14,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        card.pack(fill="x", padx=14, pady=6)
        ctk.CTkLabel(
            card,
            text=title,
            font=("Segoe UI", 14, "bold"),
            text_color=self.theme.color("text"),
            anchor="w",
        ).pack(fill="x", padx=16, pady=(12, 0))
        if subtitle:
            ctk.CTkLabel(
                card,
                text=subtitle,
                font=("Segoe UI", 10),
                text_color=self.theme.color("text_dim"),
                anchor="w",
                justify="left",
                wraplength=820,
            ).pack(fill="x", padx=16, pady=(2, 0))
        return card

    def _btn(self, parent, text: str, command, accent: bool = False, width: int = 0):
        btn = ctk.CTkButton(
            parent,
            text=text,
            command=command,
            height=32,
            font=("Segoe UI", 11, "bold"),
            fg_color=self.theme.color("accent") if accent else self.theme.color("panel"),
            hover_color=self.theme.color("accent_hover") if accent else self.theme.color("panel_hover"),
            text_color=self.theme.color("accent_text") if accent else self.theme.color("text"),
            corner_radius=8,
        )
        if width:
            btn.configure(width=width)
        return btn

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color=self.theme.color("sidebar_bg"), corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(
            header,
            text="⚡ Aaron AI · Tools Center",
            font=("Segoe UI", 20, "bold"),
            text_color=self.theme.color("accent"),
        ).pack(side="left", padx=18, pady=14)
        self._btn(header, "GitHub VortexCode", self._open_github, accent=True).pack(side="right", padx=(4, 14), pady=10)
        ctk.CTkLabel(
            header,
            text="Free APIs · no subscriptions · Win7+ / Linux / macOS",
            font=("Segoe UI", 10),
            text_color=self.theme.color("text_dim"),
        ).pack(side="right", padx=8)

        body = ctk.CTkScrollableFrame(self, fg_color=self.theme.color("bg"))
        body.pack(fill="both", expand=True, padx=4, pady=4)

        # ============================================================ SYSTEM
        sys_card = self._card(
            body,
            "🖥️ Система и установка VortexCode CLI",
            "Определение ОС/ядра, адаптивные команды и portable-установка прямо с GitHub (без git, работает на Win7).",
        )
        row = ctk.CTkFrame(sys_card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(10, 6))
        ctk.CTkLabel(row, text="ОС / версия:", font=("Segoe UI", 11), text_color=self.theme.color("text_dim")).pack(side="left")
        self.os_choice = ctk.CTkOptionMenu(
            row,
            values=OS_CHOICES,
            height=30,
            width=230,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            button_color=self.theme.color("panel_hover"),
            text_color=self.theme.color("text"),
            command=lambda _v: self._refresh_status(),
        )
        self.os_choice.set("Автоопределение")
        self.os_choice.pack(side="left", padx=8)
        ctk.CTkLabel(
            row,
            text="AI-подбор команд",
            font=("Segoe UI", 11),
            text_color=self.theme.color("text_dim"),
        ).pack(side="left", padx=(18, 4))
        self.ai_switch = ctk.CTkSwitch(row, text="", width=40, progress_color=self.theme.color("accent"))
        self.ai_switch.select()
        self.ai_switch.pack(side="left")

        self.lbl_system = ctk.CTkLabel(
            sys_card,
            text="…",
            font=("Consolas", 10),
            text_color=self.theme.color("text_dim"),
            anchor="w",
            justify="left",
            wraplength=840,
        )
        self.lbl_system.pack(fill="x", padx=16, pady=(4, 4))

        row2 = ctk.CTkFrame(sys_card, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=(2, 12))
        self.btn_install = self._btn(row2, "⬇️ Скачать / установить Vortex CLI", self._install_vortex, accent=True)
        self.btn_install.pack(side="left", padx=(0, 6))
        self._btn(row2, "🚀 Запустить в терминале", self._launch_external).pack(side="left", padx=4)
        self._btn(row2, "📁 Папка установки", self._open_vendor_dir).pack(side="left", padx=4)
        self._btn(row2, "🌐 Открыть GitHub", self._open_github).pack(side="left", padx=4)

        # ============================================================ CONSOLE
        con_card = self._card(
            body,
            "⌨️ Vortex CLI · встроенная консоль",
            "Если установка ещё не выполнена, ввод работает через бесплатный LLM-пул VortexCode напрямую.",
        )
        self.console = ctk.CTkTextbox(
            con_card,
            height=190,
            font=("Consolas", 11),
            fg_color=self.theme.color("code_bg"),
            text_color=self.theme.color("text"),
            wrap="word",
        )
        self.console.pack(fill="x", padx=16, pady=(8, 6))
        self.console.insert("end", "Готово. Введите запрос или /help.\n")
        self.console.configure(state="disabled")
        entry_row = ctk.CTkFrame(con_card, fg_color="transparent")
        entry_row.pack(fill="x", padx=16, pady=(0, 12))
        self.console_input = ctk.CTkEntry(
            entry_row,
            placeholder_text="Спросите бесплатный Vortex API или введите команду…",
            font=("Segoe UI", 12),
            height=34,
        )
        self.console_input.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.console_input.bind("<Return>", lambda _e: self._send_console())
        self._btn(entry_row, "Отправить", self._send_console, accent=True, width=100).pack(side="left", padx=2)
        self._btn(entry_row, "Стоп", self._stop_console, width=64).pack(side="left", padx=2)

        # ============================================================ NEURONS
        neu_card = self._card(
            body,
            "🧠 50 нейронов для локальной модели",
            "После скачивания GGUF-модели автоматически активируется специальный Python-файл с 50 нейронами — это synaptic graft, который подстраивает «мозг» модели под пользователя.",
        )
        self.lbl_neurons = ctk.CTkLabel(
            neu_card,
            text="…",
            font=("Consolas", 10),
            text_color=self.theme.color("text_dim"),
            anchor="w",
            justify="left",
            wraplength=840,
        )
        self.lbl_neurons.pack(fill="x", padx=16, pady=(6, 4))
        row3 = ctk.CTkFrame(neu_card, fg_color="transparent")
        row3.pack(fill="x", padx=16, pady=(2, 12))
        self.tier_menu = ctk.CTkOptionMenu(
            row3,
            values=[f"{k} — {v.title}" for k, v in LOCAL_MODEL_CATALOG.items()],
            height=30,
            width=250,
            font=("Segoe UI", 11),
            fg_color=self.theme.color("panel"),
            button_color=self.theme.color("panel_hover"),
            text_color=self.theme.color("text"),
        )
        self.tier_menu.set(f"weak — {LOCAL_MODEL_CATALOG['weak'].title}")
        self.tier_menu.pack(side="left", padx=(0, 8))
        self.btn_download = self._btn(row3, "⬇️ Скачать модель + 50 нейронов", self._download_model, accent=True)
        self.btn_download.pack(side="left", padx=4)
        self._btn(row3, "Активировать сейчас", self._activate_graft).pack(side="left", padx=4)
        self._btn(row3, "📁 Модели", self._open_models_dir).pack(side="left", padx=4)
        progress_row = ctk.CTkFrame(neu_card, fg_color="transparent")
        progress_row.pack(fill="x", padx=16, pady=(0, 12))
        self.progress = ctk.CTkProgressBar(progress_row, height=8, progress_color=self.theme.color("accent"))
        self.progress.set(0)
        self.progress.pack(side="left", fill="x", expand=True)
        self.progress_lbl = ctk.CTkLabel(
            progress_row, text="0%", font=("Consolas", 10, "bold"),
            text_color=self.theme.color("accent"), width=58,
        )
        self.progress_lbl.pack(side="left", padx=(8, 0))

        # ============================================================ FREE POOL
        api_card = self._card(
            body,
            "🌐 Бесплатный пул LLM API (VortexCode)",
            "Zero-auth провайдеры + бесплатные ключи Groq / Gemini / OpenRouter / Z.AI / Cohere / NVIDIA. Автоматический failover и circuit breaker.",
        )
        self.lbl_pool = ctk.CTkLabel(
            api_card,
            text="…",
            font=("Consolas", 10),
            text_color=self.theme.color("text_dim"),
            anchor="w",
            justify="left",
            wraplength=840,
        )
        self.lbl_pool.pack(fill="x", padx=16, pady=(6, 4))
        row4 = ctk.CTkFrame(api_card, fg_color="transparent")
        row4.pack(fill="x", padx=16, pady=(2, 6))
        self._btn(row4, "Обновить каталог", self._refresh_catalog).pack(side="left", padx=(0, 4))
        self._btn(row4, "Сбросить кулдауны", self._clear_cooldowns).pack(side="left", padx=4)
        ctk.CTkLabel(row4, text="Стратегия:", font=("Segoe UI", 10), text_color=self.theme.color("text_dim")).pack(side="left", padx=(16, 4))
        self.strategy_menu = ctk.CTkOptionMenu(
            row4,
            values=["priority", "latency_weighted", "least_used", "round_robin"],
            height=28,
            width=160,
            font=("Segoe UI", 10),
            fg_color=self.theme.color("panel"),
            button_color=self.theme.color("panel_hover"),
            text_color=self.theme.color("text"),
            command=self._set_strategy,
        )
        try:
            self.strategy_menu.set(self.router.get_strategy())
        except Exception:
            self.strategy_menu.set("priority")
        self.strategy_menu.pack(side="left")
        row5 = ctk.CTkFrame(api_card, fg_color="transparent")
        row5.pack(fill="x", padx=16, pady=(2, 12))
        self.key_provider = ctk.CTkOptionMenu(
            row5,
            values=["groq", "gemini", "openrouter", "zai", "cohere", "nvidia"],
            height=30,
            width=130,
            font=("Segoe UI", 10),
            fg_color=self.theme.color("panel"),
            button_color=self.theme.color("panel_hover"),
            text_color=self.theme.color("text"),
        )
        self.key_provider.set("groq")
        self.key_provider.pack(side="left", padx=(0, 6))
        self.key_entry = ctk.CTkEntry(row5, placeholder_text="Бесплатный API-ключ (необязательно)", height=30, show="*")
        self.key_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self._btn(row5, "Сохранить ключ", self._save_key).pack(side="left")

        # ============================================================ COLAB / MEMORY
        colab_card = self._card(
            body,
            "🛰 Google Colab · Huihui-ai uncensored · Память",
            "Каталог моделей с проверкой каждого узла, автоподбор под железо ПК/Colab и восстановление старой памяти.",
        )
        colab_row = ctk.CTkFrame(colab_card, fg_color="transparent")
        colab_row.pack(fill="x", padx=16, pady=(8, 4))
        self._btn(colab_row, "🛰 Открыть каталог Colab", self._open_colab, accent=True).pack(side="left", padx=(0, 6))
        self._btn(colab_row, "🧠 Память", self._open_memory).pack(side="left", padx=4)
        self._btn(colab_row, "HuggingFace huihui-ai", self._open_hf).pack(side="left", padx=4)
        self.lbl_colab = ctk.CTkLabel(
            colab_card, text="…", font=("Consolas", 10), text_color=self.theme.color("text_dim"),
            anchor="w", justify="left", wraplength=840,
        )
        self.lbl_colab.pack(fill="x", padx=16, pady=(2, 12))

        # ============================================================ LOG
        log_card = self._card(body, "📜 Журнал операций", "Все команды, установка, скачивание и ответы AI записываются сюда.")
        self.log = ctk.CTkTextbox(
            log_card,
            height=150,
            font=("Consolas", 10),
            fg_color=self.theme.color("code_bg"),
            text_color=self.theme.color("text_dim"),
            wrap="word",
        )
        self.log.pack(fill="x", padx=16, pady=(6, 12))
        self.log.configure(state="disabled")

    # ------------------------------------------------------------------ helpers

    def _selected_profile(self):
        choice = self.os_choice.get()
        if choice == "Автоопределение":
            return detect_system()
        label = choice.strip()
        low = label.lower()
        if low.startswith("windows"):
            version = "Windows " + label.split(" ", 1)[1]
            return profile_from_choice("windows", version)
        if low.startswith("linux"):
            raw = label.split(" ", 1)[1].split(" ")[0]
            kernel = "Linux " + raw.split(".")[0]
            return profile_from_choice("linux", kernel)
        if low.startswith("macos"):
            return profile_from_choice("macos", label.split(" ", 1)[1])
        return detect_system()

    def _refresh_status(self) -> None:
        try:
            profile = self._selected_profile()
            self.lbl_system.configure(
                text=f"{profile.pretty()}\nPython {profile.python_version} | shell={profile.shell} | pkg={profile.package_manager or '—'} | "
                f"Venom VENV={'да' if profile.has_venv else 'нет'} | git={'да' if profile.has_git else 'нет'}"
            )
            if profile.notes:
                self.lbl_system.configure(text=self.lbl_system.cget("text") + "\n⚠ " + "; ".join(profile.notes))
        except Exception as exc:
            self.lbl_system.configure(text=f"Ошибка определения системы: {exc}")
        try:
            st = vortex_cli.status()
            state = "установлен" if st["installed"] else "не установлен"
            mode = "lite/Python 3.8" if st["lite"] else "full"
            self.lbl_system.configure(text=self.lbl_system.cget("text") + f"\nVortex CLI: {state} ({mode}) → {st['dir']}")
        except Exception:
            pass
        self._refresh_graft()
        self._refresh_pool()
        self._refresh_colab()

    def _refresh_graft(self) -> None:
        try:
            if self.ai_engine is not None:
                status = self.ai_engine.graft_status()
            else:
                from aaron_ai.core.neural_graft import get_neural_graft

                status = get_neural_graft(self.config_mgr.models_dir).summary()
            current = status.get("current") or {}
            active = status.get("summary", {}).get("active_models", [])
            self.lbl_neurons.configure(
                text=(
                    f"Модель: {status.get('model', '—')}\n"
                    f"50 нейронов: {'АКТИВНЫ' if current else 'ожидают скачивания'}\n"
                    f"Активных моделей с graft: {len(active)}\n"
                    + (f"Pack: {current.get('pack_path')}" if current else "")
                )
            )
        except Exception as exc:
            self.lbl_neurons.configure(text=f"NeuralGraft: {exc}")

    def _refresh_pool(self) -> None:
        try:
            nodes = self.router.list_nodes_status()
            summary = self.router.get_active_summary()
            healthy = sum(1 for n in nodes if str(n.get("status", "")).lower() in ("active", "ready", "closed", "ok", "healthy"))
            self.lbl_pool.configure(
                text=f"{summary} | узлов: {len(nodes)} | здоровых: {healthy} | состояние: {self.router.state_file}"
            )
        except Exception as exc:
            self.lbl_pool.configure(text=f"Free pool: {exc}")

    def _refresh_colab(self) -> None:
        try:
            cfg = self.config_mgr.config
            label = getattr(self, "lbl_colab", None)
            if label is None:
                return
            label.configure(
                text=(f"URL: {cfg.colab_url or 'не подключён'} · model: {cfg.colab_model} · "
                      f"folder: {cfg.colab_folder}")
            )
        except Exception:
            pass

    def _append_log(self, text: str) -> None:
        stamp = time.strftime("%H:%M:%S")
        self._log_queue.put(f"[{stamp}] {text}")

    def _append_console(self, text: str) -> None:
        def apply():
            try:
                self.console.configure(state="normal")
                self.console.insert("end", text + "\n")
                self.console.see("end")
                self.console.configure(state="disabled")
            except Exception:
                pass
        try:
            self.after(0, apply)
        except Exception:
            pass

    def _pump_logs(self) -> None:
        try:
            lines: List[str] = []
            while True:
                try:
                    lines.append(self._log_queue.get_nowait())
                except queue.Empty:
                    break
            if lines:
                box = getattr(self, "log", None)
                if box is not None:
                    box.configure(state="normal")
                    box.insert("end", "\n".join(lines) + "\n")
                    box.see("end")
                    box.configure(state="disabled")
        except Exception:
            pass
        try:
            self.after(120, self._pump_logs)
        except Exception:
            pass

    def _run_bg(self, title: str, func) -> None:
        if self._busy:
            self._append_log("Уже выполняется другая операция…")
            return
        self._busy = True
        self._append_log(f"▶ {title}")

        def worker():
            try:
                func()
            except Exception as exc:
                self._append_log(f"Ошибка: {exc}")
            finally:
                self._busy = False
                self.after(0, self._refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    # ------------------------------------------------------------------ actions

    def _install_vortex(self) -> None:
        profile = self._selected_profile()
        if not messagebox.askyesno(
            "Проверка системы",
            f"Определена система:\n{profile.pretty()}\n\n"
            "Продолжить скачивание/установку VortexCode CLI?\n"
            "(ОС/версию можно изменить в выпадающем списке выше.)",
            parent=self,
        ):
            return
        use_ai = bool(self.ai_switch.get())

        def job():
            plan = build_vortex_plan(profile=profile, use_ai=use_ai, log=self._append_log)
            self._append_log(plan.describe()[:3000])
            result = execute_plan(plan, log=self._append_log)
            if result.success:
                self._append_log("✅ VortexCode CLI установлен. Нажмите «Запустить в терминале» или пишите в консоль ниже.")
            else:
                self._append_log(f"❌ Установка не завершена: {result.error}")

        self._run_bg("Установка VortexCode CLI", job)

    def _launch_external(self) -> None:
        if not vortex_cli.is_installed():
            self._append_log("Vortex CLI не установлен — сначала нажмите «Скачать / установить».")
            return
        if vortex_cli.launch_external():
            self._append_log("Терминал Vortex CLI запущен.")
        else:
            self._append_log("Не удалось открыть внешний терминал; используйте встроенную консоль.")
            self._start_embedded_proc()

    def _open_github(self) -> None:
        open_url(GITHUB_REPO_URL)
        self._append_log(f"GitHub: {GITHUB_REPO_URL}")

    def _open_colab(self) -> None:
        try:
            if hasattr(self.master, "open_colab_dialog"):
                self.master.open_colab_dialog()
            else:
                self._append_log("Откройте каталог Colab из боковой панели 🛰 Colab.")
        except Exception as exc:
            self._append_log(f"Colab: {exc}")

    def _open_memory(self) -> None:
        try:
            if hasattr(self.master, "open_memory_dialog"):
                self.master.open_memory_dialog()
            else:
                self._append_log("Откройте память из боковой панели 🧠 Память.")
        except Exception as exc:
            self._append_log(f"Память: {exc}")

    def _open_hf(self) -> None:
        open_url("https://huggingface.co/huihui-ai")
        self._append_log("HuggingFace huihui-ai открыт.")

    def _open_vendor_dir(self) -> None:
        self._open_path(vortex_cli.vortex_dir())

    def _open_models_dir(self) -> None:
        self._open_path(self.config_mgr.models_dir)

    def _open_path(self, path: Path) -> None:
        try:
            path.mkdir(parents=True, exist_ok=True)
            if hasattr(os, "startfile"):
                os.startfile(str(path))  # type: ignore[attr-defined]
                return
            import sys
            if sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except Exception as exc:
            self._append_log(f"Не удалось открыть папку: {exc}")

    def _start_embedded_proc(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            return
        proc = vortex_cli.launch_embedded()
        if proc is None:
            self._append_log("CLI не установлен — используется бесплатный API-пул напрямую.")
            return
        self._proc = proc
        self._append_log("Vortex CLI процесс запущен (embedded).")

        def reader():
            try:
                assert proc.stdout is not None
                for line in proc.stdout:
                    self._append_console(line.rstrip("\n"))
            except Exception as exc:
                self._append_console(f"CLI reader: {exc}")
            finally:
                code = proc.poll()
                self._append_console(f"CLI завершён (code={code}).")
                self._proc = None

        self._reader_thread = threading.Thread(target=reader, daemon=True)
        self._reader_thread.start()

    def _send_console(self) -> None:
        text = self.console_input.get().strip()
        if not text:
            return
        self.console_input.delete(0, "end")
        self._append_log(f"vortex> {text}")
        self._append_console(f"vortex> {text}")
        if vortex_cli.is_installed() and self._proc is None:
            self._start_embedded_proc()
            time.sleep(0.2)
        if self._proc is not None and self._proc.poll() is None and self._proc.stdin is not None:
            try:
                self._proc.stdin.write(text + "\n")
                self._proc.stdin.flush()
                return
            except Exception as exc:
                self._append_log(f"CLI stdin: {exc}")
        # Fallback / not installed: one-shot request through the free pool.
        def job():
            answer = vortex_cli.one_shot(text, log=self._append_log)
            self._append_log(answer[:1500])
            self._append_console(answer)

        threading.Thread(target=job, daemon=True).start()

    def _stop_console(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass
            self._append_log("CLI остановлен.")
            self._proc = None

    def _activate_graft(self) -> None:
        from aaron_ai.core.neural_graft import get_neural_graft

        tier = (self.tier_menu.get() or "weak").split(" ")[0]
        spec = LOCAL_MODEL_CATALOG.get(tier, LOCAL_MODEL_CATALOG["weak"])
        graft = get_neural_graft(self.config_mgr.models_dir)
        status = graft.activate(spec.filename, spec.title)
        self._append_log(f"🧠 50 нейронов активированы для {spec.title}: {status.pack_path}")
        self._refresh_graft()

    def _download_model(self) -> None:
        tier = (self.tier_menu.get() or "weak").split(" ")[0]
        spec = LOCAL_MODEL_CATALOG.get(tier, LOCAL_MODEL_CATALOG["weak"])
        self._append_log(f"⬇️ Скачивание {spec.title} (~{spec.size_bytes // (1024 ** 2)} МБ)…")

        def progress(frac: float, downloaded: int, total: int) -> None:
            def apply():
                try:
                    value = max(0.0, min(1.0, frac))
                    self.progress.set(value)
                    self.progress_lbl.configure(text=f"{int(value * 100)}%")
                except Exception:
                    pass
            try:
                self.after(0, apply)
            except Exception:
                pass

        def job():
            try:
                path = self.downloader.download_model(tier, progress_cb=progress)
                self.after(0, lambda: self.progress.set(1.0))
                self.after(0, lambda: self.progress_lbl.configure(text="100%"))
                self._append_log(f"✅ Модель сохранена: {path}")
                self._append_log("🧠 Активирован специальный файл на 50 нейронов (NeuralGraft).")
                if self.on_model_downloaded:
                    try:
                        self.after(0, self.on_model_downloaded)
                    except Exception:
                        pass
            except Exception as exc:
                self.after(0, lambda: self.progress.set(0.0))
                self.after(0, lambda: self.progress_lbl.configure(text="0%"))
                self._append_log(f"❌ Ошибка скачивания: {exc}")

        self._run_bg("Скачивание модели", job)

    def _refresh_catalog(self) -> None:
        def job():
            res = self.router.refresh_catalog(force=True)
            self._append_log(f"Каталог обновлён: {res}")

        self._run_bg("Обновление каталога API", job)

    def _clear_cooldowns(self) -> None:
        self.router.clear_cooldowns()
        self._append_log("Кулдауны сброшены.")
        self._refresh_pool()

    def _set_strategy(self, value: str) -> None:
        self._append_log(self.router.set_strategy(value))
        self._refresh_pool()

    def _save_key(self) -> None:
        key = self.key_entry.get().strip()
        provider = self.key_provider.get().strip()
        if not key:
            self._append_log("Введите ключ или оставьте поле пустым.")
            return
        self._append_log(self.router.set_api_key(provider, key))
        self.key_entry.delete(0, "end")
        self._refresh_pool()
