# -*- coding: utf-8 -*-
"""Google Colab / Huihui-ai uncensored model catalog and connection dialog."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
from tkinter import messagebox
from typing import Callable, Dict, List, Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None  # type: ignore

from aaron_ai.config.settings import ConfigManager
from aaron_ai.core.model_catalog import (
    DEFAULT_COLAB_FOLDER,
    auto_select_local,
    colab_entries,
    hardware_snapshot,
    local_entries,
)
from aaron_ai.platform_compat import open_url
from aaron_ai.ui.theme import ThemeManager

HF_URL = "https://huggingface.co/huihui-ai"


class ColabDialog(ctk.CTkToplevel if ctk else object):
    def __init__(
        self,
        master,
        config_mgr: ConfigManager,
        ai_engine,
        downloader,
        theme: Optional[ThemeManager] = None,
        on_model_downloaded: Optional[Callable[[], None]] = None,
        on_mode_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        if not ctk:
            raise RuntimeError("customtkinter не установлен")
        super().__init__(master)
        self.config_mgr = config_mgr
        self.engine = ai_engine
        self.downloader = downloader
        self.theme = theme or ThemeManager(config_mgr.config.theme)
        self.on_model_downloaded = on_model_downloaded
        self.on_mode_changed = on_mode_changed
        self._rows: Dict[str, Dict] = {}
        self._busy = False
        self._refreshing = False

        self.title("Aaron AI — Google Colab & Uncensored Models")
        self.geometry("980x760")
        self.minsize(780, 560)
        self.configure(fg_color=self.theme.color("bg"))
        self.transient(master)
        self._build()
        self.refresh_statuses()

    # ------------------------------------------------------------------ UI

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color=self.theme.color("sidebar_bg"), corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(
            header,
            text="🛰 Google Colab · Huihui-ai uncensored",
            font=("Segoe UI", 19, "bold"),
            text_color=self.theme.color("accent"),
        ).pack(side="left", padx=16, pady=12)
        ctk.CTkButton(
            header, text="HuggingFace huihui-ai ↗", height=30, width=190,
            fg_color=self.theme.color("accent"), hover_color=self.theme.color("accent_hover"),
            text_color=self.theme.color("accent_text"), command=lambda: open_url(HF_URL),
        ).pack(side="right", padx=6, pady=10)
        ctk.CTkButton(
            header, text="📁 Папка Colab", height=30, width=130,
            fg_color=self.theme.color("panel"), hover_color=self.theme.color("panel_hover"),
            command=self.open_colab_folder,
        ).pack(side="right", padx=4, pady=10)
        ctk.CTkButton(
            header, text="📖 Инструкция", height=30, width=125,
            fg_color=self.theme.color("panel"), hover_color=self.theme.color("panel_hover"),
            command=self.open_colab_instructions,
        ).pack(side="right", padx=4, pady=10)
        ctk.CTkButton(
            header, text="🦙 Ollama ↗", height=30, width=115,
            fg_color=self.theme.color("panel"), hover_color=self.theme.color("panel_hover"),
            command=lambda: open_url("https://ollama.com/download"),
        ).pack(side="right", padx=4, pady=10)

        body = ctk.CTkScrollableFrame(self, fg_color=self.theme.color("bg"))
        body.pack(fill="both", expand=True, padx=8, pady=6)

        # Connection card
        card = ctk.CTkFrame(body, fg_color=self.theme.color("surface"), corner_radius=12,
                            border_width=1, border_color=self.theme.color("border"))
        card.pack(fill="x", padx=6, pady=5)
        ctk.CTkLabel(card, text="Подключение к Colab-серверу", font=("Segoe UI", 14, "bold"),
                     text_color=self.theme.color("text")).pack(anchor="w", padx=16, pady=(12, 2))
        ctk.CTkLabel(
            card,
            text="Запустите Huihui_Qwen_27B_Colab_Server.ipynb в Colab (T4 GPU), скопируйте Cloudflare-ссылку и вставьте сюда.",
            font=("Segoe UI", 10), text_color=self.theme.color("text_dim"), wraplength=880, justify="left",
        ).pack(anchor="w", padx=16)
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=8)
        self.url_entry = ctk.CTkEntry(row, placeholder_text="https://xxxx.trycloudflare.com", height=32)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        if self.config_mgr.config.colab_url:
            self.url_entry.insert(0, self.config_mgr.config.colab_url)
        for text, cmd, accent in (
            ("Подключить", self.connect, True),
            ("Проверить", self.probe, False),
            ("Автоподбор", self.auto_pick, False),
            ("Проверить каждый", self.check_every_model, False),
        ):
            ctk.CTkButton(
                row, text=text, height=32, width=150 if text == "Проверить каждый" else 110,
                font=("Segoe UI", 11, "bold"),
                fg_color=self.theme.color("accent") if accent else self.theme.color("panel"),
                hover_color=self.theme.color("accent_hover") if accent else self.theme.color("panel_hover"),
                text_color=self.theme.color("accent_text") if accent else self.theme.color("text"),
                command=cmd,
            ).pack(side="left", padx=3)
        self.status_lbl = ctk.CTkLabel(card, text="…", font=("Consolas", 10),
                                       text_color=self.theme.color("text_dim"), anchor="w",
                                       justify="left", wraplength=900)
        self.status_lbl.pack(fill="x", padx=16, pady=(0, 4))

        progress_row = ctk.CTkFrame(card, fg_color="transparent")
        progress_row.pack(fill="x", padx=16, pady=(0, 12))
        self.progress = ctk.CTkProgressBar(progress_row, height=8, progress_color=self.theme.color("accent"))
        self.progress.set(0)
        self.progress.pack(side="left", fill="x", expand=True)
        self.progress_lbl = ctk.CTkLabel(progress_row, text="0%", font=("Consolas", 10, "bold"),
                                         text_color=self.theme.color("accent"), width=54)
        self.progress_lbl.pack(side="left", padx=(8, 0))

        hw = hardware_snapshot()
        ctk.CTkLabel(
            body,
            text=(f"🖥 ПК: {hw['total_ram_gb']} ГБ ОЗУ (свободно {hw['available_ram_gb']}) · "
                  f"GPU: {'да, ' + str(hw['vram_gb']) + ' ГБ VRAM' if hw['has_gpu'] else 'нет'} · "
                  f"{hw['cpu_cores']} CPU"),
            font=("Consolas", 10), text_color=self.theme.color("text_dim"),
        ).pack(anchor="w", padx=16, pady=(2, 4))

        self._section(body, "💻 Локальные модели (ПК, ≤ 4 ГБ на диске)", local_entries())
        self._section(body, "🛰 Модели Google Colab (Ollama + Cloudflare)", colab_entries())

    def _section(self, parent, title: str, entries) -> None:
        ctk.CTkLabel(parent, text=title, font=("Segoe UI", 14, "bold"),
                     text_color=self.theme.color("text")).pack(anchor="w", padx=16, pady=(12, 2))
        for entry in entries:
            card = ctk.CTkFrame(parent, fg_color=self.theme.color("surface"), corner_radius=10,
                                border_width=1, border_color=self.theme.color("border"))
            card.pack(fill="x", padx=6, pady=3)
            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(9, 2))
            title_txt = entry.title + ("  🕊 uncensored" if entry.uncensored else "")
            ctk.CTkLabel(top, text=title_txt, font=("Segoe UI", 12, "bold"),
                         text_color=self.theme.color("text"), anchor="w").pack(side="left", fill="x", expand=True)
            status = ctk.CTkLabel(top, text="…", font=("Consolas", 10),
                                  text_color=self.theme.color("text_dim"))
            status.pack(side="right", padx=6)
            meta = (
                f"target: {entry.target} · {entry.quant or '—'} · {entry.size_gb} ГБ · "
                f"RAM ≥ {entry.min_ram_gb} ГБ" + (f" · VRAM ≥ {entry.min_vram_gb} ГБ" if entry.min_vram_gb else "")
            )
            ctk.CTkLabel(card, text=meta + "\n" + entry.description, font=("Segoe UI", 10),
                         text_color=self.theme.color("text_dim"), anchor="w", justify="left",
                         wraplength=900).pack(fill="x", padx=14)
            buttons = ctk.CTkFrame(card, fg_color="transparent")
            buttons.pack(fill="x", padx=14, pady=(4, 9))
            if entry.kind == "local":
                ctk.CTkButton(
                    buttons, text="⬇ GGUF", height=28, width=90,
                    fg_color=self.theme.color("panel"), hover_color=self.theme.color("panel_hover"),
                    command=lambda e=entry: self.download_local(e),
                ).pack(side="left", padx=(0, 4))
                ctk.CTkButton(
                    buttons, text="🦙 Ollama pull", height=28, width=130,
                    fg_color=self.theme.color("panel"), hover_color=self.theme.color("panel_hover"),
                    command=lambda e=entry: self.ollama_pull(e),
                ).pack(side="left", padx=4)
                ctk.CTkButton(
                    buttons, text="Выбрать на ПК", height=28, width=140,
                    fg_color=self.theme.color("accent"), hover_color=self.theme.color("accent_hover"),
                    text_color=self.theme.color("accent_text"),
                    command=lambda e=entry: self.select_local(e),
                ).pack(side="left", padx=4)
            else:
                ctk.CTkButton(
                    buttons, text="Выбрать на Colab", height=28, width=150,
                    fg_color=self.theme.color("accent"), hover_color=self.theme.color("accent_hover"),
                    text_color=self.theme.color("accent_text"),
                    command=lambda e=entry: self.select_colab(e),
                ).pack(side="left", padx=(0, 4))
                ctk.CTkButton(
                    buttons, text="⬇ Pull на Colab", height=28, width=135,
                    fg_color=self.theme.color("panel"), hover_color=self.theme.color("panel_hover"),
                    command=lambda e=entry: self.pull_colab(e),
                ).pack(side="left", padx=4)
                ctk.CTkButton(
                    buttons, text="Проверить", height=28, width=100,
                    fg_color=self.theme.color("panel"), hover_color=self.theme.color("panel_hover"),
                    command=self.check_every_model,
                ).pack(side="left", padx=4)
            self._rows[entry.id] = {"status": status, "entry": entry}

    # ------------------------------------------------------------------ helpers

    def _alive(self) -> bool:
        try:
            return bool(self.winfo_exists())
        except Exception:
            return False

    def _set_status(self, text: str) -> None:
        if not self._alive():
            return
        try:
            self.status_lbl.configure(text=text)
        except Exception:
            pass

    def _thread(self, title: str, fn) -> None:
        if not self._alive() or self._busy:
            return
        self._busy = True
        self._set_status(title + "…")

        def worker():
            try:
                fn()
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._set_status(f"Ошибка: {e}"))
            finally:
                self._busy = False
                if self._alive():
                    try:
                        self.after(0, self.refresh_statuses)
                    except Exception:
                        pass

        threading.Thread(target=worker, daemon=True).start()

    def _colab_dir(self) -> Path:
        candidates = [
            Path(self.config_mgr.config.colab_folder or DEFAULT_COLAB_FOLDER),
            Path(__file__).resolve().parent.parent.parent / "colab",
        ]
        meipass = getattr(sys, "_MEIPASS", "")
        if meipass:
            candidates.append(Path(meipass) / "colab")
        for candidate in candidates:
            if candidate.is_dir():
                return candidate
        return candidates[0]

    def _open_local_path(self, path: Path) -> None:
        if hasattr(os, "startfile"):
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys_platform() == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])

    def open_colab_folder(self) -> None:
        path = self._colab_dir()
        try:
            self._open_local_path(path)
        except Exception:
            self._set_status(f"Папка Colab: {path}")

    def open_colab_instructions(self) -> None:
        folder = self._colab_dir()
        readme = folder / "README_COLAB.md"
        if not readme.is_file():
            self.open_colab_folder()
            self._set_status(f"Инструкция: {readme} (файл не найден, открыта папка)")
            return
        try:
            self._open_local_path(readme)
            self._set_status(f"Инструкция открыта: {readme}")
        except Exception:
            self._set_status(f"Инструкция: {readme}")

    def _refresh_rows(self, statuses: List[Dict]) -> None:
        by_id = {item["id"]: item for item in statuses}
        for model_id, row in self._rows.items():
            item = by_id.get(model_id)
            if not item:
                continue
            text = str(item.get("detail") or "")
            color = self.theme.color("success") if item.get("available") else self.theme.color("warning")
            row["status"].configure(text=text, text_color=color)

    def refresh_statuses(self) -> None:
        if not self._alive() or self._refreshing:
            return
        self._refreshing = True
        def job():
            statuses = []
            try:
                statuses = self.engine.model_catalog_status() if self.engine else []
            except Exception:
                statuses = []
            def done():
                self._refreshing = False
                if self._alive():
                    self._refresh_rows(statuses)
            try:
                self.after(0, done)
            except Exception:
                self._refreshing = False
        threading.Thread(target=job, daemon=True).start()

    def _set_progress(self, frac: float, text: str = "") -> None:
        if not self._alive():
            return
        try:
            frac = max(0.0, min(1.0, float(frac)))
            self.progress.set(frac)
            self.progress_lbl.configure(text=(text or f"{int(frac * 100)}%"))
        except Exception:
            pass

    def probe(self) -> None:
        def job():
            status = self.engine.colab_status()
            hw = status.get("hardware") or {}
            text = (
                f"{'✅' if status.get('reachable') else '❌'} {status.get('url') or 'URL не указан'} · "
                f"health={status.get('health') or '—'} · models={', '.join((status.get('models') or [])[:8]) or '—'} · "
                f"hardware={hw or 'не раскрыто'} · {status.get('error') or ''}"
            )
            self.after(0, lambda: self._set_status(text))
            self.after(0, self.refresh_statuses)
        self._thread("Проверка Colab", job)

    def connect(self) -> None:
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Colab", "Вставьте Cloudflare-ссылку из Colab.", parent=self)
            return

        def job():
            status = self.engine.connect_colab(url, self.config_mgr.config.colab_model, True)
            if not status.get("reachable"):
                self.after(0, lambda: self._set_status(
                    "⚠ Туннель сохранён, но сервер не ответил. Запустите ячейку 2 в Colab и нажмите «Проверить»."
                ))
            else:
                self.after(0, lambda: self._set_status(
                    "✅ Colab подключён: " + ", ".join((status.get("models") or [])[:8])
                ))
            self.after(0, lambda: self.on_mode_changed and self.on_mode_changed())
            self.after(0, self.refresh_statuses)

        self._thread("Подключение Colab", job)

    def auto_pick(self) -> None:
        def job():
            local = auto_select_local(hardware_snapshot())
            self.engine.config_mgr.config.local_tier = local.tier
            self.engine.config_mgr.save()
            if self.config_mgr.config.colab_url:
                colab = self.engine.auto_select_colab_model()
                text = (
                    f"Автоподбор: ПК → {local.title} ({local.tier}); Colab → {colab.get('model')} "
                    f"({'есть на сервере' if colab.get('available_on_server') else 'нужно запустить сервер'})"
                )
            else:
                text = f"Автоподбор ПК: {local.title} ({local.tier}, uncensored={local.uncensored})"
            self.after(0, lambda: self._set_status(text))
            self.after(0, self.refresh_statuses)

        self._thread("Автоподбор под железо", job)

    def check_every_model(self) -> None:
        # Probe first; the dialog refreshes every catalog row when the probe finishes.
        self.probe()

    def select_local(self, entry) -> None:
        cfg = self.config_mgr.config
        cfg.local_tier = entry.tier
        cfg.ai_mode = "local"
        self.config_mgr.save()
        self._set_status(f"Выбрана локальная модель: {entry.title}. Режим: Local.")
        if self.on_mode_changed:
            self.on_mode_changed()

    def select_colab(self, entry) -> None:
        cfg = self.config_mgr.config
        cfg.colab_model = entry.ollama_tag if entry.id == "huihui-coder" else (entry.pull_tag or entry.ollama_tag)
        cfg.colab_auto = False
        cfg.ai_mode = "colab"
        self.config_mgr.save()
        status = "подключён" if cfg.colab_url else "сначала вставьте URL туннеля"
        self._set_status(f"Выбрана Colab-модель: {entry.title} ({status}). Режим: Colab.")
        if self.on_mode_changed:
            self.on_mode_changed()

    def ollama_pull(self, entry) -> None:
        exe = shutil.which("ollama")
        if not exe:
            self._set_status(
                "Ollama не установлен. Скачайте с https://ollama.com (Linux/macOS/Windows), "
                "затем нажмите «Ollama pull» снова."
            )
            return
        tag = entry.ollama_tag
        if not tag:
            self._set_status("Для этой модели нет Ollama-тега.")
            return

        def job():
            self.after(0, lambda: self._set_status(f"Ollama pull {tag}… (может занять несколько минут)"))
            try:
                proc = subprocess.run(
                    [exe, "pull", tag],
                    capture_output=True,
                    text=True,
                    timeout=3600,
                )
                out = (proc.stdout or "") + (proc.stderr or "")
                if proc.returncode == 0:
                    cfg = self.config_mgr.config
                    cfg.local_tier = entry.tier
                    cfg.ai_mode = "local"
                    self.config_mgr.save()
                    self.after(0, lambda: self._set_status(f"✅ Ollama модель готова: {tag}. Режим: Local."))
                    if self.on_mode_changed:
                        self.after(0, self.on_mode_changed)
                else:
                    self.after(0, lambda: self._set_status(f"❌ Ollama pull: {out.strip()[-500:]}"))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._set_status(f"❌ Ollama pull: {e}"))

        self._thread(f"Ollama pull {tag}", job)

    def pull_colab(self, entry) -> None:
        cfg = self.config_mgr.config
        if not cfg.colab_url:
            messagebox.showwarning("Colab", "Сначала подключите Colab (вставьте URL туннеля).", parent=self)
            return
        tag = entry.pull_tag or entry.ollama_tag
        if not tag:
            self._set_status("Для этой модели не задан тег загрузки.")
            return
        try:
            self.engine.colab.set_url(cfg.colab_url)
        except Exception:
            pass

        def progress(frac, status, done, total):
            def apply():
                if total:
                    self._set_progress(frac, f"{int(frac * 100)}% · {done // (1024**2)} / {total // (1024**2)} МБ")
                else:
                    self._set_progress(frac, status[:40] or f"{int(frac * 100)}%")
                self._set_status(f"Загрузка на Colab: {tag} · {status}")
            try:
                self.after(0, apply)
            except Exception:
                pass

        def job():
            ok, detail = self.engine.colab.pull(tag, progress)
            if ok:
                cfg.colab_model = tag
                cfg.colab_auto = False
                cfg.ai_mode = "colab"
                self.config_mgr.save()
                self.after(0, lambda: self._set_progress(1.0, "100%"))
                self.after(0, lambda: self._set_status(f"✅ Модель загружена на Colab: {tag}. Режим: Colab."))
                if self.on_mode_changed:
                    self.after(0, self.on_mode_changed)
            else:
                self.after(0, lambda: self._set_progress(0.0, "0%"))
                self.after(0, lambda e=str(detail): self._set_status(f"❌ Pull на Colab: {e}"))

        self._thread(f"Pull на Colab {tag}", job)

    def download_local(self, entry) -> None:
        tier = entry.tier
        if not tier:
            return
        self._set_status(f"Скачивание {entry.title}…")

        def progress(frac: float, done: int, total: int) -> None:
            def apply():
                if total:
                    self._set_progress(frac, f"{int(frac * 100)}% · {done // (1024**2)} / {total // (1024**2)} МБ")
                else:
                    self._set_progress(frac, f"{int(frac * 100)}%")
                self._set_status(f"{entry.title}: {int(frac * 100)}%")
            try:
                self.after(0, apply)
            except Exception:
                pass

        def job():
            try:
                path = self.downloader.download_model(tier, progress_cb=progress)
                self.after(0, lambda: self._set_progress(1.0, "100%"))
                self.after(0, lambda: self._set_status(f"✅ Скачано: {path} · 🧠 50 нейронов активированы"))
                if self.on_model_downloaded:
                    self.after(0, self.on_model_downloaded)
            except Exception as exc:
                self.after(0, lambda: self._set_progress(0.0, "0%"))
                self.after(0, lambda e=str(exc): self._set_status(f"❌ Скачивание: {e}"))
            self.after(0, self.refresh_statuses)

        self._thread("Скачивание локальной модели", job)


def sys_platform() -> str:
    import sys
    return sys.platform
