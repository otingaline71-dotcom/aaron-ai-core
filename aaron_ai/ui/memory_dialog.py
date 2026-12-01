# -*- coding: utf-8 -*-
"""Persistent memory viewer: restores the old Desktop/modsi memory and manages nodes."""

from __future__ import annotations

import threading
from tkinter import messagebox
from typing import Callable, Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None  # type: ignore

from aaron_ai.config.settings import ConfigManager
from aaron_ai.services.legacy_migration import migrate
from aaron_ai.ui.theme import ThemeManager


class MemoryDialog(ctk.CTkToplevel if ctk else object):
    def __init__(
        self,
        master,
        config_mgr: ConfigManager,
        vector_memory,
        db,
        theme: Optional[ThemeManager] = None,
        on_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        if not ctk:
            raise RuntimeError("customtkinter не установлен")
        super().__init__(master)
        self.config_mgr = config_mgr
        self.vector_memory = vector_memory
        self.db = db
        self.theme = theme or ThemeManager(config_mgr.config.theme)
        self.on_changed = on_changed
        self._add_frame: Optional[ctk.CTkFrame] = None

        self.title("Aaron AI — Память")
        self.geometry("820x640")
        self.minsize(640, 480)
        self.configure(fg_color=self.theme.color("bg"))
        self.transient(master)
        self._build()
        self.refresh()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color=self.theme.color("sidebar_bg"), corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(
            header,
            text="🧠 Память Aaron AI",
            font=("Segoe UI", 19, "bold"),
            text_color=self.theme.color("accent"),
        ).pack(side="left", padx=18, pady=14)
        self.stats_lbl = ctk.CTkLabel(
            header, text="", font=("Consolas", 10), text_color=self.theme.color("text_dim")
        )
        self.stats_lbl.pack(side="right", padx=16)

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=14, pady=(10, 4))
        self.search = ctk.CTkEntry(
            toolbar,
            placeholder_text="Поиск по памяти…",
            height=32,
            font=("Segoe UI", 12),
        )
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.search.bind("<KeyRelease>", lambda _e: self.refresh())
        for text, cmd, accent in (
            ("➕ Добавить", self.toggle_add, True),
            ("🔄 Обновить", self.refresh, False),
            ("📥 Старая память", self.import_legacy, False),
        ):
            ctk.CTkButton(
                toolbar,
                text=text,
                height=32,
                width=140 if text != "➕ Добавить" else 110,
                font=("Segoe UI", 11, "bold"),
                fg_color=self.theme.color("accent") if accent else self.theme.color("panel"),
                hover_color=self.theme.color("accent_hover") if accent else self.theme.color("panel_hover"),
                text_color=self.theme.color("accent_text") if accent else self.theme.color("text"),
                command=cmd,
            ).pack(side="left", padx=3)

        self.add_panel = ctk.CTkFrame(
            self, fg_color=self.theme.color("surface"), corner_radius=10, border_width=1,
            border_color=self.theme.color("border"),
        )
        self.title_entry = ctk.CTkEntry(self.add_panel, placeholder_text="Заголовок", height=30)
        self.title_entry.pack(fill="x", padx=12, pady=(10, 4))
        self.category_entry = ctk.CTkEntry(self.add_panel, placeholder_text="Категория (например, preferences)", height=30)
        self.category_entry.pack(fill="x", padx=12, pady=4)
        self.content_box = ctk.CTkTextbox(
            self.add_panel, height=90, font=("Segoe UI", 11),
            fg_color=self.theme.color("code_bg"), text_color=self.theme.color("text"),
        )
        self.content_box.pack(fill="x", padx=12, pady=4)
        save_row = ctk.CTkFrame(self.add_panel, fg_color="transparent")
        save_row.pack(fill="x", padx=12, pady=(4, 10))
        ctk.CTkButton(
            save_row, text="Сохранить в память", height=30,
            fg_color=self.theme.color("accent"), hover_color=self.theme.color("accent_hover"),
            text_color=self.theme.color("accent_text"), command=self.save_node,
        ).pack(side="left")
        ctk.CTkButton(
            save_row, text="Отмена", height=30, fg_color=self.theme.color("panel"),
            command=lambda: self.add_panel.pack_forget(),
        ).pack(side="left", padx=6)

        self.list = ctk.CTkScrollableFrame(self, fg_color=self.theme.color("bg"))
        self.list.pack(fill="both", expand=True, padx=14, pady=(4, 12))

    def toggle_add(self) -> None:
        if self.add_panel.winfo_ismapped():
            self.add_panel.pack_forget()
        else:
            self.add_panel.pack(fill="x", padx=14, pady=4, before=self.list)
            self.title_entry.focus_set()

    def save_node(self) -> None:
        title = self.title_entry.get().strip()
        content = self.content_box.get("1.0", "end-1c").strip()
        category = self.category_entry.get().strip() or "general"
        if not title or not content:
            messagebox.showwarning("Память", "Заполните заголовок и содержимое.", parent=self)
            return
        self.vector_memory.add_memory(title, content, category, "manual")
        self.title_entry.delete(0, "end")
        self.category_entry.delete(0, "end")
        self.content_box.delete("1.0", "end")
        self.add_panel.pack_forget()
        self.refresh()

    def delete_node(self, node_id: int, title: str) -> None:
        if not messagebox.askyesno("Память", f"Удалить запись «{title}»?", parent=self):
            return
        self.vector_memory.delete_node(node_id)
        self.refresh()

    def import_legacy(self) -> None:
        def worker():
            try:
                report = migrate(self.config_mgr.app_dir, self.db, self.vector_memory, force=True)
            except Exception as exc:
                report = {"status": "error", "error": str(exc)}
            self.after(0, lambda: self._show_import(report))

        self.stats_lbl.configure(text="Импорт старой памяти…")
        threading.Thread(target=worker, daemon=True).start()

    def _show_import(self, report: dict) -> None:
        self.refresh()
        msg = (
            f"Векторных записей: +{report.get('vector_added', 0)}\n"
            f"Сессий: +{report.get('chat_sessions_added', 0)}\n"
            f"Сообщений: +{report.get('chat_messages_added', 0)}\n"
            f"Источники: {', '.join(report.get('sources') or []) or '—'}"
        )
        if report.get("status") == "error":
            msg = "Ошибка: " + str(report.get("error"))
        messagebox.showinfo("Импорт памяти", msg, parent=self)
        if self.on_changed:
            self.on_changed()

    def refresh(self) -> None:
        for widget in self.list.winfo_children():
            widget.destroy()
        query = self.search.get().strip()
        try:
            if query:
                nodes = [n for n, _score in self.vector_memory.search_relevant(query, top_k=100)]
            else:
                nodes = self.vector_memory.list_nodes()
        except Exception as exc:
            nodes = []
            messagebox.showerror("Память", str(exc), parent=self)
        self.stats_lbl.configure(text=f"записей: {len(nodes)} · всего: {self.vector_memory.count()}")

        if not nodes:
            ctk.CTkLabel(
                self.list,
                text="Память пуста. Добавьте запись или импортируйте старую память из Desktop/modsi.",
                font=("Segoe UI", 12),
                text_color=self.theme.color("text_dim"),
            ).pack(pady=30)
            return

        for node in nodes:
            card = ctk.CTkFrame(
                self.list,
                fg_color=self.theme.color("surface"),
                corner_radius=10,
                border_width=1,
                border_color=self.theme.color("border"),
            )
            card.pack(fill="x", pady=3, padx=2)
            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=12, pady=(8, 2))
            ctk.CTkLabel(
                top, text=node.title, font=("Segoe UI", 12, "bold"),
                text_color=self.theme.color("text"), anchor="w",
            ).pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                top, text=node.category, font=("Consolas", 10),
                text_color=self.theme.color("cyan"),
            ).pack(side="left", padx=8)
            ctk.CTkButton(
                top, text="🗑", width=28, height=24, font=("Segoe UI", 11),
                fg_color="transparent", hover_color=self.theme.color("danger"),
                command=lambda n=node: self.delete_node(n.id, n.title),
            ).pack(side="right")
            ctk.CTkLabel(
                card, text=node.content[:600], font=("Segoe UI", 11),
                text_color=self.theme.color("text_dim"), anchor="w", justify="left", wraplength=740,
            ).pack(fill="x", padx=14, pady=(0, 8))
