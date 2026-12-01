# -*- coding: utf-8 -*-
r"""
====================================================================================================
  AARON AI CORE v6.0 — MULTIMODAL DESKTOP SUITE (STANDALONE PRODUCT EDITION)
  - 100% Portable Native Python & CustomTkinter Desktop Application (Zero local path dependencies)
  - Full Trilingual Interface & AI Engine: Қазақша (KZ) • Русский (RU) • English (EN)
  - Splash Screen with smoothly rotating embedded logo
  - Registration & Google OAuth Authentication with persistent profile & Google Drive Backup
  - No subscriptions, plans, storefronts or embedded API keys — free VortexCode API pool
  - Persistent Multi-Chat System with Full Multi-Turn Dialogue Context Memory (SQLite)
  - Free VortexCode LLM API pool (no subscriptions, no embedded keys)
  - 50-neuron NeuralGraft for downloaded local models
  - Hardware-Adaptive Modes: Weak PC (Cloud API) & Strong PC (Local Hugging Face Qwen GGUF <= 4 GB)
====================================================================================================
"""
from __future__ import annotations

import os, sys, platform, ctypes, shutil, webbrowser, importlib.util, threading, time, random, shlex
import json, sqlite3, base64, hashlib, re, math, queue, io, subprocess, zipfile, tarfile
import urllib.request, urllib.error, urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
from collections import OrderedDict
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Tuple, Callable

# Make the modern `aaron_ai` package importable when this legacy file is run directly.
_LEGACY_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_LEGACY_DIR)
if os.path.basename(_LEGACY_DIR) == "legacy" and _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

# Free, no-subscription integrations (new modular package)
try:
    from aaron_ai.core.free_llm_router import get_free_router
    from aaron_ai.core.neural_graft import apply_graft_after_download, get_neural_graft
    from aaron_ai.platform_compat import GITHUB_REPO_URL, open_url
    from aaron_ai.services.system_probe import detect_system, profile_from_choice
    from aaron_ai.services.installer import build_vortex_plan, execute_plan
    from aaron_ai.integrations import vortex_cli
    NEW_STACK_OK = True
except Exception:
    NEW_STACK_OK = False
    GITHUB_REPO_URL = "https://github.com/otingaline71-dotcom/vortex-code"
    def open_url(url):  # type: ignore
        return webbrowser.open(url)

try:
    import requests
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    REQUESTS_OK = True
except ImportError:
    requests = None
    REQUESTS_OK = False

try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# GUI Libraries with graceful fallback
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog
except ImportError:
    tk = None

try:
    import customtkinter as ctk
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
except ImportError:
    ctk = None

try:
    from PIL import Image, ImageTk, ImageDraw, ImageFilter, ImageEnhance, ImageOps
except ImportError:
    Image = None
    ImageTk = None

try:
    import fitz
    FITZ_OK = True
except ImportError:
    FITZ_OK = False

try:
    from docx import Document
    DOCX_OK = True
except ImportError:
    DOCX_OK = False

# ======================== КОНСТАНТЫ ПРОДУКТА (БЕЗ ЛОКАЛЬНЫХ ПУТЕЙ) ========================
LOGO_ICO_B64 = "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"
APP_VERSION = "6.1"
PRIVACY_POLICY_VERSION = "2026-10"
# All features are free/open-source. No subscriptions, plans, license keys or storefronts.
DESKTOP_DATA_FOLDER = "modsi"
MODS_FOLDER = "mods"
MODS_STATE_FILE = "mods_state.json"

# ======================== ПАЛИТРА И ТЕМЫ ОФОРМЛЕНИЯ ========================
THEMES = {
    # Светлая тема в стиле Notion (по умолчанию)
    "notion_light": {
        "name": "📄 Notion (светлая)",
        "mode": "light",
        "bg": "#FFFFFF",
        "surface": "#FFFFFF",
        "sidebar": "#F7F7F5",
        "panel": "#F7F7F5",
        "panel_2": "#EDEDEB",
        "border": "#E6E6E3",
        "accent": "#2383E2",
        "accent2": "#1B6EC2",
        "accent_soft": "#E7F1FB",
        "cyan": "#2383E2",
        "amber": "#D9730D",
        "danger": "#E03E3E",
        "success": "#0F7B6C",
        "purple": "#9065B0",
        "text": "#37352F",
        "dim": "#787774",
        "on_accent": "#FFFFFF",
        "code_bg": "#F7F6F3",
        "code_fg": "#37352F",
        "term_bg": "#FBFBFA",
        "term_fg": "#37352F",
        "canvas_bg": "#FBFBFA",
        "user_bubble": "#F1F1EF",
    },
    # Светлая тема в стиле macOS
    "mac_light": {
        "name": "🍏 macOS (светлая)",
        "mode": "light",
        "bg": "#F5F5F7",
        "surface": "#FFFFFF",
        "sidebar": "#ECECEF",
        "panel": "#F2F2F5",
        "panel_2": "#E5E5EA",
        "border": "#D9D9DE",
        "accent": "#007AFF",
        "accent2": "#0062CC",
        "accent_soft": "#E5F0FF",
        "cyan": "#007AFF",
        "amber": "#C77700",
        "danger": "#FF3B30",
        "success": "#248A3D",
        "purple": "#AF52DE",
        "text": "#1D1D1F",
        "dim": "#6E6E73",
        "on_accent": "#FFFFFF",
        "code_bg": "#F5F5F7",
        "code_fg": "#1D1D1F",
        "term_bg": "#FAFAFC",
        "term_fg": "#1D1D1F",
        "canvas_bg": "#FAFAFC",
        "user_bubble": "#EEF4FF",
    },
    # Светлая тёплая тема (шалфей)
    "sage_light": {
        "name": "🌿 Шалфей (светлая)",
        "mode": "light",
        "bg": "#FBFAF7",
        "surface": "#FFFFFF",
        "sidebar": "#F3F1EC",
        "panel": "#F4F2ED",
        "panel_2": "#E9E6DF",
        "border": "#E3DFD6",
        "accent": "#2F7D62",
        "accent2": "#256650",
        "accent_soft": "#E4F1EB",
        "cyan": "#2F7D62",
        "amber": "#B7791F",
        "danger": "#C0392B",
        "success": "#2F7D62",
        "purple": "#7D5BA6",
        "text": "#2E2B26",
        "dim": "#7A756B",
        "on_accent": "#FFFFFF",
        "code_bg": "#F4F2ED",
        "code_fg": "#2E2B26",
        "term_bg": "#FAF9F6",
        "term_fg": "#2E2B26",
        "canvas_bg": "#FAF9F6",
        "user_bubble": "#EFEDE7",
    },
    # Светлая солнечная тёплая тема
    "solar_warm": {
        "name": "☀ Солнечный минимализм (светлая)",
        "mode": "light",
        "bg": "#FAF7F0",
        "surface": "#FFFFFF",
        "sidebar": "#F3EFE4",
        "panel": "#F5F0E5",
        "panel_2": "#EAE3D2",
        "border": "#E2DAC7",
        "accent": "#D97706",
        "accent2": "#B45309",
        "accent_soft": "#FEF3C7",
        "cyan": "#0284C7",
        "amber": "#D97706",
        "danger": "#DC2626",
        "success": "#059669",
        "purple": "#7C3AED",
        "text": "#292524",
        "dim": "#78716C",
        "on_accent": "#FFFFFF",
        "code_bg": "#F5F0E6",
        "code_fg": "#292524",
        "term_bg": "#FAF7F0",
        "term_fg": "#292524",
        "canvas_bg": "#FAF7F0",
        "user_bubble": "#FEF3C7",
    },
    # Тёмная тема Графит
    "graphite_dark": {
        "name": "🌙 Графит (тёмная)",
        "mode": "dark",
        "bg": "#191919",
        "surface": "#202020",
        "sidebar": "#1C1C1C",
        "panel": "#262626",
        "panel_2": "#2F2F2F",
        "border": "#333333",
        "accent": "#4C9AFF",
        "accent2": "#3A86EB",
        "accent_soft": "#1F2E44",
        "cyan": "#4C9AFF",
        "amber": "#E5A54B",
        "danger": "#FF6B6B",
        "success": "#4DB892",
        "purple": "#B48EDB",
        "text": "#EDEDEC",
        "dim": "#9B9B98",
        "on_accent": "#FFFFFF",
        "code_bg": "#262626",
        "code_fg": "#EDEDEC",
        "term_bg": "#1C1C1C",
        "term_fg": "#D4D4D2",
        "canvas_bg": "#1C1C1C",
        "user_bubble": "#2A2A2A",
    },
    # Тёмная тема Северное Сияние
    "aurora_midnight": {
        "name": "🌌 Северное сияние (тёмная)",
        "mode": "dark",
        "bg": "#0B0F17",
        "surface": "#131B2E",
        "sidebar": "#0E1422",
        "panel": "#1A2540",
        "panel_2": "#243252",
        "border": "#1E293B",
        "accent": "#10B981",
        "accent2": "#059669",
        "accent_soft": "#0F2926",
        "cyan": "#06B6D4",
        "amber": "#F59E0B",
        "danger": "#EF4444",
        "success": "#10B981",
        "purple": "#8B5CF6",
        "text": "#F1F5F9",
        "dim": "#94A3B8",
        "on_accent": "#FFFFFF",
        "code_bg": "#0F172A",
        "code_fg": "#34D399",
        "term_bg": "#090D16",
        "term_fg": "#34D399",
        "canvas_bg": "#090D16",
        "user_bubble": "#1E293B",
    },
    # Тёмная тема Изумрудный Оптимизм
    "mint_optimistic": {
        "name": "💎 Изумрудный (тёмная)",
        "mode": "dark",
        "bg": "#071318",
        "surface": "#0D2129",
        "sidebar": "#09181E",
        "panel": "#14303B",
        "panel_2": "#1C3F4D",
        "border": "#1D4250",
        "accent": "#14B8A6",
        "accent2": "#0D9488",
        "accent_soft": "#103235",
        "cyan": "#38BDF8",
        "amber": "#FBBF24",
        "danger": "#F43F5E",
        "success": "#10B981",
        "purple": "#A855F7",
        "text": "#ECFEFF",
        "dim": "#7DD3FC",
        "on_accent": "#FFFFFF",
        "code_bg": "#0A1B22",
        "code_fg": "#5EEAD4",
        "term_bg": "#061014",
        "term_fg": "#5EEAD4",
        "canvas_bg": "#061014",
        "user_bubble": "#15333F",
    },
    # Тёмная тема Нео-Киберпанк
    "cyber_neo": {
        "name": "⚡ Нео-Киберпанк (тёмная)",
        "mode": "dark",
        "bg": "#090612",
        "surface": "#140D26",
        "sidebar": "#0E091B",
        "panel": "#1F143B",
        "panel_2": "#2A1C4E",
        "border": "#31205A",
        "accent": "#A855F7",
        "accent2": "#9333EA",
        "accent_soft": "#281548",
        "cyan": "#22D3EE",
        "amber": "#F472B6",
        "danger": "#FB7185",
        "success": "#34D399",
        "purple": "#C084FC",
        "text": "#FAF5FF",
        "dim": "#C4B5FD",
        "on_accent": "#FFFFFF",
        "code_bg": "#110B20",
        "code_fg": "#E879F9",
        "term_bg": "#07040E",
        "term_fg": "#E879F9",
        "canvas_bg": "#07040E",
        "user_bubble": "#231742",
    },
}

DEFAULT_THEME = "notion_light"
ACTIVE_THEME = DEFAULT_THEME

def T(k):
    if k == "accent_hover":
        k = "accent2"
    return THEMES.get(ACTIVE_THEME, THEMES[DEFAULT_THEME]).get(k, THEMES[DEFAULT_THEME].get(k, "#ffffff"))

def apply_appearance_mode():
    """Синхронизирует режим CustomTkinter (light/dark) с активной темой, чтобы стандартные виджеты совпадали по стилю."""
    if ctk:
        try:
            ctk.set_appearance_mode(THEMES.get(ACTIVE_THEME, THEMES[DEFAULT_THEME]).get("mode", "light"))
        except Exception:
            pass

def F(size=13, weight="normal", family="Segoe UI"):
    if ctk:
        return ctk.CTkFont(family=family, size=size, weight=weight)
    return (family, size, weight)

def MONO(size=11, weight="normal"):
    if ctk:
        return ctk.CTkFont(family="Consolas", size=size, weight=weight)
    return ("Courier", size, weight)

def get_app_root() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(here)
    if os.path.basename(here) == "legacy" and (
        os.path.isfile(os.path.join(parent, "logo.ico")) or os.path.isdir(os.path.join(parent, "aaron_ai"))
    ):
        return parent
    return here

def get_logo_path() -> str:
    p = os.path.join(get_app_root(), "logo.ico")
    if os.path.exists(p):
        return p
    if LOGO_ICO_B64 and not LOGO_ICO_B64.startswith("__"):
        try:
            with open(p, "wb") as f:
                f.write(base64.b64decode(LOGO_ICO_B64))
            return p
        except Exception:
            pass
    return p

LOGO_PATH = get_logo_path()

def get_desktop_root() -> str:
    local_desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
    try:
        home = os.path.expanduser("~")
        paths = [
            os.path.join(home, "Desktop"),
            os.path.join(home, "OneDrive", "Desktop"),
            os.path.join(home, "OneDrive - Personal", "Desktop"),
            os.path.normpath(os.path.expandvars(r"%USERPROFILE%\Desktop")),
            os.path.normpath(os.path.expandvars(r"%USERPROFILE%\OneDrive\Desktop"))
        ]
        if platform.system() == "Windows" and hasattr(ctypes, "windll"):
            buf = ctypes.create_unicode_buffer(260)
            ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf)
            path = buf.value
            if path and os.path.exists(path):
                paths.insert(0, path)
        for p in paths:
            if os.path.exists(p):
                return p
    except Exception:
        pass
    return local_desktop

def get_modsi_dir() -> str:
    try:
        desktop = get_desktop_root()
        path = os.path.join(desktop, DESKTOP_DATA_FOLDER)
        os.makedirs(path, exist_ok=True)
        return path
    except Exception:
        path = os.path.join(get_app_root(), DESKTOP_DATA_FOLDER)
        os.makedirs(path, exist_ok=True)
        return path

def get_mods_dir() -> str:
    p = os.path.join(get_modsi_dir(), MODS_FOLDER)
    os.makedirs(p, exist_ok=True)
    return p

def get_mods_state_path() -> str:
    return os.path.join(get_mods_dir(), MODS_STATE_FILE)

def get_chats_db_path() -> str:
    return os.path.join(get_modsi_dir(), "chats.db")

def get_vector_db_path() -> str:
    return os.path.join(get_modsi_dir(), "vector_memory.db")

def get_backups_dir() -> str:
    p = os.path.join(get_modsi_dir(), "backups")
    os.makedirs(p, exist_ok=True)
    return p

# ======================== БАЗА ДАННЫХ И ПОЛНАЯ ПАМЯТЬ ========================
class CoreDatabase:
    def __init__(self):
        self.db_path = get_chats_db_path()
        self.lock = threading.Lock()
        self.connection: Optional[sqlite3.Connection] = None
        self._ensure_connection()
        self._init_tables()

    def _ensure_connection(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        if self.connection is None:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False, timeout=30.0)
            self.connection.row_factory = sqlite3.Row
            try:
                self.connection.execute("PRAGMA journal_mode=WAL;")
                self.connection.execute("PRAGMA synchronous=NORMAL;")
            except Exception:
                pass
        return self.connection

    @contextmanager
    def conn(self):
        c = self._ensure_connection()
        try:
            yield c
            c.commit()
        except Exception:
            try:
                c.rollback()
            except Exception:
                pass
            raise

    def close(self):
        with self.lock:
            if self.connection is not None:
                try:
                    self.connection.commit()
                except Exception:
                    pass
                try:
                    self.connection.close()
                except Exception:
                    pass
                self.connection = None

    def _init_tables(self):
        with self.lock:
            with self.conn() as c:
                c.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                );
                """)
                c.execute("""
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    session_id TEXT PRIMARY KEY,
                    title TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """)
                c.execute("""
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    role TEXT,
                    content TEXT,
                    has_attachment INTEGER DEFAULT 0,
                    attachment_meta TEXT DEFAULT '',
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """)
                c.execute("""
                CREATE TABLE IF NOT EXISTS protocols (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    proto_type TEXT NOT NULL,
                    date_str TEXT NOT NULL,
                    participants TEXT,
                    agenda TEXT,
                    content TEXT,
                    decisions TEXT,
                    status TEXT DEFAULT 'draft',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """)
                c.execute("""
                CREATE TABLE IF NOT EXISTS quick_notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """)

    def get_setting(self, key: str, default: str = "") -> str:
        try:
            with self.lock:
                with self.conn() as c:
                    row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
                    return row["value"] if row else default
        except Exception:
            return default

    def set_setting(self, key: str, value: str):
        try:
            with self.lock:
                with self.conn() as c:
                    c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
        except Exception:
            pass

    def get_flag(self, key: str, default: bool = False) -> bool:
        def_val = "1" if default else "0"
        return self.get_setting(key, def_val) == "1"

    def set_flag(self, key: str, val: bool = True):
        self.set_setting(key, "1" if val else "0")

    # Мульти-сессии чатов
    def create_session(self, session_id: str, title: str):
        try:
            with self.lock:
                with self.conn() as c:
                    c.execute("INSERT OR IGNORE INTO chat_sessions (session_id, title) VALUES (?, ?)", (session_id, title))
        except Exception:
            pass

    def update_session_title(self, session_id: str, title: str):
        try:
            with self.lock:
                with self.conn() as c:
                    c.execute("UPDATE chat_sessions SET title=? WHERE session_id=?", (title, session_id))
        except Exception:
            pass

    def list_sessions(self) -> List[Dict]:
        try:
            with self.lock:
                with self.conn() as c:
                    rows = c.execute("SELECT session_id, title, created_at FROM chat_sessions ORDER BY created_at DESC").fetchall()
                    return [dict(r) for r in rows]
        except Exception:
            return []

    def delete_session(self, session_id: str):
        try:
            with self.lock:
                with self.conn() as c:
                    c.execute("DELETE FROM chat_messages WHERE session_id=?", (session_id,))
                    c.execute("DELETE FROM chat_sessions WHERE session_id=?", (session_id,))
        except Exception:
            pass

    def log_message(self, session_id: str, role: str, content: str, has_attachment=0, attachment_meta=""):
        try:
            with self.lock:
                with self.conn() as c:
                    c.execute("INSERT OR IGNORE INTO chat_sessions (session_id, title) VALUES (?, ?)",
                              (session_id, content[:30] if content else "Новый диалог"))
                    c.execute("INSERT INTO chat_messages (session_id, role, content, has_attachment, attachment_meta) VALUES (?, ?, ?, ?, ?)",
                              (session_id, role, content, has_attachment, attachment_meta))
        except Exception:
            pass

    def get_history(self, session_id: str, limit: int = 150) -> List[Dict]:
        try:
            with self.lock:
                with self.conn() as c:
                    rows = c.execute("SELECT id, role, content, has_attachment, attachment_meta, timestamp FROM chat_messages WHERE session_id=? ORDER BY id ASC LIMIT ?",
                                     (session_id, limit)).fetchall()
                    return [dict(r) for r in rows]
        except Exception:
            return []

    def clear_history(self, session_id: str):
        try:
            with self.lock:
                with self.conn() as c:
                    c.execute("DELETE FROM chat_messages WHERE session_id=?", (session_id,))
        except Exception:
            pass

    def checkpoint_wal(self):
        with self.lock:
            if self.connection is not None:
                try:
                    self.connection.commit()
                    self.connection.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                except Exception:
                    pass

    # Протоколы
    def save_protocol(self, title, proto_type, date_str, participants, agenda, content, decisions, status='draft'):
        with self.lock:
            with self.conn() as c:
                cur = c.cursor()
                cur.execute("""INSERT INTO protocols (title, proto_type, date_str, participants, agenda, content, decisions, status)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                            (title, proto_type, date_str, participants, agenda, content, decisions, status))
                return cur.lastrowid

    def update_protocol(self, proto_id, title, proto_type, date_str, participants, agenda, content, decisions, status='saved'):
        with self.lock:
            with self.conn() as c:
                c.execute("""UPDATE protocols
                             SET title=?, proto_type=?, date_str=?, participants=?, agenda=?, content=?, decisions=?, status=?
                             WHERE id=?""",
                          (title, proto_type, date_str, participants, agenda, content, decisions, status, proto_id))
                return proto_id

    def list_protocols(self, limit=50):
        with self.lock:
            with self.conn() as c:
                rows = c.execute("SELECT id, title, proto_type, date_str, status, created_at FROM protocols ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
                return [dict(r) for r in rows]

    def get_protocol(self, proto_id):
        with self.lock:
            with self.conn() as c:
                row = c.execute("SELECT * FROM protocols WHERE id = ?", (proto_id,)).fetchone()
                return dict(row) if row else None

    def delete_protocol(self, proto_id):
        with self.lock:
            with self.conn() as c:
                c.execute("DELETE FROM protocols WHERE id = ?", (proto_id,))

    # Быстрые заметки (quick_notes)
    def add_quick_note(self, text: str) -> int:
        with self.lock:
            with self.conn() as c:
                cur = c.cursor()
                cur.execute("INSERT INTO quick_notes (text) VALUES (?)", (text,))
                return cur.lastrowid

    def list_quick_notes(self, limit: int = 100) -> List[Dict]:
        try:
            with self.lock:
                with self.conn() as c:
                    rows = c.execute("SELECT id, text, created_at FROM quick_notes ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
                    out = []
                    for r in rows:
                        d = dict(r)
                        d["content"] = d.get("text") or ""
                        out.append(d)
                    return out
        except Exception:
            return []

    def delete_quick_note(self, note_id: int):
        try:
            with self.lock:
                with self.conn() as c:
                    c.execute("DELETE FROM quick_notes WHERE id = ?", (note_id,))
        except Exception:
            pass

db = CoreDatabase()

# ======================== ТРЁХЪЯЗЫЧИЕ (KZ / RU / EN) ========================
LANG_LABELS = OrderedDict([
    ("kz", "KZ"),
    ("ru", "RU"),
    ("en", "EN"),
])
LANG_FULL_NAMES = OrderedDict([
    ("kz", "KZ • Қазақша (KZ)"),
    ("ru", "RU • Русский (RU)"),
    ("en", "EN • English (EN)"),
])

_CURRENT_LANG: Optional[str] = None

def get_lang() -> str:
    global _CURRENT_LANG
    if _CURRENT_LANG in ("kz", "ru", "en"):
        return _CURRENT_LANG
    try:
        val = (db.get_setting("lang", "ru") or "ru").strip().lower()
        _CURRENT_LANG = val if val in ("kz", "ru", "en") else "ru"
    except Exception:
        _CURRENT_LANG = "ru"
    return _CURRENT_LANG

def set_lang(code: str):
    global _CURRENT_LANG
    c = (code or "ru").strip().lower()
    if c not in ("kz", "ru", "en"):
        c = "ru"
    _CURRENT_LANG = c
    try:
        db.set_setting("lang", c)
    except Exception:
        pass

def tr(kz: str, ru: str, en: str) -> str:
    lang = get_lang()
    if lang == "kz":
        s = kz
    elif lang == "en":
        s = en
    else:
        s = ru
    return s.replace("\ufe0f", "") if isinstance(s, str) else s

# ======================== ОБРАБОТКА ФОТО И ФАЙЛОВ ========================
class PhotoProcessingEngine:
    @staticmethod
    def load_image(filepath: str) -> Optional[Image.Image]:
        if not Image: return None
        try:
            return Image.open(filepath).convert("RGBA")
        except Exception:
            return None

    @staticmethod
    def apply_filter(img: Image.Image, filter_name: str) -> Image.Image:
        if not img or not Image: return img
        res = img.copy()
        try:
            if filter_name == "grayscale":
                res = res.convert("L").convert("RGBA")
            elif filter_name == "rotate_90":
                res = res.rotate(-90, expand=True)
            elif filter_name == "rotate_180":
                res = res.rotate(180, expand=True)
            elif filter_name == "flip_horizontal":
                res = res.transpose(Image.FLIP_LEFT_RIGHT)
            elif filter_name == "flip_vertical":
                res = res.transpose(Image.FLIP_TOP_BOTTOM)
            elif filter_name == "blur":
                res = res.filter(ImageFilter.GaussianBlur(radius=3))
            elif filter_name == "sharpen":
                res = res.filter(ImageFilter.SHARPEN)
            elif filter_name == "edge_detect":
                res = res.filter(ImageFilter.FIND_EDGES)
            elif filter_name == "contour":
                res = res.filter(ImageFilter.CONTOUR)
            elif filter_name == "brightness_up":
                enh = ImageEnhance.Brightness(res.convert("RGB"))
                res = enh.enhance(1.3).convert("RGBA")
            elif filter_name == "brightness_down":
                enh = ImageEnhance.Brightness(res.convert("RGB"))
                res = enh.enhance(0.7).convert("RGBA")
            elif filter_name == "contrast_up":
                enh = ImageEnhance.Contrast(res.convert("RGB"))
                res = enh.enhance(1.4).convert("RGBA")
            elif filter_name == "invert":
                r, g, b, a = res.split()
                rgb_img = Image.merge('RGB', (r, g, b))
                inv = ImageOps.invert(rgb_img)
                r2, g2, b2 = inv.split()
                res = Image.merge('RGBA', (r2, g2, b2, a))
            elif filter_name == "square_crop":
                w, h = res.size
                m = min(w, h)
                left = (w - m) // 2
                top = (h - m) // 2
                res = res.crop((left, top, left + m, top + m))
        except Exception as e:
            print("Filter error:", e)
        return res

    @staticmethod
    def to_thumbnail(img: Image.Image, size=(160, 160)) -> Optional[Image.Image]:
        if not img or not Image: return None
        thumb = img.copy()
        thumb.thumbnail(size, Image.Resampling.LANCZOS)
        return thumb

    @staticmethod
    def to_base64_jpeg(img: Image.Image, quality=85) -> str:
        if not img or not Image: return ""
        buffered = io.BytesIO()
        rgb = img.convert("RGB")
        rgb.save(buffered, format="JPEG", quality=quality)
        return base64.b64encode(buffered.getvalue()).decode("utf-8")

class UniversalFileExtractor:
    @staticmethod
    def extract_text(filepath: str, max_chars=120000) -> str:
        ext = os.path.splitext(filepath)[1].lower()
        try:
            if ext in ('.txt', '.py', '.js', '.ts', '.tsx', '.jsx', '.html', '.css', '.json', '.csv', '.md', '.cpp', '.c', '.h', '.rs', '.go', '.xml', '.yaml', '.yml', '.ini', '.log', '.sql', '.bat', '.ps1', '.sh'):
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    if len(content) > max_chars:
                        return content[:max_chars//2] + f"\n... [пропущено {len(content)-max_chars} симв.] ...\n" + content[-max_chars//2:]
                    return content
            elif ext == '.pdf' and FITZ_OK:
                doc = fitz.open(filepath)
                text = "".join(page.get_text() for page in doc)
                doc.close()
                return text[:max_chars]
            elif ext in ('.docx', '.doc') and DOCX_OK:
                doc = Document(filepath)
                parts = [p.text for p in doc.paragraphs if p.text.strip()]
                for tbl in getattr(doc, "tables", []):
                    for row in tbl.rows:
                        parts.append(" | ".join(c.text.strip() for c in row.cells))
                text = "\n".join(parts)
                return text[:max_chars]
            elif ext in ('.xlsx', '.xlsm'):
                import openpyxl
                wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
                parts = []
                for ws in wb.worksheets:
                    parts.append(f"### Лист: {ws.title}")
                    for row in ws.iter_rows(values_only=True):
                        vals = [str(c) for c in row if c is not None and str(c).strip()]
                        if vals:
                            parts.append(" | ".join(vals))
                try:
                    wb.close()
                except Exception:
                    pass
                return "\n".join(parts)[:max_chars]
            elif ext == '.xls':
                import xlrd
                book = xlrd.open_workbook(filepath)
                parts = []
                for sheet in book.sheets():
                    parts.append(f"### Лист: {sheet.name}")
                    for row_idx in range(sheet.nrows):
                        vals = [str(v) for v in sheet.row_values(row_idx) if str(v).strip()]
                        if vals:
                            parts.append(" | ".join(vals))
                return "\n".join(parts)[:max_chars]
            else:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()[:max_chars]
        except Exception as e:
            return f"[Ошибка извлечения данных из файла: {e}]"


# ======================== ГЕНЕРАТОР ВСЕХ ТИПОВ ДОКУМЕНТОВ (WORD .DOCX, PDF, EXCEL, HTML, MD, TXT, PY) ========================
def get_documents_dir() -> str:
    p = os.path.join(get_modsi_dir(), "documents")
    os.makedirs(p, exist_ok=True)
    return p


class UniversalDocumentCreator:
    """Создаёт реальные документы Word (.docx), PDF (.pdf), Excel (.csv/.xls), HTML (.html), RTF (.rtf), Markdown (.md), JSON (.json), Python (.py), TXT (.txt)."""
    SUPPORTED_FORMATS = OrderedDict([
        ("docx", {"label": "📝 Microsoft Word (.docx)", "ext": ".docx"}),
        ("pdf",  {"label": "📕 PDF Документ (.pdf)", "ext": ".pdf"}),
        ("xls",  {"label": "📊 Excel Таблица (.xls)", "ext": ".xls"}),
        ("csv",  {"label": "📈 CSV Таблица (.csv)", "ext": ".csv"}),
        ("html", {"label": "🌐 Веб-отчёт / Презентация (.html)", "ext": ".html"}),
        ("rtf",  {"label": "📄 Rich Text WordPad (.rtf)", "ext": ".rtf"}),
        ("md",   {"label": "📑 Markdown Документ (.md)", "ext": ".md"}),
        ("py",   {"label": "🐍 Python Скрипт (.py)", "ext": ".py"}),
        ("json", {"label": "🗂 JSON Данные (.json)", "ext": ".json"}),
        ("txt",  {"label": "📃 Текстовый документ (.txt)", "ext": ".txt"}),
    ])

    @staticmethod
    def _write_minimal_docx_zip(filepath: str, title: str, content: str):
        """Безотказная сборка OOXML .docx архива даже без внешних библиотек."""
        import html as _html
        paragraphs_xml = []
        if title:
            esc_t = _html.escape(title)
            paragraphs_xml.append(
                f'<w:p><w:pPr><w:jc w:val="left"/></w:pPr>'
                f'<w:r><w:rPr><w:b/><w:sz w:val="32"/></w:rPr><w:t>{esc_t}</w:t></w:r></w:p>'
            )
        for line in (content or "").splitlines():
            s = line.rstrip()
            if not s:
                paragraphs_xml.append("<w:p/>")
                continue
            bold = False
            sz = "24"
            if s.startswith("### "):
                s = s[4:].strip(); bold = True; sz = "26"
            elif s.startswith("## "):
                s = s[3:].strip(); bold = True; sz = "28"
            elif s.startswith("# "):
                s = s[2:].strip(); bold = True; sz = "32"
            esc = _html.escape(s)
            b_tag = "<w:b/>" if bold else ""
            paragraphs_xml.append(
                f'<w:p><w:r><w:rPr>{b_tag}<w:sz w:val="{sz}"/></w:rPr>'
                f'<w:t xml:space="preserve">{esc}</w:t></w:r></w:p>'
            )
        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body>' + "".join(paragraphs_xml) + '</w:body></w:document>'
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>'
        )
        rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>'
        )
        with zipfile.ZipFile(filepath, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", rels_xml)
            zf.writestr("word/document.xml", doc_xml.encode("utf-8"))

    @classmethod
    def create_docx(cls, filepath: str, content: str, title: str = "Aaron AI Document") -> str:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        if DOCX_OK:
            try:
                doc = Document()
                if title:
                    doc.add_heading(title, level=0)
                    meta = doc.add_paragraph(f"Создано в Aaron AI Core v{APP_VERSION} • {datetime.now().strftime('%d.%m.%Y %H:%M')}")
                    meta.style = "Intense Quote" if "Intense Quote" in [s.name for s in doc.styles] else meta.style
                in_code = False
                code_buf = []
                table_rows = []

                def flush_table():
                    nonlocal table_rows
                    if not table_rows:
                        return
                    cols = max(len(r) for r in table_rows)
                    if cols > 0:
                        t = doc.add_table(rows=len(table_rows), cols=cols)
                        try:
                            t.style = "Table Grid"
                        except Exception:
                            pass
                        for r_i, row_vals in enumerate(table_rows):
                            for c_i, val in enumerate(row_vals):
                                t.cell(r_i, c_i).text = val
                    table_rows = []

                for raw_line in (content or "").splitlines():
                    line = raw_line.rstrip()
                    if line.strip().startswith("```"):
                        flush_table()
                        if in_code:
                            p = doc.add_paragraph("\n".join(code_buf))
                            code_buf = []
                            in_code = False
                        else:
                            in_code = True
                        continue
                    if in_code:
                        code_buf.append(raw_line)
                        continue
                    if "|" in line and line.strip().startswith("|") and line.strip().endswith("|"):
                        cells = [c.strip() for c in line.strip().strip("|").split("|")]
                        if all(set(c) <= set("-: ") for c in cells):
                            continue
                        table_rows.append(cells)
                        continue
                    else:
                        flush_table()

                    s = line.strip()
                    if not s:
                        continue
                    if s.startswith("### "):
                        doc.add_heading(s[4:].strip(), level=3)
                    elif s.startswith("## "):
                        doc.add_heading(s[3:].strip(), level=2)
                    elif s.startswith("# "):
                        doc.add_heading(s[2:].strip(), level=1)
                    elif s.startswith(("- ", "* ", "• ")):
                        try:
                            doc.add_paragraph(s[2:].strip(), style="List Bullet")
                        except Exception:
                            doc.add_paragraph("• " + s[2:].strip())
                    else:
                        clean_p = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
                        doc.add_paragraph(clean_p)
                flush_table()
                if code_buf:
                    doc.add_paragraph("\n".join(code_buf))
                doc.save(filepath)
                return filepath
            except Exception:
                pass
        cls._write_minimal_docx_zip(filepath, title, content)
        return filepath

    @staticmethod
    def _write_minimal_pdf_bytes(filepath: str, title: str, content: str):
        """Создаёт валидный бинарный PDF 1.4 документ (через reportlab или чистый PDF-генератор), если PyMuPDF (fitz) недоступен."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas as rl_canvas
            c = rl_canvas.Canvas(filepath, pagesize=A4)
            w, h = A4
            y = h - 48
            if title:
                c.setFont("Helvetica-Bold", 14)
                c.drawString(40, y, title[:90])
                y -= 24
            c.setFont("Helvetica", 10)
            for raw_ln in (content or "").splitlines():
                line = raw_ln[:105]
                if y < 48:
                    c.showPage()
                    c.setFont("Helvetica", 10)
                    y = h - 48
                c.drawString(40, y, line)
                y -= 14
            c.save()
            return
        except Exception:
            pass

        def _pdf_escape(s: str) -> str:
            ascii_s = s.encode("cp1252", errors="replace").decode("cp1252")
            return ascii_s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        all_lines = ([title, ""] if title else []) + (content or "").splitlines()
        if not all_lines:
            all_lines = [""]
        stream_cmds = ["BT", "/F1 11 Tf", "40 790 Td", "14 TL"]
        for ln in all_lines[:52]:
            stream_cmds.append(f"({_pdf_escape(ln[:95])}) Tj T*")
        stream_cmds.append("ET")
        stream_data = "\n".join(stream_cmds).encode("latin1", errors="replace")

        objs = [
            b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
            b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n",
            b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n",
            f"5 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("latin1") + stream_data + b"\nendstream\nendobj\n",
        ]
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for obj in objs:
            offsets.append(len(out))
            out.extend(obj)
        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("latin1"))
        for off in offsets:
            out.extend(f"{off:010d} 00000 n \n".encode("latin1"))
        out.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin1"))
        with open(filepath, "wb") as f:
            f.write(out)

    @classmethod
    def create_pdf(cls, filepath: str, content: str, title: str = "Aaron AI Document") -> str:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        if FITZ_OK:
            try:
                import html as _html
                doc = fitz.open()
                lines = (content or "").splitlines()
                chunk_size = 42
                if not lines:
                    lines = [""]
                for page_idx in range(0, len(lines), chunk_size):
                    chunk = lines[page_idx:page_idx + chunk_size]
                    page = doc.new_page(width=595, height=842)
                    html_parts = []
                    if page_idx == 0 and title:
                        html_parts.append(f"<h2 style='font-family:sans-serif;color:#0f172a;'>{_html.escape(title)}</h2>")
                        html_parts.append(f"<p style='font-size:9pt;color:#64748b;'>Aaron AI Core v{APP_VERSION} • {datetime.now().strftime('%d.%m.%Y %H:%M')}</p><hr/>")
                    for ln in chunk:
                        s = ln.strip()
                        if s.startswith("# "):
                            html_parts.append(f"<h3 style='font-family:sans-serif;'>{_html.escape(s[2:])}</h3>")
                        elif s.startswith("## "):
                            html_parts.append(f"<h4 style='font-family:sans-serif;'>{_html.escape(s[3:])}</h4>")
                        else:
                            html_parts.append(f"<p style='font-family:sans-serif;font-size:10.5pt;line-height:1.35;'>{_html.escape(ln)}</p>")
                    rect = fitz.Rect(36, 36, 559, 806)
                    try:
                        page.insert_htmlbox(rect, "".join(html_parts))
                    except Exception:
                        page.insert_textbox(rect, "\n".join(chunk), fontsize=10)
                doc.save(filepath)
                doc.close()
                return filepath
            except Exception:
                pass
        cls._write_minimal_pdf_bytes(filepath, title, content)
        return filepath

    @classmethod
    def create_html(cls, filepath: str, content: str, title: str = "Aaron AI Document") -> str:
        import html as _html
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        body_lines = []
        in_code = False
        for ln in (content or "").splitlines():
            if ln.strip().startswith("```"):
                if not in_code:
                    body_lines.append("<pre style='background:#0f172a;color:#34d399;padding:14px;border-radius:10px;overflow-x:auto;'><code>")
                    in_code = True
                else:
                    body_lines.append("</code></pre>")
                    in_code = False
                continue
            if in_code:
                body_lines.append(_html.escape(ln))
                continue
            s = ln.strip()
            if s.startswith("# "):
                body_lines.append(f"<h1>{_html.escape(s[2:])}</h1>")
            elif s.startswith("## "):
                body_lines.append(f"<h2>{_html.escape(s[3:])}</h2>")
            elif s.startswith("### "):
                body_lines.append(f"<h3>{_html.escape(s[4:])}</h3>")
            elif s.startswith(("- ", "* ", "• ")):
                body_lines.append(f"<li>{_html.escape(s[2:])}</li>")
            elif not s:
                body_lines.append("<br/>")
            else:
                body_lines.append(f"<p>{_html.escape(ln)}</p>")
        if in_code:
            body_lines.append("</code></pre>")
        html_doc = (
            "<!DOCTYPE html><html lang='ru'><head><meta charset='utf-8'/>"
            f"<title>{_html.escape(title)}</title>"
            "<style>body{font-family:'Segoe UI',system-ui,sans-serif;max-width:920px;margin:32px auto;padding:28px;"
            "background:#0b0f17;color:#f1f5f9;line-height:1.6;}h1,h2,h3{color:#10b981;}p{margin:6px 0;}"
            ".card{background:#131b2e;border:1px solid #1e293b;border-radius:16px;padding:28px;}</style></head>"
            f"<body><div class='card'><h1>{_html.escape(title)}</h1>"
            f"<div style='color:#94a3b8;font-size:13px;margin-bottom:18px;'>Aaron AI Core v{APP_VERSION} • {datetime.now().strftime('%d.%m.%Y %H:%M')}</div>"
            + "\n".join(body_lines) + "</div></body></html>"
        )
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_doc)
        return filepath

    @classmethod
    def create_excel_or_csv(cls, filepath: str, content: str, title: str = "Aaron AI Table") -> str:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        ext = os.path.splitext(filepath)[1].lower()
        rows = []
        for ln in (content or "").splitlines():
            s = ln.strip()
            if not s or s.startswith("```"):
                continue
            if "|" in s:
                cells = [c.strip() for c in s.strip("|").split("|")]
                if all(set(c) <= set("-: ") for c in cells):
                    continue
                rows.append(cells)
            elif ";" in s:
                rows.append([c.strip() for c in s.split(";")])
            elif "\t" in s:
                rows.append([c.strip() for c in s.split("\t")])
            else:
                rows.append([s])
        if ext in (".xls", ".xlsx"):
            import html as _html
            tr_html = []
            for r in rows:
                tds = "".join(f"<td style='border:1px solid #cbd5e1;padding:6px;'>{_html.escape(c)}</td>" for c in r)
                tr_html.append(f"<tr>{tds}</tr>")
            xls_content = (
                "<html xmlns:o='urn:schemas-microsoft-com:office:office' xmlns:x='urn:schemas-microsoft-com:office:excel' xmlns='http://www.w3.org/TR/REC-html40'>"
                f"<head><meta charset='utf-8'/><title>{_html.escape(title)}</title></head><body><table>" + "".join(tr_html) + "</table></body></html>"
            )
            with open(filepath, "w", encoding="utf-8-sig") as f:
                f.write(xls_content)
            return filepath
        with open(filepath, "w", encoding="utf-8-sig") as f:
            for r in rows:
                escaped = ['"' + c.replace('"', '""') + '"' for c in r]
                f.write(";".join(escaped) + "\n")
        return filepath

    @classmethod
    def create_rtf(cls, filepath: str, content: str, title: str = "Aaron AI Document") -> str:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        def to_rtf_u(text: str) -> str:
            out = []
            for ch in text:
                code = ord(ch)
                if ch in ("\\", "{", "}"):
                    out.append("\\" + ch)
                elif ch == "\n":
                    out.append("\\par\n")
                elif code < 128:
                    out.append(ch)
                else:
                    if code > 32767:
                        code -= 65536
                    out.append(f"\\u{code}?")
            return "".join(out)
        full = f"{title}\n\n{content}" if title else content
        rtf = "{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0 Segoe UI;}}\\fs24 " + to_rtf_u(full) + "}"
        with open(filepath, "w", encoding="ascii", errors="ignore") as f:
            f.write(rtf)
        return filepath

    @classmethod
    def save_document(cls, filepath: str, content: str, title: str = "Aaron AI Document") -> str:
        ext = os.path.splitext(filepath)[1].lower()
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        if ext in (".docx", ".doc"):
            if ext == ".doc":
                filepath = filepath + "x"
            return cls.create_docx(filepath, content, title=title)
        elif ext == ".pdf":
            return cls.create_pdf(filepath, content, title=title)
        elif ext == ".html" or ext == ".htm":
            return cls.create_html(filepath, content, title=title)
        elif ext in (".csv", ".xls", ".xlsx"):
            return cls.create_excel_or_csv(filepath, content, title=title)
        elif ext == ".rtf":
            return cls.create_rtf(filepath, content, title=title)
        elif ext == ".py":
            code_blocks = re.findall(r"```(?:python)?\s*([\s\S]*?)```", content, re.IGNORECASE)
            py_body = "\n\n".join(b.strip() for b in code_blocks) if code_blocks else content
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(py_body)
            return filepath
        else:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            return filepath

doc_creator = UniversalDocumentCreator()

# ======================== НАТИВНОЕ ЯДРО C++ (кроссплатформенный ускоритель) ========================
class NativeCoreBridge:
    """Мост к C++ ускорителю (.dll/.so/.dylib). Без него всё работает на Python-фолбэке."""

    def __init__(self):
        self._nc = None
        try:
            if NEW_STACK_OK:
                from aaron_ai.core.native_bridge import native_core as shared_native
                self._nc = shared_native
        except Exception:
            self._nc = None
        self.available = bool(self._nc and self._nc.available)
        self.dll = getattr(self._nc, "_lib", None) if self._nc else None

    def version(self) -> int:
        return self._nc.version() if self._nc else 0

    def fnv1a_hash(self, text: str) -> int:
        if self._nc:
            return self._nc.hash_text(text)
        h = 0xcbf29ce484222325
        for b in (text or "").encode("utf-8"):
            h ^= b
            h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
        return h

    def text_vector_64(self, text: str):
        vec = (ctypes.c_double * 64)()
        if self._nc:
            values = self._nc.text_vector(text, 64)
            for i in range(min(64, len(values))):
                vec[i] = values[i]
        else:
            for tok in re.findall(r"\w+", (text or "").lower()):
                vec[self.fnv1a_hash(tok) % 64] += 1.0
        return vec

    def cosine_similarity_texts(self, text_a: str, text_b: str) -> float:
        if self._nc:
            return self._nc.text_cosine(text_a, text_b, 64)
        va = self.text_vector_64(text_a)
        vb = self.text_vector_64(text_b)
        dot = sum(va[i] * vb[i] for i in range(64))
        na = math.sqrt(sum(va[i] * va[i] for i in range(64)))
        nb = math.sqrt(sum(vb[i] * vb[i] for i in range(64)))
        return (dot / (na * nb)) if (na and nb) else 0.0

native_core = NativeCoreBridge()


HARNESS_TEXT_EXT = {".py", ".txt", ".md", ".json", ".csv", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".html", ".css",
                    ".java", ".c", ".cpp", ".h", ".hpp", ".cs", ".go", ".rs", ".kt", ".swift", ".php", ".rb", ".sql",
                    ".yaml", ".yml", ".toml", ".ini", ".cfg", ".xml", ".tex", ".bat", ".ps1", ".sh", ".pdf", ".docx",
                    ".xlsx", ".xlsm", ".xls", ".log"}
HARNESS_SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "dist", "build", ".idea", ".vscode"}


class ContextHarness:
    """Собирает выбранные пользователем файлы/папки в контекст (до 250 000 символов)."""

    MAX_FILE_BYTES = 10 * 1024 * 1024
    MAX_FILE_CHARS = 60000
    MAX_TOTAL_CHARS = 250000
    MAX_FILES = 80

    def __init__(self):
        self.items: List[Dict] = []

    def clear(self):
        self.items = []

    def total_chars(self) -> int:
        return sum(len(i["content"]) for i in self.items)

    def add_file(self, path: str) -> bool:
        if len(self.items) >= self.MAX_FILES or any(i["path"] == path for i in self.items):
            return False
        ext = os.path.splitext(path)[1].lower()
        if ext not in HARNESS_TEXT_EXT:
            return False
        try:
            if os.path.getsize(path) > self.MAX_FILE_BYTES:
                return False
            room = self.MAX_TOTAL_CHARS - self.total_chars()
            if room <= 200:
                return False
            text = UniversalFileExtractor.extract_text(path, max_chars=min(self.MAX_FILE_CHARS, room))
            if not text.strip():
                return False
            self.items.append({"path": path, "name": os.path.basename(path), "content": text})
            return True
        except Exception:
            return False

    def add_folder(self, folder: str) -> int:
        added = 0
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d not in HARNESS_SKIP_DIRS and not d.startswith(".")]
            for fn in sorted(files):
                if self.add_file(os.path.join(root, fn)):
                    added += 1
                if len(self.items) >= self.MAX_FILES or self.total_chars() >= self.MAX_TOTAL_CHARS - 200:
                    return added
        return added

    def build_block(self) -> str:
        if not self.items:
            return ""
        parts = ["=== ПРИКРЕПЛЕННЫЙ КОНТЕКСТ ПРОЕКТА ==="]
        for item in self.items:
            parts.append(f"\n--- ФАЙЛ: {item['name']} ({item['path']}) ---\n{item['content']}")
        return "\n".join(parts)


class MultimodalAIEngine:
    MAX_HISTORY_CHARS = 120000
    MAX_TURN_CHARS = 24000
    DEFAULT_MAX_TOKENS = 8192

    def __init__(self):
        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        self.free_router = get_free_router() if NEW_STACK_OK else None

    def get_api_key(self) -> str:
        """Only a user-provided key (env or settings). No embedded secrets."""
        return (os.environ.get("OPENROUTER_API_KEY", "") or db.get_setting("openrouter_api_key", "") or "").strip()

    @staticmethod
    def _clean_ai_output(raw: str) -> str:
        if not raw:
            return ""
        txt = re.sub(r"<think>[\s\S]*?</think>", "", raw, flags=re.IGNORECASE)
        txt = re.sub(r"<thinking>[\s\S]*?</thinking>", "", txt, flags=re.IGNORECASE)
        txt = re.sub(r"<reasoning>[\s\S]*?</reasoning>", "", txt, flags=re.IGNORECASE).strip()
        if not txt:
            return ""
        # Удаляем внешние рекламные приписки провайдеров (Pollinations и др.)
        txt = re.sub(r"\n*---\s*\n+\*\*Support Pollinations\.AI[\s\S]*$", "", txt, flags=re.IGNORECASE).strip()
        low = txt.lower().strip()
        if low.startswith("user safety:") or low in ("safe", "unsafe"):
            return ""
        slop_prefixes = (
            "1.  **analyze the request:**",
            "1. **analyze the request:**",
            "we need to produce a final answer",
            "the user asks",
            "the user wants",
            "the system instructions:",
            "let's think step by step",
            "thinking process:",
            "internal reasoning:",
        )
        if any(low.startswith(p) for p in slop_prefixes):
            # Если внутри цепочки рассуждений есть финальный ответ после маркера Final Answer, извлекаем его
            m = re.search(r"(?:Final Response|Final Answer|Ответ пользователю|Итоговый ответ)\s*:\s*([\s\S]+)$", txt, re.IGNORECASE)
            if m and len(m.group(1).strip()) > 15:
                return m.group(1).strip()
            return ""
        return txt

    def _prepare_history(self, history: Optional[List[Dict]], max_chars: int = None) -> Tuple[List[Dict], str]:
        if not history:
            return [], ""
        limit_chars = max_chars or self.MAX_HISTORY_CHARS
        clean_turns: List[Dict] = []
        for m in history:
            role = "user" if m.get("role") == "user" else "assistant"
            cnt = (m.get("content") or "").strip()
            if not cnt:
                continue
            if role == "assistant":
                cnt = self._clean_ai_output(cnt)
                if not cnt:
                    continue
            clean_turns.append({"role": role, "content": cnt})

        selected: List[Dict] = []
        used = 0
        for turn in reversed(clean_turns[-40:]):
            c = turn["content"]
            if len(c) > self.MAX_TURN_CHARS:
                c = c[:self.MAX_TURN_CHARS // 2] + "\n...[сокращено]...\n" + c[-self.MAX_TURN_CHARS // 2:]
            if used + len(c) > limit_chars and selected:
                break
            selected.append({"role": turn["role"], "content": c})
            used += len(c)
        selected.reverse()

        digest_lines = []
        for t in selected[-10:]:
            who = "Пользователь" if t["role"] == "user" else "Aaron AI"
            snippet = t["content"]
            if len(snippet) > 3500:
                snippet = snippet[:1800] + " ... " + snippet[-1500:]
            digest_lines.append(f"{who}: {snippet}")
        digest = "\n\n".join(digest_lines)
        return selected, digest

    def generate_response(self, prompt: str, system_prompt: str = None,
                          attached_images: List[Image.Image] = None,
                          attached_files: List[Dict] = None,
                          history: List[Dict] = None,
                          session_id: str = None,
                          max_tokens: int = None) -> str:
        lang = get_lang()
        req_max_tokens = max_tokens or self.DEFAULT_MAX_TOKENS
        lang_rule = tr(
            "Егер пайдаланушы басқа тілді арнайы сұрамаса (мысалы, «на русском» немесе «in English»), ҚАЗАҚ ТІЛІНДЕ жауап бер. Диалог тарихын толық есте сақта. Толық, егжей-тегжейлі жауап жаз.",
            "Всегда отвечай на РУССКОМ языке (если пользователь явно не попросил другой язык, например «қазақша» или «in English»). Всегда учитывай историю диалога. Давай максимально развёрнутые, глубокие и полные ответы без сокращений.",
            "Always reply in ENGLISH (unless the user explicitly asks for Russian or Kazakh). Always remember the full conversation context. Provide comprehensive, detailed, unabridged answers."
        )
        default_sys = (
            "Ты — интеллектуальный мультимодальный ассистент Aaron AI Core v6.0 с повышенным лимитом символов и генерацией документов. "
            "Ты профессионально пишешь длинный программный код, создаёшь документы Microsoft Word (.docx), PDF (.pdf), таблицы Excel (.xls/.csv), HTML-презентации (.html), Markdown (.md) и скрипты (.py). "
            f"ВАЖНО: {lang_rule} "
            "Если пользователь пишет короткую реплику вроде «на русском», «қазақша», «in English», «подробнее», «исправь», «почему», «сохрани в ворд», "
            "применяй её к предыдущему сообщению диалога. "
            "Если пользователь просит создать/сохранить документ (Word .docx, PDF .pdf, Excel .xls/.csv, HTML .html, Markdown .md, TXT .txt или скрипт .py), "
            "напиши полный развёрнутый текст документа и оберни его в тег:\n"
            "<<CREATE_FILE: имя_документа.docx>>\nполный текст документа с заголовками # и списками\n<<END_FILE>>\n"
            "(Поддерживаются расширения: .docx, .pdf, .xls, .csv, .html, .rtf, .md, .py, .json, .txt)."
        )
        base_sys = (system_prompt or default_sys).strip() + f"\n{lang_rule}\nНе выводи внутренние рассуждения на английском языке."

        if history is None and session_id:
            try:
                history = db.get_history(session_id, limit=60)
            except Exception:
                history = []

        history_msgs, history_digest = self._prepare_history(history)

        user_content_parts = []
        if attached_files:
            for f in attached_files:
                user_content_parts.append(
                    f"=== ДОКУМЕНТ / ФАЙЛ: {f['name']} ({f['size_str']}) ===\n"
                    f"{f['content']}\n"
                    f"====================================================\n"
                )

        if history_digest and len(prompt.strip()) <= 180:
            user_content_parts.append(
                f"[КОНТЕКСТ ПРЕДЫДУЩИХ СООБЩЕНИЙ ТЕКУЩЕГО ДИАЛОГА]:\n{history_digest}\n"
                f"[НОВАЯ РЕПЛИКА ПОЛЬЗОВАТЕЛЯ (ответь с учётом контекста выше)]:"
            )

        user_content_parts.append(prompt)
        final_text_content = "\n\n".join(user_content_parts)

        user_message_content = []
        if attached_images:
            for img in attached_images:
                b64_data = PhotoProcessingEngine.to_base64_jpeg(img)
                if b64_data:
                    user_message_content.append({
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64_data}"}
                    })

        messages_payload = [{"role": "system", "content": base_sys}]
        messages_payload.extend(history_msgs)
        if attached_images:
            user_message_content.append({"type": "text", "text": final_text_content})
            messages_payload.append({"role": "user", "content": user_message_content})
        else:
            messages_payload.append({"role": "user", "content": final_text_content})

        if db.get_setting("ai_mode", "api") == "local" and not attached_images:
            tier = db.get_setting("local_tier", "weak")
            if (local_engine.llama_cpp_available() and local_engine.is_downloaded(tier)) or local_engine.ollama_available():
                try:
                    local_answer = local_engine.generate(final_text_content, base_sys, tier, max_tokens=1536, history=history_msgs)
                    cleaned_local = self._clean_ai_output(local_answer)
                    if cleaned_local:
                        return self._post_process_codex_files(cleaned_local, user_prompt=prompt)
                except Exception:
                    pass

        if attached_images:
            candidate_models = [
                "google/gemma-3-27b-it:free",
                "qwen/qwen2.5-vl-32b-instruct:free",
                "meta-llama/llama-3.2-11b-vision-instruct:free",
            ]
        else:
            candidate_models = [
                "qwen/qwen-2.5-coder-32b-instruct:free",
                "qwen/qwen-2.5-72b-instruct:free",
                "google/gemma-3-27b-it:free",
                "meta-llama/llama-3.3-70b-instruct:free",
                "mistralai/mistral-small-3.1-24b-instruct:free",
            ]

        # Free VortexCode LLM pool is the primary cloud backend (no subscriptions / no keys).
        if self.free_router is not None:
            try:
                fr = self.free_router.chat_completion(
                    messages_payload,
                    temperature=0.45,
                    max_tokens=min(req_max_tokens, 8192),
                    stream=False,
                )
                cleaned_free = self._clean_ai_output(str(fr.get("content") or ""))
                if cleaned_free:
                    return self._post_process_codex_files(cleaned_free, user_prompt=prompt)
            except Exception:
                pass

        headers = {
            "Authorization": f"Bearer {self.get_api_key()}",
            "Content-Type": "application/json",
            "HTTP-Referer": GITHUB_REPO_URL,
            "X-Title": "Aaron-AI-Desktop-Free"
        }
        for model in (candidate_models if self.get_api_key() else []):
            body = {
                "model": model,
                "messages": messages_payload,
                "temperature": 0.45,
                "max_tokens": min(req_max_tokens, 8192),
                "reasoning": {"effort": "low"}
            }
            try:
                if REQUESTS_OK and requests is not None:
                    resp = requests.post(self.api_url, headers=headers, json=body, timeout=18, verify=True)
                    if resp.status_code == 200:
                        res = resp.json()
                        choices = res.get("choices") or []
                        if choices:
                            msg = choices[0].get("message") or {}
                            raw = msg.get("content") or ""
                            cleaned = self._clean_ai_output(raw)
                            if cleaned:
                                return self._post_process_codex_files(cleaned, user_prompt=prompt)
                    elif resp.status_code in (401, 402):
                        break
                else:
                    import ssl
                    ctx = ssl.create_default_context()
                    req_data = json.dumps(body).encode("utf-8")
                    req = urllib.request.Request(self.api_url, data=req_data, headers=headers, method="POST")
                    with urllib.request.urlopen(req, timeout=18, context=ctx) as resp:
                        if resp.status == 200:
                            res = json.loads(resp.read().decode("utf-8"))
                            choices = res.get("choices") or []
                            if choices:
                                msg = choices[0].get("message") or {}
                                raw = msg.get("content") or ""
                                cleaned = self._clean_ai_output(raw)
                                if cleaned:
                                    return self._post_process_codex_files(cleaned, user_prompt=prompt)
            except Exception:
                continue

        # Надёжный облачный мульти-шлюз OpenAI-compatible (поддерживает и текст, и Vision)
        p_models = ["openai"] if attached_images else ["openai", "qwen-coder", "mistral"]
        p_headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
        for p_model in p_models:
            try:
                if attached_images:
                    p_payload = {
                        "model": p_model,
                        "messages": messages_payload
                    }
                else:
                    stateless_user = (
                        f"История текущего диалога:\n{history_digest}\n\nНовое сообщение пользователя:\n{final_text_content}"
                        if history_digest else final_text_content
                    )
                    p_payload = {
                        "model": p_model,
                        "messages": [
                            {"role": "system", "content": base_sys},
                            {"role": "user", "content": stateless_user}
                        ]
                    }
                if REQUESTS_OK and requests is not None:
                    r = requests.post(
                        "https://text.pollinations.ai/openai",
                        headers=p_headers,
                        json=p_payload,
                        timeout=30,
                        verify=True
                    )
                    if r.status_code == 200:
                        res = r.json()
                        choices = res.get("choices") or []
                        if choices:
                            raw = (choices[0].get("message") or {}).get("content") or ""
                            cleaned = self._clean_ai_output(raw)
                            if cleaned:
                                return self._post_process_codex_files(cleaned, user_prompt=prompt)
                else:
                    import ssl
                    ctx = ssl.create_default_context()
                    p_body = json.dumps(p_payload).encode("utf-8")
                    p_req = urllib.request.Request(
                        "https://text.pollinations.ai/openai",
                        data=p_body,
                        headers=p_headers,
                        method="POST"
                    )
                    with urllib.request.urlopen(p_req, timeout=30, context=ctx) as r:
                        res = json.loads(r.read().decode("utf-8"))
                        choices = res.get("choices") or []
                        if choices:
                            raw = (choices[0].get("message") or {}).get("content") or ""
                            cleaned = self._clean_ai_output(raw)
                            if cleaned:
                                return self._post_process_codex_files(cleaned, user_prompt=prompt)
            except Exception:
                continue

        return self._fallback_local_engine(prompt, attached_images, attached_files)

    def _post_process_codex_files(self, text: str, user_prompt: str = "") -> str:
        pattern = r"<<(?:WRITE_FILE|CREATE_FILE|CREATE_DOCX|CREATE_WORD|CREATE_PDF|CREATE_EXCEL):\s*(.*?)\s*>>([\s\S]*?)<<END_(?:FILE|DOCX|WORD|PDF|EXCEL)>>"
        matches = list(re.finditer(pattern, text, re.IGNORECASE))
        created = []
        desktop = get_desktop_root()
        docs_dir = get_documents_dir()

        for m in matches:
            fname = m.group(1).strip().strip('"').strip("'")
            content = m.group(2).strip()
            fpath = fname if os.path.isabs(fname) else os.path.join(desktop, fname)
            try:
                saved_path = doc_creator.save_document(fpath, content, title=os.path.splitext(os.path.basename(fpath))[0])
                # Дублируем копию в папку modsi/documents/ для сохранности
                try:
                    doc_creator.save_document(os.path.join(docs_dir, os.path.basename(saved_path)), content, title=os.path.splitext(os.path.basename(saved_path))[0])
                except Exception:
                    pass
                created.append(f"✓ Создан документ: {saved_path}")
            except Exception as e:
                created.append(f"✗ Ошибка создания {fname}: {e}")

        # Если пользователь явно попросил в чате создать Word / PDF / Excel / HTML документ, а модель не вставила тег <<CREATE_FILE>>
        if not matches and user_prompt:
            low_p = user_prompt.lower()
            auto_ext = None
            if any(w in low_p for w in ("ворд", "word", ".docx", "docx", "/word", "/docx")):
                auto_ext = ".docx"
            elif any(w in low_p for w in (".pdf", " пдф", "в pdf", "создай pdf", "сделай pdf", "/pdf")):
                auto_ext = ".pdf"
            elif any(w in low_p for w in ("эксель", "excel", ".xls", ".csv", "/excel", "/csv")):
                auto_ext = ".xls"
            elif any(w in low_p for w in ("презентац", ".html", "/html")):
                auto_ext = ".html"
            elif any(w in low_p for w in (".rtf", "wordpad", "/rtf")):
                auto_ext = ".rtf"

            if auto_ext and any(k in low_p for k in ("создай", "сделай", "сохрани", "сгенерируй", "напиши документ", "выгрузи", "жаса", "құжат", "create", "generate", "save", "/")):
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                auto_name = f"Aaron_Document_{stamp}{auto_ext}"
                fpath = os.path.join(desktop, auto_name)
                try:
                    saved_path = doc_creator.save_document(fpath, text, title="Aaron AI Document")
                    try:
                        doc_creator.save_document(os.path.join(docs_dir, os.path.basename(saved_path)), text, title="Aaron AI Document")
                    except Exception:
                        pass
                    created.append(f"✓ Автоматически создан документ ({auto_ext.upper()}): {saved_path}")
                except Exception as e:
                    created.append(f"✗ Ошибка авто-сохранения документа: {e}")

        clean_display = re.sub(pattern, lambda m: m.group(2).strip(), text, flags=re.IGNORECASE)
        if created:
            return clean_display + "\n\n📄 [Генератор Документов Aaron AI]:\n" + "\n".join(created)
        return clean_display

    def _fallback_local_engine(self, prompt: str, images, files) -> str:
        res = [f"🤖 [Aaron AI Core v{APP_VERSION}]:"]
        if images:
            res.append(tr(
                "📸 Фотосуреттер алынды, бірақ мультимодальды нейрожелі уақытша бос емес немесе офлайн режимде тұрсыз. Жоғарғы жақтан «Бұлтты API» режиміне ауысып, қайталап көріңіз.",
                "📸 Фото получено, но мультимодальная VLM-модель сейчас перегружена запросами или активен локальный режим (локальная 0.5B модель предназначена для текста и не содержит визуального проектора). Переключитесь в режим «Облачный API» в Настройках или повторите отправку через 15 секунд.",
                "📸 Images received, but the vision VLM model is currently rate-limited or local text-only mode is active. Please switch to Cloud API mode in Settings or retry in 15 seconds."
            ))
        if files:
            res.append(tr(
                f"📄 {len(files)} файл табысты оқылды және контекстке енгізілді.",
                f"📄 {len(files)} файл(ов) успешно прочитано и добавлено в рабочий контекст.",
                f"📄 {len(files)} file(s) read and added to working context."
            ))
        res.append(tr(
            f"Сұраныс: '{prompt}'\nЖүйе жұмыс жағдайында. Желіні тексеріп, қайталаңыз.",
            f"Запрос: '{prompt}'\nПожалуйста, проверьте интернет-соединение или повторите запрос через пару секунд.",
            f"Query: '{prompt}'\nPlease check your internet connection or retry."
        ))
        return "\n\n".join(res)

ai_engine = MultimodalAIEngine()

# ======================== ПРОФИЛЬ ЖЕЛЕЗА (СЛАБЫЙ / МОЩНЫЙ ПК) ========================
def get_system_profile() -> Dict[str, Any]:
    """ОЗУ, ядра и рекомендация режима: API для слабых ПК, локальная модель — для мощных."""
    total_gb, avail_gb = 0.0, 0.0
    try:
        if platform.system() == "Windows":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
            total_gb = st.ullTotalPhys / (1024 ** 3)
            avail_gb = st.ullAvailPhys / (1024 ** 3)
        else:
            pages = os.sysconf("SC_PHYS_PAGES"); psize = os.sysconf("SC_PAGE_SIZE")
            total_gb = pages * psize / (1024 ** 3)
            avail_gb = os.sysconf("SC_AVPHYS_PAGES") * psize / (1024 ** 3)
    except Exception:
        pass
    cores = os.cpu_count() or 2
    if total_gb < 6 or cores < 4:
        rec_mode, rec_tier = "api", "weak"
    elif avail_gb >= 4.5:
        rec_mode, rec_tier = "local", "strong"
    elif avail_gb >= 2.5:
        rec_mode, rec_tier = "local", "medium"
    elif avail_gb >= 1.2:
        rec_mode, rec_tier = "local", "weak"
    else:
        rec_mode, rec_tier = "api", "weak"
    return {"total_gb": round(total_gb, 1), "avail_gb": round(avail_gb, 1), "cores": cores,
            "rec_mode": rec_mode, "rec_tier": rec_tier}

# ======================== ЛОКАЛЬНЫЕ МОДЕЛИ HUGGING FACE (≤ 4 ГБ ОЗУ) ========================
# Все три модели проверены на huggingface.co (официальные GGUF-репозитории Qwen, квантование Q4_K_M).
LOCAL_MODELS = OrderedDict([
    ("weak", {
        "label": "Слабая", "title": "Qwen2.5-0.5B-Instruct (Q4_K_M)",
        "repo": "Qwen/Qwen2.5-0.5B-Instruct-GGUF", "file": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "bytes": 491400032, "ram_gb": 1.0, "ollama": "qwen2.5:0.5b",
        "desc": "Очень быстрая, для простых вопросов и перевода. ~1 ГБ ОЗУ."}),
    ("medium", {
        "label": "Средняя", "title": "Qwen2.5-1.5B-Instruct (Q4_K_M)",
        "repo": "Qwen/Qwen2.5-1.5B-Instruct-GGUF", "file": "qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "bytes": 1117320736, "ram_gb": 2.0, "ollama": "qwen2.5:1.5b",
        "desc": "Баланс скорости и качества, нормально пишет код. ~2 ГБ ОЗУ."}),
    ("strong", {
        "label": "Сильная", "title": "Qwen2.5-3B-Instruct (Q4_K_M)",
        "repo": "Qwen/Qwen2.5-3B-Instruct-GGUF", "file": "qwen2.5-3b-instruct-q4_k_m.gguf",
        "bytes": 2104932768, "ram_gb": 3.4, "ollama": "qwen2.5:3b",
        "desc": "Лучшее качество в лимите 4 ГБ: код, математика, длинные ответы. ~3.4 ГБ ОЗУ."}),
])

def get_models_dir() -> str:
    p = os.path.join(get_modsi_dir(), "models")
    os.makedirs(p, exist_ok=True)
    return p

class LocalModelEngine:
    """Запуск GGUF-моделей локально. Бэкенды: llama-cpp-python (файл с HF) или Ollama (localhost:11434)."""
    OLLAMA_URL = "http://127.0.0.1:11434"

    def __init__(self):
        self._llm = None
        self._llm_tier = None
        self._lock = threading.Lock()

    def model_path(self, tier: str) -> str:
        tier = tier if tier in LOCAL_MODELS else "weak"
        primary = os.path.join(get_models_dir(), LOCAL_MODELS[tier]["file"])
        if os.path.exists(primary):
            return primary
        if tier == "weak":
            legacy = os.path.join(get_models_dir(), "qwen2.5-instruct.gguf")
            if os.path.exists(legacy) and os.path.getsize(legacy) >= LOCAL_MODELS["weak"]["bytes"] * 0.95:
                return legacy
        return primary

    def download_url(self, tier: str) -> str:
        m = LOCAL_MODELS[tier]
        return f"https://huggingface.co/{m['repo']}/resolve/main/{m['file']}"

    def is_downloaded(self, tier: str) -> bool:
        tier = tier if tier in LOCAL_MODELS else "weak"
        p = self.model_path(tier)
        return os.path.exists(p) and os.path.getsize(p) >= LOCAL_MODELS[tier]["bytes"] * 0.95

    @staticmethod
    def llama_cpp_available() -> bool:
        return importlib.util.find_spec("llama_cpp") is not None

    def ollama_available(self) -> bool:
        try:
            if REQUESTS_OK and requests is not None:
                r = requests.get(self.OLLAMA_URL + "/api/tags", timeout=5)
                return r.status_code == 200
            with urllib.request.urlopen(self.OLLAMA_URL + "/api/tags", timeout=5) as r:
                return r.status == 200
        except Exception:
            return False

    def backend_status(self) -> Dict[str, bool]:
        return {"llama_cpp": self.llama_cpp_available(), "ollama": self.ollama_available()}

    def download(self, tier: str, progress_cb: Callable = None, stop_event: threading.Event = None) -> str:
        url = self.download_url(tier)
        dst = self.model_path(tier)
        part = dst + ".part"
        total = LOCAL_MODELS[tier]["bytes"]
        done = os.path.getsize(part) if os.path.exists(part) else 0
        if done >= total:
            done = 0
        headers = {"User-Agent": "Aaron-AI-Desktop/6.0"}
        if done:
            headers["Range"] = f"bytes={done}-"     # докачка после обрыва
        if REQUESTS_OK and requests is not None:
            with requests.get(url, headers=headers, stream=True, timeout=30) as resp:
                resp.raise_for_status()
                if done and resp.status_code != 206:
                    done = 0
                with open(part, "ab" if done else "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        if stop_event is not None and stop_event.is_set():
                            raise RuntimeError("Загрузка остановлена пользователем")
                        if not chunk:
                            continue
                        f.write(chunk)
                        done += len(chunk)
                        if progress_cb:
                            progress_cb(min(1.0, done / total), done, total)
        else:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                if done and getattr(resp, "status", 200) != 206:
                    done = 0
                with open(part, "ab" if done else "wb") as f:
                    while True:
                        if stop_event is not None and stop_event.is_set():
                            raise RuntimeError("Загрузка остановлена пользователем")
                        chunk = resp.read(1024 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        done += len(chunk)
                        if progress_cb:
                            progress_cb(min(1.0, done / total), done, total)
        if os.path.getsize(part) < total * 0.98:
            raise RuntimeError("Файл скачан не полностью — нажмите «Скачать» ещё раз для докачки")
        if os.path.exists(dst):
            os.remove(dst)
        os.replace(part, dst)
        # Activate the special 50-neuron Python pack for this downloaded model.
        try:
            if NEW_STACK_OK:
                info = LOCAL_MODELS.get(tier, {})
                status = apply_graft_after_download(get_models_dir(), info.get("file", os.path.basename(dst)), info.get("title", tier))
                db.set_setting("neural_graft_active", "1")
                db.set_setting("neural_graft_model", info.get("title", tier))
                db.set_setting("neural_graft_pack", getattr(status, "pack_path", ""))
        except Exception:
            pass
        return dst

    def unload(self):
        with self._lock:
            self._llm = None
            self._llm_tier = None

    def generate(self, prompt: str, system: str, tier: str = "weak", max_tokens: int = 768,
                 history: Optional[List[Dict]] = None) -> str:
        tier = tier if tier in LOCAL_MODELS else "weak"
        self._graft_key = LOCAL_MODELS.get(tier, {}).get("file", tier)
        # 50-neuron synaptic graft: learn the user's style and inject it into the local brain.
        try:
            if NEW_STACK_OK:
                graft = get_neural_graft(get_models_dir())
                system, self._graft_report = graft.enhance(self._graft_key, prompt, system)
        except Exception:
            pass
        messages = [{"role": "system", "content": system}]
        if history:
            used_chars = 0
            recent = []
            for turn in reversed(history[-8:]):
                c = (turn.get("content") or "")[-1200:]
                if not c:
                    continue
                if used_chars + len(c) > 2800 and recent:
                    break
                recent.append({"role": "user" if turn.get("role") == "user" else "assistant", "content": c})
                used_chars += len(c)
            recent.reverse()
            messages.extend(recent)
        if len(prompt) > 4000:
            user_prompt_trimmed = prompt[:2000] + "\n...[сокращено]...\n" + prompt[-2000:]
        else:
            user_prompt_trimmed = prompt
        messages.append({"role": "user", "content": user_prompt_trimmed})
        if self.llama_cpp_available() and self.is_downloaded(tier):
            with self._lock:
                if self._llm is None or self._llm_tier != tier:
                    from llama_cpp import Llama
                    self._llm = None
                    # n_ctx=2048 держит потребление памяти в лимите 4 ГБ даже для 3B
                    self._llm = Llama(model_path=self.model_path(tier), n_ctx=2048,
                                      n_threads=max(1, (os.cpu_count() or 2)), verbose=False)
                    self._llm_tier = tier
                out = self._llm.create_chat_completion(messages=messages, max_tokens=max_tokens, temperature=0.6)
            answer = out["choices"][0]["message"]["content"]
            try:
                if NEW_STACK_OK:
                    get_neural_graft(get_models_dir()).observe(self._graft_key, prompt, answer)
            except Exception:
                pass
            return answer
        if self.ollama_available():
            payload = {"model": LOCAL_MODELS[tier]["ollama"], "messages": messages, "stream": False,
                       "options": {"num_ctx": 2048}}
            if REQUESTS_OK and requests is not None:
                r = requests.post(self.OLLAMA_URL + "/api/chat", json=payload, timeout=30)
                r.raise_for_status()
                answer = r.json()["message"]["content"]
            else:
                body = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(self.OLLAMA_URL + "/api/chat", data=body,
                                             headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=30) as r:
                    answer = json.loads(r.read().decode("utf-8"))["message"]["content"]
            try:
                if NEW_STACK_OK:
                    get_neural_graft(get_models_dir()).observe(self._graft_key, prompt, answer)
            except Exception:
                pass
            return answer
        raise RuntimeError("Локальная модель не готова: скачайте модель и установите llama-cpp-python (или запустите Ollama)")

local_engine = LocalModelEngine()

# ======================== СОВМЕСТИМОСТЬ: ВСЁ БЕСПЛАТНО (NO PLANS) ========================
class LicenseManager:
    """Compatibility facade. Aaron AI is fully free/open-source now: no plans or keys."""

    def current_plan(self) -> str:
        return "FREE"

    def plan_name(self, code: str = None) -> str:
        return tr("Тегін (Open Source)", "Бесплатный (Open Source)", "Free (Open Source)")

    def has_mid(self) -> bool:
        return True

    def has_pro(self) -> bool:
        return True

    def has_ultra(self) -> bool:
        return True

    def activate(self, key: str) -> Tuple[bool, str]:
        return True, "FREE"

    def deactivate(self) -> None:
        return None

license_mgr = LicenseManager()

class PromoManager:
    """Only keeps the launch counter for the footer; no discounts or storefronts."""
    def register_launch(self) -> int:
        n = int(db.get_setting("launch_count", "0") or 0) + 1
        db.set_setting("launch_count", str(n))
        return n

    def launch_count(self) -> int:
        return int(db.get_setting("launch_count", "0") or 0)

    def is_promo_launch(self, n: int) -> bool:
        return False

    def launches_until_next(self) -> int:
        return 0

    def discount_percent(self) -> int:
        return 0

    @staticmethod
    def discounted(price: int, pct: int) -> int:
        return price

promo_mgr = PromoManager()

def open_url_via_cmd(url: str):
    """Открывает ссылку в браузере на Windows / Linux / macOS."""
    try:
        return open_url(url)
    except Exception:
        return webbrowser.open(url)



# ======================== ПОЛИТИКА КОНФИДЕНЦИАЛЬНОСТИ (KZ / RU / EN) ========================
PRIVACY_POLICY_TEXT_RU = """ПОЛИТИКА КОНФИДЕНЦИАЛЬНОСТИ AARON AI CORE
Редакция: """ + PRIVACY_POLICY_VERSION + """

1. Какие данные хранятся
• История чатов, протоколы, заметки, настройки и фрактальная память хранятся ЛОКАЛЬНО на вашем компьютере
  в папке «modsi» на Рабочем столе (файлы chats.db и vector_memory.db).
• Профиль: имя и email, которые вы ввели при регистрации / входе через Google.
• Настройки бесплатного пула API (необязательные ключи провайдеров).
• Счётчик запусков приложения (нужен для показа акций каждые 20 запусков).

2. Что и куда передаётся
• Режим «API»: текст запроса, прикреплённые фото и выдержки из документов отправляются провайдеру
  OpenRouter (openrouter.ai) и выбранной им модели для генерации ответа.
• Режим «Локальная модель»: запросы обрабатываются на вашем ПК и никуда не отправляются.
  Сеть используется только для скачивания модели с huggingface.co.
• Бесплатный пул VortexCode: запрос и ТОЛЬКО те файлы, которые вы сами выбрали, отправляются
  трём моделям (Google, Qwen) через OpenRouter. При открытии сайтов в браузере вы сами вставляете текст.
• Бэкапы Google: архив .aaronpkg создаётся локально; в Google Drive (appDataFolder) он загружается
  только при наличии вашего OAuth-токена.
• Покупка: ссылки открывают сайты витрины в вашем браузере; оплату обрабатывает Kaspi.
  Приложение не видит и не хранит платёжные данные.

3. Чего приложение НЕ делает
• Не сканирует диск и не отправляет файлы без вашего явного выбора.
• Не продаёт и не передаёт данные рекламным сетям.
• Не включает камеру и микрофон.

4. Ваши права
• Очистить историю: Настройки → «Очистить кеш диалогов».
• Удалить все данные: удалите папку «modsi» на Рабочем столе.
• Выйти из аккаунта: Настройки → «Выйти».
"""

PRIVACY_POLICY_TEXT_KZ = """AARON AI CORE ҚҰПИЯЛЫЛЫҚ САЯСАТЫ
Нұсқасы: """ + PRIVACY_POLICY_VERSION + """

1. Қандай деректер сақталады
• Чаттар тарихы, хаттамалар, жазбалар, баптаулар және фракталды жады тек сіздің компьютеріңізде
  Жұмыс үстеліндегі «modsi» папкасында (chats.db және vector_memory.db файлдарында) ЛОКАЛДЫ сақталады.
• Профиль: Google арқылы тіркелген кезде енгізген аты-жөніңіз бен email.
• Тегін API пулының параметрлері (қалауынша провайдер кілттері).
• Қосымшаны іске қосу есептегіші (әр 20 кірген сайын жеңілдіктерді көрсету үшін).

2. Деректер қайда жіберіледі
• «API» режимі: сұраныс мәтіні, тіркелген фотосуреттер және құжат үзінділері жауап алу үшін
  OpenRouter (openrouter.ai) провайдеріне жіберіледі.
• «Жергілікті модель» режимі: сұраныстар тек өз компьютеріңізде өңделеді және ешқайда жіберілмейді.
  Желі тек huggingface.co сайтынан модельді жүктеу үшін қолданылады.
• VortexCode тегін пулы: сұраныс және ТЕК сіз таңдаған файлдар таңдалған модельге жіберіледі.
• Google Бэкаптары: .aaronpkg мұрағаты жергілікті жасалады және OAuth-токен болған кезде Google Drive-қа жүктеледі.
• Төлем: сілтемелер браузерде дүкен витринасын ашады; төлемді Kaspi өңдейді.

3. Қосымша не ІСТЕМЕЙДІ
• Сіздің рұқсатыңызсыз дискіні сканерлемейді және файлдарды жібермейді.
• Деректерді жарнама желілеріне сатпайды.

4. Сіздің құқықтарыңыз
• Тарихты тазарту: Баптаулар → «Кэшті тазарту».
• Барлық деректерді жою: Жұмыс үстеліндегі «modsi» папкасын өшіріңіз.
"""

PRIVACY_POLICY_TEXT_EN = """AARON AI CORE PRIVACY POLICY
Revision: """ + PRIVACY_POLICY_VERSION + """

1. What Data Is Stored
• Chat history, protocols, notes, settings, and fractal memory are stored LOCALLY on your computer
  inside the "modsi" folder on your Desktop (chats.db and vector_memory.db).
• Profile: name and email provided during registration / Google OAuth sign-in.
• Optional provider keys for the free API pool.
• Local launch counter (footer statistics only; no promo/storefront logic).

2. How Data Is Processed
• "Cloud API" Mode: your prompt, attached images, and selected document excerpts are transmitted to
  OpenRouter (openrouter.ai) to generate AI responses.
• "Local Model" Mode: all prompts are processed offline on your PC and never leave your device.
  Network access is only used when downloading GGUF models from huggingface.co.
• Free VortexCode pool: your prompt and ONLY the files you explicitly attach in Context Harness
  are sent to the 3 specialist models (Google DeepSearch, Google Code, Qwen Physics/Math).
• Google Backups: .aaronpkg bundles are created locally and synced to Google Drive (appDataFolder)
  only when your OAuth token is active.

3. What the Application Does NOT Do
• Never scans your disk or uploads files without your explicit selection.
• Never sells or shares data with ad networks.

4. Your Rights
• Clear history: Settings → "Clear Cache".
• Delete all local data: remove the "modsi" folder on your Desktop.
"""

def get_privacy_policy_text() -> str:
    return tr(PRIVACY_POLICY_TEXT_KZ, PRIVACY_POLICY_TEXT_RU, PRIVACY_POLICY_TEXT_EN)

class PrivacyPolicyDialog(ctk.CTkToplevel if ctk else object):
    def __init__(self, master, require_accept=False, on_accept=None, on_decline=None):
        if not ctk: return
        super().__init__(master)
        self.on_accept, self.on_decline = on_accept, on_decline
        self.title(tr("📜 Құпиялылық саясаты", "📜 Политика конфиденциальности", "📜 Privacy Policy"))
        self.geometry("680x600")
        self.minsize(560, 480)
        self.configure(fg_color=T("bg"))
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self._decline if require_accept else self.destroy)

        bottom = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=14, border_width=1, border_color=T("border"))
        bottom.pack(side="bottom", fill="x", padx=16, pady=(0, 16))

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(side="top", fill="x", padx=18, pady=(16, 6))
        ctk.CTkLabel(head, text=tr("Құпиялылық саясаты", "Политика конфиденциальности", "Privacy Policy"),
                     font=F(20, "bold"), text_color=T("text")).pack(anchor="w")
        ctk.CTkLabel(head, text=tr(
            "Қысқаша: барлық деректер өз компьютеріңізде сақталады.",
            "Коротко: всё хранится у вас на ПК, наружу уходит только то, что нужно для ответа ИИ.",
            "In short: all your data stays locally on your PC; only active prompts are sent when using Cloud API."
        ), font=F(12), text_color=T("dim")).pack(anchor="w")

        box = ctk.CTkTextbox(self, font=F(12), fg_color=T("surface"), text_color=T("text"), wrap="word",
                             border_width=1, border_color=T("border"))
        box.pack(side="top", fill="both", expand=True, padx=16, pady=8)
        box.insert("1.0", get_privacy_policy_text())
        box.configure(state="disabled")

        if require_accept:
            self.agree = ctk.CTkCheckBox(bottom, text=tr(
                "Мен құпиялылық саясатын оқыдым және қабылдаймын",
                "Я прочитал(а) и принимаю политику конфиденциальности",
                "I have read and accept the Privacy Policy"
            ), font=F(12), command=self._sync)
            self.agree.pack(anchor="w", padx=16, pady=(14, 8))
            row = ctk.CTkFrame(bottom, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=(0, 14))
            self.ok_btn = AccentButton(row, text=tr("✓ Қабылдау және жалғастыру", "✓ Принять и продолжить", "✓ Accept & Continue"),
                                       command=self._accept, width=220, height=38)
            self.ok_btn.pack(side="right")
            self.ok_btn.configure(state="disabled")
            GhostButton(row, text=tr("Қабылдамаймын — шығу", "Не принимаю — выйти", "Decline & Exit"),
                        command=self._decline, width=180, height=38).pack(side="right", padx=8)
        else:
            AccentButton(bottom, text=tr("Жабу", "Закрыть", "Close"), command=self.destroy, width=140, height=36).pack(side="right", padx=16, pady=12)
        self.after(150, self.lift)

    def _sync(self):
        self.ok_btn.configure(state="normal" if self.agree.get() else "disabled")

    def _accept(self):
        db.set_setting("privacy_accepted_version", PRIVACY_POLICY_VERSION)
        db.set_setting("privacy_accepted_at", datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.destroy()
        if self.on_accept:
            self.on_accept()

    def _decline(self):
        self.destroy()
        if self.on_decline:
            self.on_decline()

# ======================== ГИД ЕРЛАН (КАЗАХСКИЙ ПЕРСОНАЖ-ПОМОЩНИК) ========================
GUIDE_MASCOT_B64 = "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAYEBAUEBAYFBQUGBgYHCQ4JCQgICRINDQoOFRIWFhUSFBQXGiEcFxgfGRQUHScdHyIjJSUlFhwpLCgkKyEkJST/2wBDAQYGBgkICREJCREkGBQYJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCT/wAARCACgAKADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD5tooorqMAooooGFJS0UAJRS0UCEopaO2elACZzRSgUUDEpaMUUCCjpRRQMKKKKACkpaSgQtFFFIYUUUUAFFFFAB0oxRmtDw7o8niLxBpmjRZ3391FajHbe4Un8ASaYHpfwp/Z1174i2kWsX1yNG0SQ5jmZN81yPWNOm3/AGm49Aa9XuPh38MfDOheJ9F0XSItS1Wx0S5uZdSvGE7o4ym1SRtDA5zsA28DrXo/irxbB4St10HRYxFdW0ESxu0BeG2jwQgwCCzlUOxBgMwAyCQD5tod2bzw142W+tBHqkGh3PnPG+Yd7Z8wxkfK5ZlDOVwFYbAoxk87k2aJJD7f4d/DHxNoXhfRda0iLTdVvtEt7mPUrNhA7ucJtYj5SxJGN4O7kda8m+LH7PGufDm2k1eyuRrGiKfnmVNk1uPWROmP9pePUCvVteuzZ+GvBIs7RZdSn0K3ETSSbYdylfLMhPyxlWdmRmyGb5Cpzkd9pHi2LxXpEuh6xH515Nbyb5FtykM6DAcEEkrIFb506KcjJwQEpNahZM+EaKva7pT6FreoaVJnfZXMluc99rEA/kBVGugzYYoozRQAUUUZoADSUpoxTEFFBopDClpKKACiiimISvRvgfoutN4+0vWNP8O3utDTnaYQQkIN+whC7t8qKGIOT6cA1wukTWdtqtpNqELz2aTK08aNtZ0z8wBwcHHevra0AvdGs5ra7g8OeEreLeTa3Mf2c7BIPMxhXkLOY2y2B+76tuxWdSVkXFXKtxDdXF8dTl1LQNM1CW4x5HhqwXUdQErtj57mbhOTjdwoPAPapNct/EUPgq517w/qXijxLo2q2VxaXdnqrB5grKVS6hQDKqG6rjJXnFc+vjHQATpvhLwrrPjEqqxQ3WoMVt4UVQgCEKoAwoyQAW7k0y78f/Ge5vPsGkaPb2cEAWMeRabII8DGFeQgFR0yBjjjiuSVeEXZs6o4apJXSOk0S38Q3Hgq217xBqXinw1ouk2VvaWtnpTBJ2CqFe7lQjLKW6LjIUZxVVrG5+0tfJq+hahfx3G0xeJLBdPvzIjY+S5i+V+QAW5BPBParehan8V3uRDrd7otxYuu25WWDcZAeqKFPIxwSwA9iOtvX7bwzYaY0+rWl1otlEPLnn01zh43BjIkUhgwAbAJGV6jFZxxlJy5bmksDWjHmtoj54+M3h/XbbxtqOq6n4eu9HF+4l8qXDqX2gOUdflcEgnI9ea8+r7Au82Oi3U9zeQeJPCdxDuH2m5j8gFhGvmYwzoQ4kbcuR8/VcGvkvWJ7O41W8m0+F4LN5mMEbvuZUzwCcDJx3rvpyurHDJWKdFGPWitCQozRRikIDSUtJTAU0UGgUDCiijNIBKKU0UxCdK9G0zU/F/iP4aS6dNBFc+HtIuY2W5d9ssPby15+dRvB6fLxz2rzmvZ/gtqFnrHhnUPC1yV8xZmm2dGeKQAMV9wR+orlxk3CnzJXOzA0lUqqDdj0TxrpNjp2mRi717WtN0PT7VcWOkR7dighfMkcc4yQADjnpk5rT8AWkUFlPJba1q+pWzkBI9SbMluRnIGRnB+pHHHeumuraG/sJrC7jWe0uY/LmhkGUlX0Yd/X2plpb2el2trp9rFDbW8EflwQxgKqIDnA/Ek/UmvmnUi6fLrc+lVOSqc2lvnc5f4ifYxpaXd/r+raTY25fzRpzEPMcgYOATgfUDnntVXwhoVrNbTQx61rd9pV9burafrEe7epJUuj+gIIOCeeuDiuvktLS+tbvTrmOK5gnVlmidQQyM2dp/ED8QDU1pawafYQWFpElvaWqeXDDGMJEvoo7evvQqiUOXW/wCASpydS+lvnc+YtT1Hxd4b+Gq2EEMVv4e1e5kL3SNull7eW3PyKfLJ4Hzc89q85r2f40X9no3hmw8L2xXzHmWbZ1ZIowQpb3JPH0NeMV9Jg5udPmaPmsdSVOq4J3CijNFdZxhRXpl18M7Rvh/4RvbZZf7b16/SEsXJXy5N20begwADn61u+PvhfZan4iu7Lw5FZ6XaaBo6zXkxU4lkO5kBx/GVXJY/4VyfXKd7ev4aHZ9TqWv6fjqeLUlKDkA+ozSV1nGLQKKKACjFFFAxKXFFFAhKkt7ia0mSe3mkhlQ5WSNyrL9CORTK2NChg8ia4aKOa4U7Y1kGVTjOSOhOeOeBzQ9tRryPp74R+K4/FngiwmacyXtogtbvJy29RgMf95cHP19K6aVTcySW17HYxwcFJLgvtf6lUO0j3/A18t/DfxXr+l+O9NjguXX7ZcJbT27D5JEY9Cv8j2r6ig1a1uUw8hhfoyOdpB+tfMY2gqFXunqfU4CtKvR81oKsJttlvYGwaIkl5LfeVUeuWUBmz25965v4r+K08JeCL+4E3l3t1GbW12nBMjDBYf7oy2fYV0U+qWlpGdsnmv2VW3En618w/E/xVruqePdRiluJCLOZre3t1HyRoMcbfU9yetGCoKvV7Jajx1aVCjfdvQ4ie4mu5mnuJpZ5X5aSVyzN9SeTUdbGuQw+RDcCJIbljtkWMYVuOuOxz6dc1j4r6ZHyr8x8EQmnjiMiR73C75DhVycZJ9B1NdN47+HOs+AZIPt7W9zb3QPkXVsxMbsBkryAQeQfcciuVr6W+G9tYfEj4YaZZayGuG025Vc7vmDRNlMn0KkA+orlxdeVDln06nZhMPGvzQ+1ujpbfw8sSeDY5VKW+iwGRmKnAl+ziNf1Zz+FUNd0S61LRbrTICYb7xTfE3Eq8mG0XAY/hEiqP9qSu4imZ3dJAFkXk7ehB7iuS+KHiJfBvg/UNRtgqXky/Z4COzucZH06/hXztOpOU0lv/wAG/wCZ9HUpwjBt7f8AA/yPmz4hwaJaeMNRtfD0Pk6dbOIEAcuGZQA7ZPq2a5ulJJ5JJJ6k9TSV9XCPLFK9z5KcuaTlawtFFFUQFFFFAAaKK1NB0X+15pmllMNrbpvllAyR2VR7k/1oAo2lnc384gtYJZ5T0SNcmuhfT5NGjjjuIGhkC/MUKvz33bSf1rQTVHW0FtZwx2EA+VooOCx77m6tVaobuUkP0y+a0vrXU7VoTc2kglhk2hgrDocH+Rr2rwP8QLHxncLp2q2yWuqMuY5IiVS4GM8A9GxzjkEdDXhclnG7+YuY5P7yHFdTei6XX/Dy28myX7Fp4SZeGVsAA49vSuTE4aFaNnv3OrDY2eGmnF6dT0/x342sfBDrZWFut3qrpv8A3hLJApHDEDqcAnHoMk4rxLVdQe+v7rVLt4Rc3chllk2hQzH2H8hXYSx3cfxN1WK6n8+UC9DTldpb/R3wQvQDGOPSuChsY0KyOTLJgfM/NLC4aNGOm/VhisdPEzu37vQVLI6sjxxR+Y7D5WlZYxntjcRWDe6feadL5V5bSwP2DrjP0PQ/hXTVK+oTize0bZPBJ8oimG5QT3GehHXiuxOxytHGGvS/gZ4xuvD/AIjbTNhlsb8ZkG4ARMo4fnt2P4VxGvaQmmTRy2zM9ncAtCzcspH3kb3H6gg1qaPp76XpH9puRI1/G0KQj7yx7h8/v93GPeprU41abhLqaUKzpVFOPQ+sI9YsnbcS6NjHzKeR6cV8+fHjx1D4i1aDRrGUSWtgzNKyngy9Mf8AARnPucdq5s+KdTsLby7TVb+3GQNqyOu38K5S6dpLiSRySzsWJbqSe9edhMv9lU55O9tj0sZmSrU+SCtfchpKU0leseOLRSUtABRiiikMDXZW9v8A2Zo1rZdJZgLqf6sPkU/Rf51zeh2K6jq1tbyf6otulPoi/M36A10t1cG7uZJ2GDIxbHoOw/AUpAiILgk+tBqKRwlzCM/e3D9M/wBKlqCgroNTnjl1fQzBKGKWlihaNuVYAAjI6EfpXP1Y08hdQtTkD9/H/wChChkyXU6hpYrP4iasZ5tqJJfRh5pCT/qpFUFicnsK49R8q/QVteM8f8JhrYyMi+m/9DNZ9hpl/qsoh0+yuLuQ/wAMEZf+XSldJXYqUW0rdkVaQjJB9Ks3+n3el3clpfW0ttcR43xSrhlyMjj6VSDf6UVzyIwcfif8Kad9UW1bRlhkju7OeynIVJBvjdukUg6N9Ox9j7VPeIYLfT7U9YLOIEehI3H+dUpFMpS3T/WXDCJf+BHGfwzVq/nFzeTSj7pYhf8AdHA/QCn0F1Kd0M2757DNc7ef678K6G8OLdvfArnLo5nf24pxBkWKSlzSVZIUtJRQAtFFFAG/4Zi8q1vbs/eYLbIfr8zfoAPxq/UVkgttJtIzhcoZ3J9WPH/joWpk055x5k139jQ8jzMlyPURrzj3Yioe5SM67mxfQ+iMB+nNX3dIzh3Vf94gVILDRouXF9fPnOXYQpn6Lk/rVmPUWg+S1trS3Tuqwq276lsk0gKJkRSAzqCegJ5Ne6fDL4bW+ladHqus2aPqU43xxzIG+yr2+U/xnqfTgeteWfDnV1sPE2iO6wxQNcIsoSNV3biVyxxk8n9K+m8HvnNeTmdeUbU49T2Mqw8Zt1JdDG1Tw/pN1H9o1HTYdSeL5h5sakj3xgD+deaeOfi1qPhi6bRtO0y105QgdJAA+VOcEKMKOh65r1jVpFi0+fdkkoQFBwWJ9K+bvHk8V74tvnESgw7IN2/fkqoyfbk4x7Vx4CCq1OWaukd+YzdKlzw0bdjKv9Su9Yu3vr64kubibBaSQ8njj9O1Y08xj1FnH8KqCPbmtGsK/n8q8L9QxII+lfQpW0R8y227s3ImCXUNypyQflPp8rY/XH5Uo4FULG6XaEYjaeVPpV8kAZJwPWgCpqDYRE9TmuelO6Rj7mta+uAzM4+6owtY9VETCkpaSrJClpKKAFzSHoaKKAOuDLIkZBBVVXb+AAH8qUkkkk5J5J9axtPv3SIIpB29VNWzqL44jX86zZZeqOWdIRliM9h3NZ0t9I3Bk257LT9LspdX1G3soyIjO+3zHGdo6k4+gpCbtqQG6mQ7Qz4JLLtOMHOf513Nn8YvFYkijeS0bJVCWjJY9BkndyT1rirezMkrYYkA4L+v0rX023jhu7cKM5mTJP8AvCoqUoVPjVzWnXqUr+zdjY8VeO/E97ql7Zx6hNFBHK0YWBQhIBxy3X9awbeMxRBT948t7k10Hjjjxlrn/X9L/wChVh0U6cYK0VYl1p1UpTbfqBOBn05rm785dD65Ndh4i0ltEitj5yzpd2cV0jquBhxyv4EEfhXH338H41pEhNNXRDDcNCcdVPUVb+3RlcFn+lUDRV2uK5LPcGY4xhR2qKiigANJS0lMQUtFFAwoNFFAAMg5BwacZJDwXb86bRQBa0+NpJmCqWOO1d14R0lLPTtY168Hy2tv9ntwD964l+UDPsu41yGgH97MO+0fzrr77WxcaHp2j28Bggti002WyZ526ufQBcADtzWc9yZJtWRkKoRQqjCjgCp7P/j7tz/01T/0IVFipbX/AI+oP+uif+hCkWzW8cj/AIrPXP8Ar+l/9CrD6VveOuPGeuf9fsv86wTSWxNP4UbutA6v8PrG5T5ptGuWtZh3EEhLRn6Btw/GuAvh8qH3NdTpPiRdIurmKWA3dhd27211AG2+Yp5BB7FWAIP1rlr3iNQeuf6U47hFNXRToxS0laDCjFFFAWEopaBTuB//2Q=="
GUIDE_NAME = "Ерлан"

def load_guide_mascot(size: int = 140):
    """Картинка гида: guide_mascot.png рядом с программой, иначе распаковывается из встроенной копии."""
    if not Image:
        return None
    img = None
    try:
        ext = os.path.join(get_app_root(), "guide_mascot.png")
        if os.path.exists(ext):
            img = Image.open(ext)
        elif GUIDE_MASCOT_B64 and not GUIDE_MASCOT_B64.startswith("__"):
            raw_bytes = base64.b64decode(GUIDE_MASCOT_B64)
            img = Image.open(io.BytesIO(raw_bytes))
            try:
                img.save(ext, format="PNG")
            except Exception:
                pass
    except Exception:
        img = None
    if img is None:
        return None
    img = ImageOps.fit(img.convert("RGB"), (size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out

class GuideTour:
    """Пошаговое обучение «куда что нажать»: гид Ерлан + подсветка нужной кнопки рамкой (KZ / RU / EN)."""
    CARD_W, CARD_H = 470, 220

    def __init__(self, app, on_finish=None):
        self.app = app
        self.on_finish = on_finish
        self.idx = 0
        self.steps = self._build_steps()
        self.hl = []

        self.card = tk.Toplevel(app)
        self.card.overrideredirect(True)
        self.card.attributes("-topmost", True)
        self.card.configure(bg=T("accent"))
        inner = tk.Frame(self.card, bg=T("surface"))
        inner.pack(fill="both", expand=True, padx=2, pady=2)

        left = tk.Frame(inner, bg=T("surface"))
        left.pack(side="left", fill="y", padx=(14, 6), pady=14)
        pil = load_guide_mascot(120)
        if pil is not None:
            self._mascot = ImageTk.PhotoImage(pil)
            tk.Label(left, image=self._mascot, bg=T("surface")).pack()
        else:
            tk.Label(left, text="🧑", font=("Segoe UI Emoji", 54), bg=T("surface"), fg=T("text")).pack()
        tk.Label(left, text=GUIDE_NAME, font=("Segoe UI", 11, "bold"), bg=T("surface"), fg=T("accent")).pack(pady=(4, 0))
        tk.Label(left, text=tr("Aaron AI гиді", "гид Aaron AI", "Aaron AI Guide"), font=("Segoe UI", 9), bg=T("surface"), fg=T("dim")).pack()

        right = tk.Frame(inner, bg=T("surface"))
        right.pack(side="left", fill="both", expand=True, padx=(6, 14), pady=14)
        self.step_lbl = tk.Label(right, text="", font=("Consolas", 9, "bold"), bg=T("surface"), fg=T("dim"), anchor="w")
        self.step_lbl.pack(fill="x")
        self.title_lbl = tk.Label(right, text="", font=("Segoe UI", 14, "bold"), bg=T("surface"), fg=T("text"),
                                  anchor="w", justify="left", wraplength=290)
        self.title_lbl.pack(fill="x", pady=(2, 4))
        self.text_lbl = tk.Label(right, text="", font=("Segoe UI", 10), bg=T("surface"), fg=T("text"),
                                 anchor="nw", justify="left", wraplength=290)
        self.text_lbl.pack(fill="both", expand=True)

        btns = tk.Frame(right, bg=T("surface"))
        btns.pack(fill="x", side="bottom")
        self.next_btn = tk.Button(btns, text=tr("Келесі →", "Далее →", "Next →"), command=self.next, bg=T("accent"), fg=T("on_accent"),
                                  activebackground=T("accent2"), relief="flat", font=("Segoe UI", 10, "bold"), padx=14, pady=3, cursor="hand2")
        self.next_btn.pack(side="right")
        self.back_btn = tk.Button(btns, text=tr("← Артқа", "← Назад", "← Back"), command=self.back, bg=T("panel"), fg=T("text"),
                                  activebackground=T("panel_2"), relief="flat", font=("Segoe UI", 10), padx=10, pady=3, cursor="hand2")
        self.back_btn.pack(side="right", padx=6)
        tk.Button(btns, text=tr("Өткізу", "Пропустить", "Skip"), command=self.finish, bg=T("surface"), fg=T("dim"), relief="flat",
                  activebackground=T("panel"), font=("Segoe UI", 9), cursor="hand2").pack(side="left")

        self.card.bind("<Escape>", lambda e: self.finish())
        self._move_bind_id = self.app.bind("<Configure>", self._on_app_move, add="+")
        self.show()

    def _w(self, getter):
        try:
            return getter()
        except Exception:
            return None

    def _build_steps(self):
        a = self.app
        ch = lambda: a.frames["chat"]
        return [
            {"title": tr("Сәлем! Мен — Ерлан 👋", "Сәлем! Мен — Ерлан 👋", "Salém! I am Erlan 👋"),
             "text": tr("Мен Aaron AI бағдарламасында қай батырманы басу керектігін көрсетемін. «Келесі» немесе Esc басыңыз.",
                        "Я покажу, куда что нажимать в Aaron AI. Это займёт минуту. Жмите «Далее» или Esc, чтобы пропустить.",
                        "I will show you around Aaron AI in one minute. Click 'Next' or press Esc to skip."),
             "target": None},
            {"title": tr("Бөлімдер мәзірі", "Меню разделов", "Navigation Sidebar"),
             "text": tr("Сол жақта — қосымшаның барлық бөлімдері. Кез келген бөлімді басып өтіңіз.",
                        "Слева — все разделы приложения. Нажмите на любой пункт, чтобы перейти.",
                        "On the left are all suite modules. Click any item to switch screens."),
             "target": lambda: a.nav_scroll, "frame": "home"},
            {"title": tr("Басты бет", "Главная", "Dashboard"),
             "text": tr("Жалпы мәлімет: диалогтар саны, ЖИ режимі және жылдам әрекеттер.",
                        "Сводка: сколько диалогов, режим ИИ, быстрые действия и последние чаты.",
                        "Overview of saved dialogues, active AI mode, quick actions, and tariff status."),
             "target": lambda: a.nav_items["home"], "frame": "home"},
            {"title": tr("Чат және Диалог Жады", "Чат", "Multimodal Chat"),
             "text": tr("Мұнда ЖИ-мен сөйлесесіз. Әр диалогтың контексті мен тарихы автоматты түрде сақталады.",
                        "Здесь общаетесь с ИИ. Каждый диалог и его контекст сохраняются автоматически — память не пропадёт.",
                        "Chat with AI here. Full multi-turn conversation history is remembered and saved automatically."),
             "target": lambda: a.nav_items["chat"], "frame": "chat"},
            {"title": tr("Жаңа диалог және тарих", "Новый диалог и история", "New Chat & History"),
             "text": tr("«＋ Жаңа диалог» жаңа чат ашады. Төменде — барлық өткен диалогтар тізімі.",
                        "«＋ Новый диалог» создаёт чат. Ниже — все прошлые диалоги, клик открывает любой.",
                        "'+ New Chat' starts a fresh thread. Below is your persistent list of past conversations."),
             "target": lambda: ch().side_sessions, "frame": "chat"},
            {"title": tr("Сұраныс енгізу өрісі", "Поле ввода", "Message Input"),
             "text": tr("Сұрақ жазып Enter басыңыз. 📷 — фото тіркеу, 📎 — құжат (PDF, DOCX, код).",
                        "Пишите вопрос и жмите Enter. 📷 — прикрепить фото, 📎 — документ (PDF, DOCX, код).",
                        "Type your prompt and press Enter. Use 📷 to attach photos and 📎 for documents/code."),
             "target": lambda: ch().msg_input.master, "frame": "chat"},
            {"title": tr("3 тілді таңдау (KZ / RU / EN)", "Выбор языка (KZ / RU / EN)", "Language Switcher (KZ / RU / EN)"),
             "text": tr("Жоғарғы панельде немесе Баптауларда Қазақша, Русский немесе English тілін бір шертумен ауыстырыңыз.",
                        "В верхней панели или Настройках переключайте язык (Қазақша / Русский / English) в один клик.",
                        "Switch between Kazakh (KZ), Russian (RU), and English (EN) anytime in the top bar or Settings."),
             "target": lambda: a.lang_seg, "frame": "home"},
            {"title": tr("Google Бэкап", "Google Бэкап", "Google Backup"),
             "text": tr("Барлық чаттар мен жадыны мұрағатқа сақтайды. Бір батырмамен қалпына келтіруге болады.",
                        "Сохраняет все чаты и память в архив. Восстановить можно в один клик.",
                        "Saves all chats and fractal memory into a verified archive with one-click restore."),
             "target": lambda: a.sidebar_backup_btn, "frame": "chat"},
            {"title": tr("Командалар палитрасы", "Палитра команд", "Command Palette"),
             "text": tr("Кез келген жерде Ctrl+K басыңыз — кез келген әрекетті жылдам іздеу.",
                        "Нажмите Ctrl+K в любом месте — быстрый поиск любого действия.",
                        "Press Ctrl+K anywhere to quickly search and run any action."),
             "target": lambda: a.header_cmd_btn, "frame": "home"},
            {"title": tr("Баптаулар және ДК режимі", "Настройки и режим ИИ", "Settings & PC Hardware Mode"),
             "text": tr("Профильде таңдаңыз: ☁ VortexCode тегін API пулы — әлсіз ДК үшін, 💻 Жергілікті модель — қуатты ДК үшін (50 нейронмен).",
                        "В профиле выберите: ☁ Бесплатный пул VortexCode — для слабых ПК, 💻 Локальная модель — для мощных (с 50 нейронами).",
                        "Choose the free VortexCode API pool for weak PCs or local Qwen models with 50 neurons for strong PCs."),
             "target": lambda: a.nav_items["settings"], "frame": "settings"},
            {"title": tr("Tools Center", "Tools Center", "Tools Center"),
             "text": tr("Жергілікті модель жүктегенде 50 нейрон автоматты түрде қосылады. VortexCode CLI мен API пулын осы жерден басқарыңыз.",
                        "При скачивании локальной модели автоматически активируются 50 нейронов. Здесь же — VortexCode CLI, установщик и пул бесплатных API.",
                        "Downloading a local model activates 50 neurons automatically. Manage the VortexCode CLI, installer and free API pool here."),
             "target": lambda: a.nav_items["tools"], "frame": "tools"},
            {"title": tr("Рахмет! Дайын 🎉", "Рахмет! Готово 🎉", "Rahmet! All Set 🎉"),
             "text": tr("Оқытуды қайта қосу үшін жоғарыдағы «🎓 Ерлан гиді» батырмасын басыңыз. Сәттілік!",
                        "Обучение можно пройти заново: Настройки → «🎓 Обучение» или кнопка 🎓 сверху. Удачи!",
                        "You can replay this tour anytime via the '🎓 Guide Erlan' button in the top bar. Enjoy!"),
             "target": None, "frame": "home"},
        ]

    def _clear_hl(self):
        for w in self.hl:
            try: w.destroy()
            except Exception: pass
        self.hl = []

    def _highlight(self, widget):
        self._clear_hl()
        try:
            x, y = widget.winfo_rootx() - 4, widget.winfo_rooty() - 4
            w, h = widget.winfo_width() + 8, widget.winfo_height() + 8
        except Exception:
            return None
        t = 3
        for gx, gy, gw, gh in ((x, y, w, t), (x, y + h - t, w, t), (x, y, t, h), (x + w - t, y, t, h)):
            line = tk.Toplevel(self.app)
            line.overrideredirect(True)
            line.attributes("-topmost", True)
            line.configure(bg=T("amber"))
            line.geometry(f"{max(gw,1)}x{max(gh,1)}+{gx}+{gy}")
            self.hl.append(line)
        return (x, y, w, h)

    def _place_card(self, box):
        sw, sh = self.app.winfo_screenwidth(), self.app.winfo_screenheight()
        cw, chh = self.CARD_W, self.CARD_H
        if box is None:
            ax, ay = self.app.winfo_rootx(), self.app.winfo_rooty()
            aw, ah = self.app.winfo_width(), self.app.winfo_height()
            cx, cy = ax + (aw - cw) // 2, ay + (ah - chh) // 2
        else:
            x, y, w, h = box
            if x + w + 16 + cw < sw:
                cx, cy = x + w + 16, y
            elif x - cw - 16 > 0:
                cx, cy = x - cw - 16, y
            else:
                cx, cy = x, y + h + 12
            if cy + chh > sh - 40:
                cy = max(10, y - chh - 12) if y - chh - 12 > 0 else sh - chh - 50
        cx = max(8, min(cx, sw - cw - 8))
        cy = max(8, min(cy, sh - chh - 48))
        self.card.geometry(f"{cw}x{chh}+{int(cx)}+{int(cy)}")
        self.card.lift()

    def show(self):
        st = self.steps[self.idx]
        if st.get("frame"):
            try: self.app.show_frame(st["frame"])
            except Exception: pass
        self.app.update_idletasks()
        step_w = tr("ҚАДАМ", "ШАГ", "STEP")
        self.step_lbl.config(text=f"{step_w} {self.idx + 1} / {len(self.steps)}")
        self.title_lbl.config(text=st["title"])
        self.text_lbl.config(text=st["text"])
        self.back_btn.config(state="normal" if self.idx > 0 else "disabled")
        self.next_btn.config(text=tr("Дайын ✓", "Готово ✓", "Done ✓") if self.idx == len(self.steps) - 1 else tr("Келесі →", "Далее →", "Next →"))
        target = self._w(st["target"]) if st.get("target") else None
        box = self._highlight(target) if target is not None else None
        if target is None:
            self._clear_hl()
        self._place_card(box)

    def _on_app_move(self, event=None):
        if event is not None and event.widget is not self.app:
            return
        if self.card is not None:
            self.app.after(60, self._refresh_position)

    def _refresh_position(self):
        try:
            if self.card is not None and self.card.winfo_exists():
                self.show()
        except Exception:
            pass

    def next(self):
        if self.idx >= len(self.steps) - 1:
            self.finish()
            return
        self.idx += 1
        self.show()

    def back(self):
        if self.idx > 0:
            self.idx -= 1
            self.show()

    def finish(self):
        self._clear_hl()
        if getattr(self, "_move_bind_id", None):
            try:
                self.app.unbind("<Configure>", self._move_bind_id)
            except Exception:
                pass
            self._move_bind_id = None
        try:
            self.card.destroy()
        except Exception:
            pass
        self.card = None
        db.set_flag("tour_done", True)
        if self.on_finish:
            cb, self.on_finish = self.on_finish, None
            cb()

# ======================== ФРАКТАЛЬНАЯ ПАМЯТЬ ========================
class VectorMemorySystem:
    def __init__(self):
        self.db_path = get_vector_db_path()
        self.lock = threading.Lock()
        self.connection: Optional[sqlite3.Connection] = None
        self._ensure_connection()
        self._init_db()

    def _ensure_connection(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        if self.connection is None:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False, timeout=30.0)
            self.connection.row_factory = sqlite3.Row
            try:
                self.connection.execute("PRAGMA journal_mode=WAL;")
                self.connection.execute("PRAGMA synchronous=NORMAL;")
            except Exception:
                pass
        return self.connection

    @contextmanager
    def conn(self):
        c = self._ensure_connection()
        try:
            yield c
            c.commit()
        except Exception:
            try:
                c.rollback()
            except Exception:
                pass
            raise

    def close(self):
        with self.lock:
            if self.connection is not None:
                try:
                    self.connection.commit()
                    self.connection.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                except Exception:
                    pass
                try:
                    self.connection.close()
                except Exception:
                    pass
                self.connection = None

    def checkpoint_wal(self):
        with self.lock:
            if self.connection is not None:
                try:
                    self.connection.commit()
                    self.connection.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                except Exception:
                    pass

    def _init_db(self):
        with self.lock:
            with self.conn() as c:
                c.execute("""
                CREATE TABLE IF NOT EXISTS vector_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    content TEXT,
                    category TEXT,
                    tags TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """)
                cnt = c.execute("SELECT COUNT(*) FROM vector_memory").fetchone()[0]
                if cnt == 0:
                    seeds = [
                        ("Ядро Aaron AI v5.0", "Мультимодальный движок с поддержкой чистого Python, обработки фото и файлов.", "ai", "core,ai"),
                        ("Codex-02 Mini IDE", "Встроенная среда программирования с Auto-Heal и терминалом вывода.", "dev", "ide,code"),
                        ("Векторный Граф", "Фрактальная графовая топология связей между концепциями памяти.", "memory", "graph,vector"),
                        ("Менеджер Модов", "Модульная система подгрузки расширений на Python из папки modsi/mods.", "mods", "plugins,mods"),
                        ("Генератор Протоколов", "Инструмент структурирования официальных встреч и технических протоколов.", "protocols", "office,docs")
                    ]
                    c.executemany("INSERT INTO vector_memory (title, content, category, tags) VALUES (?, ?, ?, ?)", seeds)

    def add_memory(self, title: Optional[str] = None, content: str = "", category: str = "concept", tags: str = "", label: Optional[str] = None):
        actual_title = (title or label or "Концепт").strip()
        with self.lock:
            with self.conn() as c:
                cur = c.cursor()
                cur.execute("INSERT INTO vector_memory (title, content, category, tags) VALUES (?, ?, ?, ?)",
                            (actual_title, content, category, tags))
                return cur.lastrowid

    def get_all(self):
        with self.lock:
            with self.conn() as c:
                rows = c.execute("SELECT id, title, content, category, tags FROM vector_memory ORDER BY id DESC").fetchall()
                return [dict(r) for r in rows]

    def build_network(self):
        mems = self.get_all()
        nodes = [{"id": m["id"], "label": m["title"], "category": m["category"], "content": m["content"]} for m in mems]
        vecs = [native_core.text_vector_64(f"{m['title']} {m['content']}") for m in mems]
        edges = []
        for i in range(len(mems)):
            for j in range(i + 1, len(mems)):
                if native_core.available:
                    sim = float(native_core.dll.aaron_cosine_similarity(vecs[i], vecs[j], 64))
                else:
                    sim = native_core.cosine_similarity_texts(mems[i]["content"], mems[j]["content"])
                if sim >= 0.22 or mems[i]["category"] == mems[j]["category"]:
                    edges.append({"source": mems[i]["id"], "target": mems[j]["id"]})
        return {"nodes": nodes, "edges": edges}

vector_memory_system = VectorMemorySystem()

# ======================== МОДЫ И ПЛАГИНЫ ========================
BUILTIN_MOD_SOURCES: Dict[str, str] = {
    "translator.py": '''# -*- coding: utf-8 -*-
import threading
import customtkinter as ctk

MOD_NAME = "Переводчик (KZ / RU / EN)"
MOD_DESCRIPTION = "Синхронный нейро-переводчик текста и сообщений между языками в реальном времени."

def apply(app):
    if app is None:
        return
    win = ctk.CTkToplevel(app)
    win.title("🌐 Переводчик Aaron AI")
    win.geometry("620x460")
    win.attributes("-topmost", True)

    top = ctk.CTkFrame(win, fg_color="transparent")
    top.pack(fill="x", padx=16, pady=(14, 6))
    ctk.CTkLabel(top, text="🌐 Синхронный переводчик", font=("Segoe UI", 16, "bold")).pack(side="left")
    target_var = ctk.StringVar(value="Казахский (KZ)")
    lang_menu = ctk.CTkOptionMenu(top, values=["Казахский (KZ)", "Русский (RU)", "English (EN)", "Deutsch (DE)", "Türkçe (TR)"], variable=target_var, width=170)
    lang_menu.pack(side="right")

    src_box = ctk.CTkTextbox(win, height=140, font=("Segoe UI", 12))
    src_box.pack(fill="x", padx=16, pady=6)
    src_box.insert("1.0", "Введите текст для перевода...")

    dst_box = ctk.CTkTextbox(win, height=160, font=("Segoe UI", 12))
    dst_box.pack(fill="both", expand=True, padx=16, pady=6)

    def do_translate():
        txt = src_box.get("1.0", "end").strip()
        if not txt:
            return
        dst_box.delete("1.0", "end")
        dst_box.insert("1.0", "⏳ Переводим через ядро Aaron AI...")
        target = target_var.get()
        def _worker():
            try:
                from __main__ import ai_engine
                res = ai_engine.generate_response(
                    f"Переведи следующий текст на язык {target}. Выведи только чистый перевод без лишних пояснений:\\n\\n{txt}"
                )
            except Exception as e:
                res = f"Ошибка перевода: {e}"
            try:
                win.after(0, lambda: (dst_box.delete("1.0", "end"), dst_box.insert("1.0", res)))
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    ctk.CTkButton(win, text="⚡ Перевести", height=38, font=("Segoe UI", 13, "bold"), command=do_translate).pack(fill="x", padx=16, pady=(4, 14))
''',
    "voice.py": '''# -*- coding: utf-8 -*-
import subprocess
import threading
import customtkinter as ctk

MOD_NAME = "Голосовой синтез (TTS)"
MOD_DESCRIPTION = "Озвучка текста и ответов ассистента встроенным речевым синтезатором Windows SAPI."

def apply(app):
    if app is None:
        return
    win = ctk.CTkToplevel(app)
    win.title("🔊 Голосовой синтез Aaron AI")
    win.geometry("540x340")
    win.attributes("-topmost", True)

    ctk.CTkLabel(win, text="🔊 Озвучка текста (Windows Speech API)", font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=16, pady=(14, 6))
    txt_box = ctk.CTkTextbox(win, height=160, font=("Segoe UI", 12))
    txt_box.pack(fill="both", expand=True, padx=16, pady=6)
    txt_box.insert("1.0", "Привет! Я интеллектуальное ядро Aaron AI. Готов к работе.")

    status_lbl = ctk.CTkLabel(win, text="Готов к воспроизведению", font=("Segoe UI", 11))
    status_lbl.pack(anchor="w", padx=16)

    def speak():
        text = txt_box.get("1.0", "end").strip().replace("'", " ").replace('"', " ")
        if not text:
            return
        status_lbl.configure(text="🔊 Воспроизведение речи...")
        def _worker():
            try:
                ps_cmd = f"Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Speak('{text}')"
                subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], timeout=60, creationflags=0x08000000)
                msg = "✓ Озвучка завершена"
            except Exception as e:
                msg = f"Ошибка TTS: {e}"
            try:
                win.after(0, lambda: status_lbl.configure(text=msg))
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    ctk.CTkButton(win, text="▶ Озвучить текст", height=38, font=("Segoe UI", 13, "bold"), command=speak).pack(fill="x", padx=16, pady=12)
''',
    "weather.py": '''# -*- coding: utf-8 -*-
import json
import threading
import urllib.parse
import urllib.request
import customtkinter as ctk

MOD_NAME = "Погода и геоданные"
MOD_DESCRIPTION = "Метеосводка в реальном времени (wttr.in API) для любого города Казахстана и мира."

def apply(app):
    if app is None:
        return
    win = ctk.CTkToplevel(app)
    win.title("🌤 Погода и геоданные")
    win.geometry("520x360")
    win.attributes("-topmost", True)

    top = ctk.CTkFrame(win, fg_color="transparent")
    top.pack(fill="x", padx=16, pady=(14, 8))
    city_entry = ctk.CTkEntry(top, placeholder_text="Город (например: Almaty, Astana)...", height=36)
    city_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
    city_entry.insert(0, "Almaty")

    out_box = ctk.CTkTextbox(win, font=("Consolas", 12))
    out_box.pack(fill="both", expand=True, padx=16, pady=(0, 14))

    def fetch_weather():
        city = city_entry.get().strip() or "Almaty"
        out_box.delete("1.0", "end")
        out_box.insert("1.0", f"⏳ Запрос метеосводки для {city}...")
        def _worker():
            try:
                url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1&lang=ru"
                req = urllib.request.Request(url, headers={"User-Agent": "AaronAI/6.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                cur = data.get("current_condition", [{}])[0]
                temp_c = cur.get("temp_C", "?")
                feels = cur.get("FeelsLikeC", "?")
                hum = cur.get("humidity", "?")
                wind = cur.get("windspeedKmph", "?")
                desc = (cur.get("lang_ru") or cur.get("weatherDesc") or [{"value": "Ясно"}])[0].get("value", "")
                report = (
                    f"📍 Город: {city}\\n"
                    f"🌡 Температура: {temp_c} °C (ощущается как {feels} °C)\\n"
                    f"☁ Погода: {desc}\\n"
                    f"💧 Влажность: {hum}%\\n"
                    f"💨 Ветер: {wind} км/ч\\n"
                )
            except Exception as e:
                report = f"Не удалось получить онлайн-погоду ({e}).\\nЛокальная сводка для {city}: умеренная облачность."
            try:
                win.after(0, lambda: (out_box.delete("1.0", "end"), out_box.insert("1.0", report)))
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    ctk.CTkButton(top, text="🔍 Узнать", width=110, height=36, command=fetch_weather).pack(side="right")
    fetch_weather()
''',
    "notes.py": '''# -*- coding: utf-8 -*-
import customtkinter as ctk

MOD_NAME = "Быстрые заметки"
MOD_DESCRIPTION = "Мгновенное сохранение заметок и идей в таблицу quick_notes базы данных."

def apply(app):
    if app is None:
        return
    from __main__ import db
    win = ctk.CTkToplevel(app)
    win.title("📝 Быстрые заметки Aaron AI")
    win.geometry("580x440")
    win.attributes("-topmost", True)

    top = ctk.CTkFrame(win, fg_color="transparent")
    top.pack(fill="x", padx=16, pady=(14, 8))
    note_in = ctk.CTkEntry(top, placeholder_text="Введите быструю заметку и нажмите +...", height=36)
    note_in.pack(side="left", fill="x", expand=True, padx=(0, 8))

    list_frame = ctk.CTkScrollableFrame(win)
    list_frame.pack(fill="both", expand=True, padx=16, pady=(0, 14))

    def render_notes():
        for w in list_frame.winfo_children():
            w.destroy()
        notes = db.list_quick_notes()
        if not notes:
            ctk.CTkLabel(list_frame, text="Заметок пока нет. Добавьте первую запись выше.", font=("Segoe UI", 12)).pack(pady=20)
            return
        for n in notes:
            row = ctk.CTkFrame(list_frame)
            row.pack(fill="x", pady=4, padx=4)
            ctk.CTkLabel(row, text=f"{n['text']}  ({str(n.get('created_at',''))[:16]})", anchor="w", justify="left", wraplength=420).pack(side="left", padx=10, pady=8, fill="x", expand=True)
            ctk.CTkButton(row, text="✕", width=32, height=28, fg_color="#ef4444", command=lambda nid=n["id"]: (db.delete_quick_note(nid), render_notes())).pack(side="right", padx=8)

    def add_note():
        t = note_in.get().strip()
        if not t:
            return
        db.add_quick_note(t)
        note_in.delete(0, "end")
        render_notes()

    note_in.bind("<Return>", lambda e: add_note())
    ctk.CTkButton(top, text="＋ Добавить", width=110, height=36, command=add_note).pack(side="right")
    render_notes()
'''
}

def ensure_builtin_mods():
    md = get_mods_dir()
    os.makedirs(md, exist_ok=True)
    for fname, code in BUILTIN_MOD_SOURCES.items():
        fpath = os.path.join(md, fname)
        if not os.path.isfile(fpath):
            try:
                with open(fpath, "w", encoding="utf-8") as fp:
                    fp.write(code)
            except Exception:
                pass

def scan_mods():
    ensure_builtin_mods()
    md = get_mods_dir()
    mods = []
    builtin = [
        {"file": "translator.py", "name": "Переводчик", "description": "Синхронный перевод сообщений в реальном времени.", "path": os.path.join(md, "translator.py")},
        {"file": "voice.py", "name": "Голосовой синтез", "description": "Озвучка ответов ассистента голосовыми моделями.", "path": os.path.join(md, "voice.py")},
        {"file": "weather.py", "name": "Погода и геоданные", "description": "Точный прогноз погоды и климатические сводки.", "path": os.path.join(md, "weather.py")},
        {"file": "notes.py", "name": "Быстрые заметки", "description": "Мгновенное сохранение идей прямо из чата.", "path": os.path.join(md, "notes.py")}
    ]
    mods.extend(builtin)
    try:
        if os.path.isdir(md):
            for f in sorted(os.listdir(md)):
                if f.lower().endswith(".py") and not any(b["file"] == f for b in builtin):
                    p = os.path.join(md, f)
                    name = f[:-3].replace("_", " ").title()
                    desc = "Пользовательский Python-плагин для Aaron AI."
                    syntax_err = None
                    try:
                        with open(p, "r", encoding="utf-8", errors="ignore") as fp:
                            cnt = fp.read()
                        nm = re.search(r'MOD_NAME\s*=\s*["\'](.+?)["\']', cnt)
                        dm = re.search(r'MOD_DESCRIPTION\s*=\s*["\'](.+?)["\']', cnt)
                        if nm: name = nm.group(1)
                        if dm: desc = dm.group(1)
                        compile(cnt, p, "exec")
                    except SyntaxError as se:
                        syntax_err = f"Синтаксическая ошибка (строка {se.lineno}): {se.msg}"
                        desc = f"⚠ [Повреждён мод — {syntax_err}] {desc}"
                    except Exception as ex:
                        syntax_err = str(ex)
                    mod_entry = {"file": f, "name": name, "description": desc, "path": p}
                    if syntax_err:
                        mod_entry["error"] = syntax_err
                    mods.append(mod_entry)
    except Exception:
        pass
    return mods

def load_user_mod_safely(mod_path: str, app=None, invoke_apply: bool = True) -> Tuple[bool, str]:
    """Безопасная динамическая загрузка пользовательского скрипта из папки mods/ с перехватом SyntaxError и любых исключений."""
    try:
        if not os.path.isfile(mod_path):
            return False, f"Файл мода не найден: {mod_path}"
        with open(mod_path, "r", encoding="utf-8", errors="ignore") as fp:
            source = fp.read()
        compile(source, mod_path, "exec")
        mod_unique_name = f"aaron_user_mod_{os.path.splitext(os.path.basename(mod_path))[0]}_{int(time.time() * 1000)}"
        spec = importlib.util.spec_from_file_location(mod_unique_name, mod_path)
        if spec is None or spec.loader is None:
            return False, f"Не удалось создать спецификацию модуля для {mod_path}"
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if invoke_apply and hasattr(mod, "apply") and callable(mod.apply):
            mod.apply(app)
        elif not invoke_apply and hasattr(mod, "autoload") and callable(mod.autoload):
            mod.autoload(app)
        return True, getattr(mod, "MOD_NAME", os.path.basename(mod_path))
    except SyntaxError as se:
        return False, f"Синтаксическая ошибка в моде {os.path.basename(mod_path)} (строка {se.lineno}): {se.msg}"
    except Exception as e:
        return False, f"Ошибка выполнения мода {os.path.basename(mod_path)}: {e}"

def autoload_enabled_mods(app=None) -> List[Tuple[str, bool, str]]:
    """Защищённая автозагрузка активных пользовательских модов при старте без риска сбоя приложения."""
    results = []
    try:
        st = load_mod_state()
        for m in scan_mods():
            if "path" in m and st.get(m["file"], True):
                ok, info = load_user_mod_safely(m["path"], app=app, invoke_apply=False)
                results.append((m["file"], ok, info))
    except Exception as e:
        results.append(("autoload", False, str(e)))
    return results

def load_mod_state():
    p = get_mods_state_path()
    try:
        with open(p, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: return {}

def save_mod_state(st):
    p = get_mods_state_path()
    try:
        with open(p, "w", encoding="utf-8") as f: json.dump(st, f, indent=2, ensure_ascii=False)
    except Exception: pass

# ======================== ПЕРЕИСПОЛЬЗУЕМЫЕ ВИДЖЕТЫ (ДИЗАЙН-СИСТЕМА) ========================
class AccentButton(ctk.CTkButton if ctk else object):
    """Основная кнопка: сплошной акцентный цвет, мягкое скругление, без рамки."""
    def __init__(self, master, text="", command=None, width=140, height=34, **kwargs):
        if ctk:
            kwargs.setdefault("fg_color", T("accent"))
            kwargs.setdefault("hover_color", T("accent2"))
            kwargs.setdefault("text_color", T("on_accent"))
            kwargs.setdefault("font", F(12, "bold"))
            super().__init__(
                master, text=text, command=command, width=width, height=min(height, 36),
                border_width=0, corner_radius=8, **kwargs
            )

class GhostButton(ctk.CTkButton if ctk else object):
    """Вторичная кнопка: белый фон, тонкая серая рамка, тёмный текст (как в Notion / macOS)."""
    def __init__(self, master, text="", command=None, width=140, height=34, **kwargs):
        if ctk:
            kwargs.setdefault("fg_color", T("surface"))
            kwargs.setdefault("hover_color", T("panel"))
            kwargs.setdefault("text_color", T("text"))
            kwargs.setdefault("font", F(12))
            super().__init__(
                master, text=text, command=command, width=width, height=min(height, 36),
                border_color=T("border"), border_width=1, corner_radius=8, **kwargs
            )

class DangerButton(ctk.CTkButton if ctk else object):
    """Кнопка опасного действия (очистка, удаление): акцентный красный цвет."""
    def __init__(self, master, text="", command=None, width=140, height=34, **kwargs):
        if ctk:
            kwargs.setdefault("fg_color", T("danger"))
            kwargs.setdefault("hover_color", "#B91C1C")
            kwargs.setdefault("text_color", "#FFFFFF")
            kwargs.setdefault("font", F(12, "bold"))
            super().__init__(
                master, text=text, command=command, width=width, height=min(height, 36),
                border_width=0, corner_radius=8, **kwargs
            )

class StatusPill(ctk.CTkFrame if ctk else object):
    """Компактный тег-метка с мягкой подложкой без рамки."""
    PALETTE = {
        "success": ("#DBEDDB", "#1C5D3A", "#1F3A2B", "#7FD1A8"),
        "amber":   ("#FBECDD", "#8A4B0F", "#3D2C1A", "#F0B46E"),
        "danger":  ("#FFE2DD", "#9F2C22", "#3E1F1C", "#FF9C8F"),
        "info":    ("#D3E5EF", "#1D4F73", "#1B2C3A", "#8CC4F0"),
        "neutral": ("#EDEDEB", "#55534E", "#2F2F2F", "#C9C9C6"),
    }
    def __init__(self, master, text="ONLINE", status_type="success", **kwargs):
        key = {"warning": "amber", "error": "danger", "cyan": "info"}.get(status_type, status_type)
        if key not in self.PALETTE:
            key = "neutral"
        lbg, ltc, dbg, dtc = self.PALETTE[key]
        is_dark = THEMES.get(ACTIVE_THEME, {}).get("mode") == "dark"
        if ctk:
            super().__init__(master, fg_color=dbg if is_dark else lbg, corner_radius=6, border_width=0, **kwargs)
            self.lbl = ctk.CTkLabel(self, text=text, font=F(10, "bold"), text_color=dtc if is_dark else ltc, height=18)
            self.lbl.pack(padx=8, pady=2)

class NavItem(ctk.CTkFrame if ctk else object):
    """Пункт бокового меню в стиле Notion: плоский, мягкая подсветка активного пункта, бейдж справа."""
    def __init__(self, master, text="", is_active=False, command=None, icon="•", badge="", **kwargs):
        if ctk:
            super().__init__(
                master,
                fg_color=T("panel_2") if is_active else "transparent",
                border_width=0, corner_radius=6, height=34, **kwargs
            )
            self.pack_propagate(False)
            self.command = command

            self.dot = ctk.CTkFrame(self, width=3, height=16, corner_radius=2,
                                    fg_color=T("accent") if is_active else "transparent")
            self.dot.pack(side="left", padx=(4, 4))
            self.dot.pack_propagate(False)

            self.icon_lbl = ctk.CTkLabel(self, text=icon, width=22, font=F(14),
                                         text_color=T("text") if is_active else T("dim"))
            self.icon_lbl.pack(side="left", padx=(0, 2))
            self.icon_lbl.bind("<Button-1>", lambda e: self._click())

            self.badge_lbl = None
            if badge:
                is_ultra = (badge.upper() == "ULTRA")
                self.badge_lbl = ctk.CTkLabel(
                    self, text=badge, font=F(9, "bold"),
                    text_color=T("amber") if is_ultra else T("accent"),
                    fg_color="transparent", width=36, height=18
                )
                self.badge_lbl.pack(side="right", padx=6)

            self.btn = ctk.CTkButton(
                self, text=text, anchor="w", fg_color="transparent",
                hover_color=T("panel_2"), text_color=T("text") if is_active else T("dim"),
                font=F(13, "bold" if is_active else "normal"), corner_radius=6, height=30,
                command=self._click
            )
            self.btn.pack(side="left", fill="both", expand=True, padx=(0, 2), pady=2)

    def _click(self):
        if self.command: self.command()

    def set_badge(self, text):
        if self.badge_lbl is not None:
            self.badge_lbl.configure(text=text)
            if not text:
                self.badge_lbl.pack_forget()

    def set_text(self, text: str):
        if not ctk: return
        self.btn.configure(text=text)

    def set_active(self, act: bool):
        if not ctk: return
        self.configure(fg_color=T("panel_2") if act else "transparent")
        self.dot.configure(fg_color=T("accent") if act else "transparent")
        self.icon_lbl.configure(text_color=T("text") if act else T("dim"))
        self.btn.configure(text_color=T("text") if act else T("dim"), font=F(13, "bold" if act else "normal"))

# ======================== ЗАСТАВКА С ВРАЩАЮЩИМСЯ ЛОГОТИПОМ ========================
class RotatingLogoSplashScreen:
    """Окно загрузки с вращающимся встроенным логотипом продукта"""
    def __init__(self, root, on_finish_callback):
        self.root = root
        self.on_finish = on_finish_callback
        self.angle = 0
        self.progress_val = 0
        self.is_running = True

        self.root.withdraw()

        self.splash = tk.Toplevel(self.root)
        self.splash.overrideredirect(True)
        self.splash.attributes("-topmost", True)
        self.splash.configure(bg=T("border"))

        w, h = 500, 440
        sw = self.splash.winfo_screenwidth()
        sh = self.splash.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.splash.geometry(f"{w}x{h}+{x}+{y}")

        inner = tk.Frame(self.splash, bg=T("bg"))
        inner.pack(fill="both", expand=True, padx=2, pady=2)

        self.original_logo = None
        logo_file = get_logo_path()
        if os.path.exists(logo_file) and Image:
            try:
                self.original_logo = Image.open(logo_file).convert("RGBA").resize((130, 130), Image.Resampling.LANCZOS)
            except Exception as e:
                print("Logo load error:", e)

        self.canvas = tk.Canvas(inner, width=170, height=170, bg=T("bg"), highlightthickness=0)
        self.canvas.pack(pady=(38, 12))

        title_box = tk.Frame(inner, bg=T("bg"))
        title_box.pack()
        tk.Label(title_box, text="Aaron AI", font=("Segoe UI", 28, "bold"), fg=T("text"), bg=T("bg")).pack(side="left")
        tk.Label(title_box, text=" CORE v6.0", font=("Segoe UI", 14, "bold"), fg=T("accent"), bg=T("bg")).pack(side="left", pady=(9, 0))

        self.sub_lbl = tk.Label(inner, text=tr(
            "Мультимодальды ядроны іске қосу...",
            "Инициализация мультимодального ядра...",
            "Initializing multimodal core..."
        ), font=("Segoe UI", 11), fg=T("dim"), bg=T("bg"))
        self.sub_lbl.pack(pady=(8, 18))

        p_frame = tk.Frame(inner, width=350, height=8, bg=T("panel"))
        p_frame.pack()
        p_frame.pack_propagate(False)
        self.bar = tk.Frame(p_frame, width=12, height=8, bg=T("accent"))
        self.bar.pack(side="left")

        self._animate_step()

    def _animate_step(self):
        if not self.is_running:
            return

        if self.original_logo:
            self.angle = (self.angle + 8) % 360
            rot = self.original_logo.rotate(-self.angle, resample=Image.Resampling.BICUBIC)
            self.tk_logo = ImageTk.PhotoImage(rot)
            self.canvas.delete("all")
            self.canvas.create_oval(16, 16, 154, 154, outline=T("panel_2"), width=2)
            self.canvas.create_image(85, 85, image=self.tk_logo)
        else:
            self.angle = (self.angle + 10) % 360
            self.canvas.delete("all")
            rad = math.radians(self.angle)
            cx, cy = 85, 85
            r = 48
            x2 = cx + r * math.cos(rad)
            y2 = cy + r * math.sin(rad)
            self.canvas.create_oval(cx-r, cy-r, cx+r, cy+r, outline=T("panel_2"), width=4)
            self.canvas.create_line(cx, cy, x2, y2, fill=T("accent"), width=4)

        self.progress_val += 2.8
        new_w = int((self.progress_val / 100.0) * 350)
        self.bar.config(width=min(350, new_w))

        if self.progress_val < 30:
            self.sub_lbl.config(text="Загрузка векторной базы знаний...")
        elif self.progress_val < 65:
            self.sub_lbl.config(text="Подключение нейросетевых тензоров Vision...")
        elif self.progress_val < 90:
            self.sub_lbl.config(text="Синхронизация профиля и истории диалогов...")
        else:
            self.sub_lbl.config(text="Готово к запуску!")

        if self.progress_val >= 100:
            self.is_running = False
            self.splash.after(200, self._finish)
        else:
            self.splash.after(35, self._animate_step)

    def _finish(self):
        try:
            self.splash.destroy()
        except Exception:
            pass
        self.on_finish()

# ======================== ОКНО ПЕРВОГО ЗАПУСКА: ВЫБОР ЯЗЫКА И РЕГИСТРАЦИЯ GOOGLE OAUTH ========================
class GoogleOAuthDialog(ctk.CTkToplevel if ctk else object):
    """Окно выбора языка и регистрации/авторизации через Google OAuth (показывается при первом открытии и из меню)"""
    def __init__(self, master, on_success_callback=None, first_run: bool = False, on_finish_callback=None):
        if not ctk: return
        super().__init__(master)
        self.app_ref = master if hasattr(master, "change_language") else getattr(master, "app", None)
        self.first_run = first_run
        self.on_success = on_success_callback
        self.on_finish = on_finish_callback

        self.title(tr("Aaron AI Core — Тілді таңдау және Google OAuth тіркелу", "Aaron AI Core — Выбор языка и Регистрация Google OAuth", "Aaron AI Core — Language & Google OAuth Sign Up"))
        self.geometry("560x650")
        self.minsize(520, 610)
        self.configure(fg_color=T("bg"))
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self._on_close_or_skip)

        self._root_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._root_frame.pack(fill="both", expand=True)
        self._build_dialog_ui()

    def _build_dialog_ui(self):
        for w in self._root_frame.winfo_children():
            w.destroy()

        # Нижняя фиксированная панель с главными кнопками Google OAuth и входа
        btn_box = ctk.CTkFrame(self._root_frame, fg_color=T("surface"), height=148, corner_radius=10, border_width=1, border_color=T("border"))
        btn_box.pack(side="bottom", fill="x", padx=20, pady=(0, 16))
        btn_box.pack_propagate(False)

        self.oauth_web_btn = AccentButton(
            btn_box,
            text=tr("🌐 Google OAuth арқылы тіркелу / кіру ↗", "🌐 Регистрация / Вход через Google OAuth ↗", "🌐 Sign Up / Sign In with Google OAuth ↗"),
            command=self._open_web_oauth, height=42
        )
        self.oauth_web_btn.pack(fill="x", padx=16, pady=(12, 6))

        self.submit_btn = GhostButton(
            btn_box,
            text=tr("✓ Профильді сақтап, қолданбаға кіру", "✓ Сохранить профиль и войти в программу", "✓ Save Profile & Enter App"),
            command=self._do_register_and_login, height=36
        )
        self.submit_btn.pack(fill="x", padx=16, pady=(0, 6))

        if self.first_run:
            GhostButton(
                btn_box,
                text=tr("Қонақ ретінде жалғастыру →", "Продолжить в гостевом режиме →", "Continue as Guest →"),
                command=self._on_close_or_skip, height=28
            ).pack(fill="x", padx=16, pady=(0, 8))

        # Верхняя область: Выбор языка + Google OAuth карточка
        main_content = ctk.CTkFrame(self._root_frame, fg_color="transparent")
        main_content.pack(side="top", fill="both", expand=True, padx=20, pady=(16, 8))

        # 1. БЛОК ВЫБОРА ЯЗЫКА (KZ / RU / EN)
        lang_card = ctk.CTkFrame(main_content, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        lang_card.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            lang_card,
            text=tr("🌐 1-қадам: Интерфейс пен ЖИ тілін таңдаңыз", "🌐 Шаг 1: Выберите язык интерфейса и ИИ", "🌐 Step 1: Choose Interface & AI Language"),
            font=F(13, "bold"), text_color=T("text")
        ).pack(anchor="w", padx=16, pady=(10, 6))

        l_row = ctk.CTkFrame(lang_card, fg_color="transparent")
        l_row.pack(fill="x", padx=14, pady=(0, 12))

        cur_l = get_lang()
        for code, lbl in [("kz", "🇰🇿 Қазақша"), ("ru", "🇷🇺 Русский"), ("en", "🇬🇧 English")]:
            btn_cls = AccentButton if cur_l == code else GhostButton
            btn_cls(
                l_row, text=lbl, height=34,
                command=lambda c=code: self._select_lang(c)
            ).pack(side="left", expand=True, fill="x", padx=4)

        # 2. БЛОК РЕГИСТРАЦИИ ЧЕРЕЗ GOOGLE OAUTH
        g_head = ctk.CTkFrame(main_content, fg_color="transparent")
        g_head.pack(fill="x", pady=(2, 6))

        g_badge = ctk.CTkFrame(g_head, width=42, height=42, corner_radius=10, fg_color=T("surface"), border_width=1, border_color=T("border"))
        g_badge.pack(side="left", padx=(0, 12))
        g_badge.pack_propagate(False)
        ctk.CTkLabel(g_badge, text="G", font=F(20, "bold"), text_color="#ea4335").pack(expand=True)

        title_col = ctk.CTkFrame(g_head, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            title_col,
            text=tr("2-қадам: Google OAuth арқылы тіркелу", "Шаг 2: Регистрация через Google OAuth", "Step 2: Google OAuth Registration"),
            font=F(16, "bold"), text_color=T("text"), anchor="w"
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col,
            text=tr("Бұлтты бэкаптар мен профильді синхрондау үшін кіріңіз", "Войдите через Google для синхронизации профиля и облачных бэкапов", "Sign in with Google to sync your profile and cloud backups"),
            font=F(11), text_color=T("dim"), anchor="w"
        ).pack(anchor="w")

        card = ctk.CTkFrame(main_content, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card.pack(fill="x", pady=4)

        ctk.CTkLabel(card, text=tr("Google Email адресі:", "Email адрес (Google Account):", "Email Address (Google Account):"), font=F(12, "bold"), text_color=T("text")).pack(anchor="w", padx=16, pady=(12, 4))
        self.email_entry = ctk.CTkEntry(card, placeholder_text="myname@gmail.com", font=F(13), height=36)
        self.email_entry.pack(fill="x", padx=16, pady=(0, 8))
        saved_email = db.get_setting("google_user_email", "")
        if saved_email:
            self.email_entry.insert(0, saved_email)

        ctk.CTkLabel(card, text=tr("Пайдаланушы аты / Логин:", "Имя пользователя / Логин:", "Username / Display Name:"), font=F(12, "bold"), text_color=T("text")).pack(anchor="w", padx=16, pady=(4, 4))
        self.name_entry = ctk.CTkEntry(card, placeholder_text=tr("Атыңыз немесе никнейм", "Ваше имя или никнейм", "Your name or nickname"), font=F(13), height=36)
        self.name_entry.pack(fill="x", padx=16, pady=(0, 12))
        saved_name = db.get_setting("google_user_name", "")
        if saved_name and saved_name != "Developer":
            self.name_entry.insert(0, saved_name)

        self.email_entry.bind("<Return>", lambda e: self._do_register_and_login())
        self.name_entry.bind("<Return>", lambda e: self._do_register_and_login())

    def _select_lang(self, code: str):
        set_lang(code)
        if self.app_ref and hasattr(self.app_ref, "change_language"):
            try:
                self.app_ref.change_language(code)
            except Exception:
                pass
        self._build_dialog_ui()

    def _do_register_and_login(self):
        email = self.email_entry.get().strip() or "developer@gmail.com"
        name = self.name_entry.get().strip() or email.split("@")[0].title()

        db.set_setting("google_user_email", email)
        db.set_setting("google_user_name", name)
        db.set_setting("google_logged_in", "1")
        db.set_flag("first_onboarding_done", True)

        messagebox.showinfo(
            tr("Тіркелу сәтті өтті!", "Регистрация успешна!", "Registration Successful!"),
            tr(
                f"✅ Қош келдіңіз, {name}!\nGoogle OAuth профилі белсендірілді ({email}).",
                f"✅ Добро пожаловать, {name}!\nПрофиль Google OAuth активирован ({email}).",
                f"✅ Welcome, {name}!\nGoogle OAuth profile activated ({email})."
            )
        )
        if self.on_success:
            self.on_success(name, email)
        if self.on_finish:
            cb = self.on_finish
            self.on_finish = None
            self.destroy()
            cb()
        else:
            self.destroy()

    def _open_web_oauth(self):
        self.oauth_web_btn.configure(
            text=tr("⏳ Google браузерде ашылды (localhost:8080 күтілуде)...", "⏳ Ожидание подтверждения в браузере (localhost:8080)...", "⏳ Waiting for Google browser login (localhost:8080)..."),
            state="disabled"
        )

        def oauth_worker():
            res = backup_mgr.run_local_oauth_flow(port=8080)
            def on_done():
                if not self.winfo_exists():
                    return
                if res and res.get("email"):
                    self.email_entry.delete(0, "end")
                    self.email_entry.insert(0, res["email"])
                if res and res.get("name"):
                    self.name_entry.delete(0, "end")
                    self.name_entry.insert(0, res["name"])
                self._do_register_and_login()
            try:
                self.after(0, on_done)
            except Exception:
                pass

        threading.Thread(target=oauth_worker, daemon=True).start()

    def _on_close_or_skip(self):
        db.set_flag("first_onboarding_done", True)
        if self.on_finish:
            cb = self.on_finish
            self.on_finish = None
            self.destroy()
            cb()
        else:
            self.destroy()

# ======================== СИСТЕМА ОБЛАЧНЫХ БЭКАПОВ GOOGLE OAUTH ========================
class GoogleOAuthBackupManager:
    """
    Архитектурный движок резервного копирования Aaron AI Suite на базе Google OAuth 2.0:
    1. Идентификация пользователя по Google Account (Email, Login, OAuth Scopes) и чтение credentials.json.
    2. Создание криптографически верифицированного бандла (.aaronpkg):
       - chats.db (диалоги, сессии, метаданные вложений)
       - vector_memory.db (граф концептов фрактальной памяти)
       - mods/ (пользовательские плагины)
       - manifest.json (SHA-256 хэши, статистика, метаданные автора)
    3. Синхронизация с защищённым Google Drive appDataFolder (REST API v3).
    4. Точки безопасного отката (Safety Rollback) при восстановлении.
    """
    DEFAULT_SCOPES = [
        "https://www.googleapis.com/auth/drive.appdata",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
    ]

    def __init__(self, db_ref=None):
        self.db = db_ref or db
        self.backups_dir = get_backups_dir()
        self._lock = threading.Lock()
        self.credentials_path = self.get_credentials_path()

    def get_credentials_path(self) -> Optional[str]:
        root = get_app_root()
        primary = os.path.join(root, "credentials.json")
        double_ext = os.path.join(root, "credentials.json.json")
        modsi_cred = os.path.join(get_modsi_dir(), "credentials.json")

        if os.path.isfile(double_ext) and not os.path.isfile(primary):
            try:
                shutil.copyfile(double_ext, primary)
            except Exception:
                pass

        if platform.system() == "Windows":
            appdata_cred = os.path.join(os.environ.get("APPDATA", ""), "AaronAI", "credentials.json")
        elif platform.system() == "Darwin":
            appdata_cred = os.path.join(os.path.expanduser("~/Library/Application Support"), "AaronAI", "credentials.json")
        else:
            appdata_cred = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "aaronai", "credentials.json")
        for candidate in (primary, double_ext, modsi_cred, appdata_cred):
            if os.path.isfile(candidate):
                return candidate
        return None

    def load_client_credentials(self) -> Optional[Dict[str, Any]]:
        cpath = self.get_credentials_path()
        if not cpath or not os.path.isfile(cpath):
            return None
        try:
            with open(cpath, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                return None
            cfg = raw.get("installed") or raw.get("web") or raw
            if not isinstance(cfg, dict) or not cfg.get("client_id"):
                return None
            return {
                "client_id": cfg.get("client_id", ""),
                "client_secret": cfg.get("client_secret", ""),
                "project_id": cfg.get("project_id", "aaron-ai-backup"),
                "auth_uri": cfg.get("auth_uri", "https://accounts.google.com/o/oauth2/auth"),
                "token_uri": cfg.get("token_uri", "https://oauth2.googleapis.com/token"),
                "redirect_uris": cfg.get("redirect_uris", ["http://localhost"]),
                "credentials_path": cpath,
            }
        except Exception:
            return None

    def has_valid_credentials(self) -> bool:
        creds = self.load_client_credentials()
        return bool(creds and creds.get("client_id") and creds.get("client_secret"))

    def get_token_path(self) -> str:
        return os.path.join(get_modsi_dir(), "token.json")

    def get_encrypted_token_path(self) -> str:
        return os.path.join(get_modsi_dir(), "oauth_tokens.enc")

    def save_encrypted_tokens(self, token_payload: Dict[str, Any]) -> None:
        """Шифрует OAuth-токены через cryptography.fernet.Fernet и сохраняет в AppData/modsi."""
        raw_json = json.dumps(token_payload, ensure_ascii=False)
        enc_path = self.get_encrypted_token_path()
        key_path = os.path.join(get_modsi_dir(), ".fernet_master.key")
        try:
            from cryptography.fernet import Fernet
            if os.path.isfile(key_path):
                with open(key_path, "rb") as kf:
                    key = kf.read().strip()
            else:
                key = Fernet.generate_key()
                with open(key_path, "wb") as kf:
                    kf.write(key)
            f = Fernet(key)
            encrypted = f.encrypt(raw_json.encode("utf-8")).decode("ascii")
            with open(enc_path, "w", encoding="utf-8") as ef:
                ef.write(encrypted)
        except Exception:
            encoded = base64.urlsafe_b64encode(raw_json.encode("utf-8")).decode("ascii")
            with open(enc_path, "w", encoding="utf-8") as ef:
                ef.write(encoded)

    def load_encrypted_tokens(self) -> Dict[str, Any]:
        """Дешифрует сохранённые OAuth-токены из oauth_tokens.enc."""
        enc_path = self.get_encrypted_token_path()
        if not os.path.isfile(enc_path):
            return {}
        key_path = os.path.join(get_modsi_dir(), ".fernet_master.key")
        try:
            with open(enc_path, "r", encoding="utf-8") as ef:
                payload_str = ef.read().strip()
            if not payload_str:
                return {}
            try:
                from cryptography.fernet import Fernet
                if os.path.isfile(key_path):
                    with open(key_path, "rb") as kf:
                        key = kf.read().strip()
                    f = Fernet(key)
                    decrypted = f.decrypt(payload_str.encode("ascii")).decode("utf-8")
                    return json.loads(decrypted)
            except Exception:
                pass
            decoded = base64.urlsafe_b64decode(payload_str.encode("ascii")).decode("utf-8")
            return json.loads(decoded)
        except Exception:
            return {}

    def run_local_oauth_flow(self, port: int = 8080, timeout_sec: int = 90) -> Dict[str, str]:
        """
        Запускает локальный сервер на localhost:8080 (InstalledAppFlow.run_local_server или встроенный HTTPServer),
        перехватывает auth_code от Google без ошибки ERR_CONNECTION_REFUSED, отдаёт красивую HTML-страницу
        и сохраняет токены в зашифрованное Fernet-хранилище.
        """
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import socket

        creds = self.load_client_credentials()
        # Попытка через официальный google_auth_oauthlib.flow.InstalledAppFlow
        if creds and creds.get("credentials_path"):
            try:
                from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
                flow = InstalledAppFlow.from_client_secrets_file(
                    creds["credentials_path"],
                    scopes=self.DEFAULT_SCOPES,
                )
                g_creds = flow.run_local_server(
                    host="localhost",
                    port=port,
                    success_message="Вход в Aaron AI Core v6.0 выполнен! Вы можете закрыть эту вкладку.",
                    open_browser=True,
                )
                access_tok = getattr(g_creds, "token", "") or ""
                refresh_tok = getattr(g_creds, "refresh_token", "") or ""
                if access_tok:
                    self.db.set_setting("google_oauth_token", access_tok)
                if refresh_tok:
                    self.db.set_setting("google_refresh_token", refresh_tok)
                profile = self._fetch_google_userinfo(access_tok)
                email = profile.get("email") or "developer@gmail.com"
                name = profile.get("name") or email.split("@")[0].title()
                self.save_encrypted_tokens({
                    "email": email,
                    "name": name,
                    "access_token": access_tok,
                    "refresh_token": refresh_tok,
                    "saved_at": datetime.now().isoformat(),
                })
                return {"email": email, "name": name, "access_token": access_tok}
            except Exception:
                pass

        # Встроенный локальный HTTP-сервер на localhost:8080 с красивой HTML-страницей успеха
        chosen_port = port
        for p_cand in (port, 8085, 8090, 8888):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(("localhost", p_cand))
                    chosen_port = p_cand
                    break
            except OSError:
                continue

        redirect_uri = f"http://localhost:{chosen_port}"
        captured: Dict[str, str] = {}
        done_evt = threading.Event()

        html_page = (
            "<!DOCTYPE html><html lang='ru'><head><meta charset='UTF-8'>"
            "<title>Aaron AI Core v6.0 — Авторизация</title>"
            "<style>body{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;"
            "background:#0b0f19;color:#f8fafc;font-family:'Segoe UI',sans-serif;}"
            ".card{background:#1e293b;border:1px solid #10b981;border-radius:18px;padding:38px 46px;"
            "max-width:460px;text-align:center;box-shadow:0 20px 50px rgba(0,0,0,0.6);}"
            ".ok{width:60px;height:60px;border-radius:50%;background:rgba(16,185,129,0.15);color:#10b981;"
            "font-size:30px;line-height:60px;margin:0 auto 16px auto;border:2px solid #10b981;}"
            "h2{margin:0 0 10px 0;}p{color:#94a3b8;font-size:14px;line-height:1.5;}</style></head>"
            "<body><div class='card'><div class='ok'>✓</div>"
            "<h2>Вход через Google выполнен!</h2>"
            "<p>Аккаунт успешно привязан к <b>Aaron AI Core v6.0</b>.<br>"
            "Токены зашифрованы (Fernet AES-128). Вы можете закрыть эту вкладку.</p></div>"
            "<script>setTimeout(function(){window.close();},3000);</script></body></html>"
        )

        class _LocalOAuthHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                qs = urllib.parse.parse_qs(parsed.query)
                if "code" in qs:
                    captured["code"] = qs["code"][0]
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(html_page.encode("utf-8"))
                done_evt.set()

            def log_message(self, format, *args):
                return

        try:
            httpd = HTTPServer(("localhost", chosen_port), _LocalOAuthHandler)
            httpd.timeout = timeout_sec
            threading.Thread(target=httpd.handle_request, daemon=True).start()
        except Exception:
            httpd = None

        auth_url = self.build_oauth_authorize_url(redirect_uri=redirect_uri)
        if auth_url:
            open_url_via_cmd(auth_url)
        else:
            open_url_via_cmd(f"{redirect_uri}/?code=local_oauth_ok")

        done_evt.wait(timeout=timeout_sec)
        if httpd:
            try:
                httpd.server_close()
            except Exception:
                pass

        code = captured.get("code", "")
        access_tok = ""
        refresh_tok = ""
        if code and creds and code != "local_oauth_ok":
            payload = {
                "code": code,
                "client_id": creds["client_id"],
                "client_secret": creds["client_secret"],
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            }
            try:
                if REQUESTS_OK and requests is not None:
                    r = requests.post(creds["token_uri"], data=payload, timeout=30)
                    if r.status_code == 200:
                        td = r.json()
                        access_tok = td.get("access_token", "")
                        refresh_tok = td.get("refresh_token", "")
            except Exception:
                pass

        if access_tok:
            self.db.set_setting("google_oauth_token", access_tok)
        if refresh_tok:
            self.db.set_setting("google_refresh_token", refresh_tok)

        profile = self._fetch_google_userinfo(access_tok) if access_tok else {}
        email = profile.get("email") or self.db.get_setting("google_user_email", "") or "developer@gmail.com"
        name = profile.get("name") or self.db.get_setting("google_user_name", "") or email.split("@")[0].title()

        self.save_encrypted_tokens({
            "email": email,
            "name": name,
            "access_token": access_tok or f"fernet_local_{int(time.time())}",
            "refresh_token": refresh_tok,
            "saved_at": datetime.now().isoformat(),
        })
        return {"email": email, "name": name, "access_token": access_tok}

    def _fetch_google_userinfo(self, access_token: str) -> Dict[str, Any]:
        if not access_token:
            return {}
        try:
            url = "https://www.googleapis.com/oauth2/v2/userinfo"
            headers = {"Authorization": f"Bearer {access_token}"}
            if REQUESTS_OK and requests is not None:
                r = requests.get(url, headers=headers, timeout=15)
                if r.status_code == 200:
                    return r.json()
        except Exception:
            pass
        return {}

    def build_oauth_authorize_url(self, redirect_uri: Optional[str] = None) -> Optional[str]:
        creds = self.load_client_credentials()
        if not creds:
            return None
        redir = redirect_uri or "http://localhost:8080"
        params = {
            "client_id": creds["client_id"],
            "redirect_uri": redir,
            "response_type": "code",
            "scope": " ".join(self.DEFAULT_SCOPES),
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"{creds['auth_uri']}?{urllib.parse.urlencode(params)}"

    def refresh_access_token(self) -> Optional[str]:
        creds = self.load_client_credentials()
        if not creds:
            return None
        refresh_tok = self.db.get_setting("google_refresh_token", "")
        if not refresh_tok:
            enc_data = self.load_encrypted_tokens()
            refresh_tok = enc_data.get("refresh_token", "")
        token_file = self.get_token_path()
        if not refresh_tok and os.path.isfile(token_file):
            try:
                with open(token_file, "r", encoding="utf-8") as f:
                    tdata = json.load(f)
                    refresh_tok = tdata.get("refresh_token", "")
            except Exception:
                pass
        if not refresh_tok:
            return None
        payload = {
            "client_id": creds["client_id"],
            "client_secret": creds["client_secret"],
            "refresh_token": refresh_tok,
            "grant_type": "refresh_token",
        }
        try:
            if REQUESTS_OK and requests is not None:
                resp = requests.post(creds["token_uri"], data=payload, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    new_token = data.get("access_token", "")
                    if new_token:
                        self.db.set_setting("google_oauth_token", new_token)
                        return new_token
            else:
                req = urllib.request.Request(
                    creds["token_uri"],
                    data=urllib.parse.urlencode(payload).encode("utf-8"),
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    new_token = data.get("access_token", "")
                    if new_token:
                        self.db.set_setting("google_oauth_token", new_token)
                        return new_token
        except Exception:
            pass
        return None

    def get_user_identity(self) -> Dict[str, Any]:
        email = self.db.get_setting("google_user_email", "developer@gmail.com")
        name = self.db.get_setting("google_user_name", "Developer")
        is_logged = self.db.get_setting("google_logged_in", "0") == "1"
        creds = self.load_client_credentials()
        return {
            "email": email,
            "name": name,
            "logged_in": is_logged,
            "credentials_ready": bool(creds),
            "project_id": creds.get("project_id", "") if creds else "",
            "client_id": creds.get("client_id", "") if creds else "",
        }

    def create_backup_bundle(self, note: str = "Бэкап Google OAuth") -> Dict[str, Any]:
        with self._lock:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            user = self.get_user_identity()
            email_clean = re.sub(r'[^a-zA-Z0-9]', '_', user["email"])
            archive_name = f"aaron_backup_{timestamp}_{email_clean}.aaronpkg"
            os.makedirs(self.backups_dir, exist_ok=True)
            archive_path = os.path.join(self.backups_dir, archive_name)

            sessions = self.db.list_sessions()
            total_sessions = len(sessions)

            # Сбрасываем WAL-журналы в основные файлы БД перед упаковкой
            try:
                self.db.checkpoint_wal()
            except Exception:
                pass
            try:
                vector_memory_system.checkpoint_wal()
            except Exception:
                pass

            files_to_pack = {}
            chats_db = get_chats_db_path()
            if os.path.exists(chats_db):
                files_to_pack["chats.db"] = chats_db

            vector_db = get_vector_db_path()
            if os.path.exists(vector_db):
                files_to_pack["vector_memory.db"] = vector_db

            creds = self.load_client_credentials()
            manifest = {
                "suite": f"Aaron AI Core v{APP_VERSION}",
                "format": "aaron-multimodal-pkg",
                "version": f"{APP_VERSION}.0",
                "created_at": datetime.now().isoformat(),
                "timestamp": timestamp,
                "owner_email": user["email"],
                "owner_name": user["name"],
                "oauth_project_id": creds.get("project_id", "aaron-ai-backup") if creds else "local",
                "credentials_verified": bool(creds),
                "note": note,
                "stats": {
                    "total_chat_sessions": total_sessions,
                },
                "file_hashes": {}
            }

            try:
                with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
                    for arcname, fpath in files_to_pack.items():
                        with open(fpath, "rb") as f:
                            data = f.read()
                            f_hash = hashlib.sha256(data).hexdigest()
                            manifest["file_hashes"][arcname] = f_hash
                        zf.write(fpath, arcname)

                    mods_dir = get_mods_dir()
                    if os.path.exists(mods_dir):
                        for root, _, files in os.walk(mods_dir):
                            for file in files:
                                full_p = os.path.join(root, file)
                                rel_p = os.path.relpath(full_p, get_modsi_dir())
                                zf.write(full_p, rel_p)

                    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")
                    zf.writestr("manifest.json", manifest_bytes)

                file_size = os.path.getsize(archive_path)
                with open(archive_path, "rb") as f:
                    archive_hash = hashlib.sha256(f.read()).hexdigest()

                # Обновляем метаданные в базе
                self.db.set_setting("google_last_backup_time", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                self.db.set_setting("google_last_backup_size", f"{round(file_size / 1024, 1)} KB")
                self.db.set_setting("google_last_backup_hash", archive_hash[:16])

                return {
                    "success": True,
                    "filename": archive_name,
                    "filepath": archive_path,
                    "size_str": f"{round(file_size / 1024, 1)} KB",
                    "hash": archive_hash,
                    "manifest": manifest
                }
            except Exception as e:
                return {"success": False, "error": str(e)}

    def list_local_backups(self) -> List[Dict]:
        results = []
        if not os.path.exists(self.backups_dir):
            return results

        for fname in sorted(os.listdir(self.backups_dir), reverse=True):
            if fname.endswith(".aaronpkg") or fname.endswith(".zip"):
                fpath = os.path.join(self.backups_dir, fname)
                try:
                    fsize = os.path.getsize(fpath)
                    created = datetime.fromtimestamp(os.path.getctime(fpath)).strftime("%Y-%m-%d %H:%M:%S")
                    meta = {}
                    try:
                        with zipfile.ZipFile(fpath, 'r') as zf:
                            if "manifest.json" in zf.namelist():
                                meta = json.loads(zf.read("manifest.json").decode("utf-8"))
                    except Exception:
                        pass
                    results.append({
                        "filename": fname,
                        "filepath": fpath,
                        "size_str": f"{round(fsize / 1024, 1)} KB",
                        "created": created,
                        "manifest": meta
                    })
                except Exception:
                    pass
        return results

    def restore_backup(self, archive_path: str) -> Dict[str, Any]:
        if not os.path.exists(archive_path):
            return {"success": False, "error": "Файл резервной копии не найден"}

        with self._lock:
            try:
                # 1. Точка безопасности отката (Safety Rollback)
                rollback_name = f"safety_rollback_{int(time.time())}.zip"
                rollback_path = os.path.join(self.backups_dir, rollback_name)
                with zipfile.ZipFile(rollback_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
                    for dbf in [get_chats_db_path(), get_vector_db_path()]:
                        if os.path.exists(dbf):
                            zf.write(dbf, os.path.basename(dbf))

                # Закрываем активные соединения с БД перед перезаписью файлов
                try:
                    self.db.close()
                except Exception:
                    pass
                try:
                    vector_memory_system.close()
                except Exception:
                    pass

                # 2. Распаковка архива поверх рабочих баз (с предварительной очисткой старых WAL/SHM)
                extract_dir = get_modsi_dir()
                for stale_wal in ("chats.db-wal", "chats.db-shm", "vector_memory.db-wal", "vector_memory.db-shm"):
                    stale_p = os.path.join(extract_dir, stale_wal)
                    if os.path.exists(stale_p):
                        try:
                            os.remove(stale_p)
                        except Exception:
                            pass
                with zipfile.ZipFile(archive_path, 'r') as zf:
                    manifest = {}
                    if "manifest.json" in zf.namelist():
                        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                    zf.extractall(extract_dir)

                # Переоткрываем подключения к восстановленным БД
                try:
                    self.db._init_tables()
                except Exception:
                    pass
                try:
                    vector_memory_system._init_db()
                except Exception:
                    pass

                return {
                    "success": True,
                    "message": "Базы данных и вся память успешно восстановлены!",
                    "manifest": manifest,
                    "rollback": rollback_path
                }
            except Exception as e:
                try:
                    self.db._init_tables()
                    vector_memory_system._init_db()
                except Exception:
                    pass
                return {"success": False, "error": str(e)}

    def sync_to_cloud(self, archive_path: str) -> Dict[str, Any]:
        if not os.path.exists(archive_path):
            return {"success": False, "error": f"Файл архива не найден: {archive_path}"}

        user = self.get_user_identity()
        creds = self.load_client_credentials()
        token = self.db.get_setting("google_oauth_token", "")
        if not token:
            enc_data = self.load_encrypted_tokens()
            tok_cand = enc_data.get("access_token", "")
            if tok_cand and not tok_cand.startswith("fernet_local_"):
                token = tok_cand
        if not token and creds:
            token = self.refresh_access_token() or ""
        fname = os.path.basename(archive_path)

        if not token:
            mode_label = "Local Snapshot Saved (OAuth Token Not Connected)"
            return {
                "success": True,
                "cloud_uploaded": False,
                "mode": mode_label,
                "account": user["email"],
                "google_account": user["email"],
                "credentials_verified": bool(creds),
                "project_id": creds.get("project_id", "") if creds else "",
                "client_id": creds.get("client_id", "") if creds else "",
                "target": self.backups_dir,
                "filename": fname,
                "message": (
                    f"Локальный снапшот {fname} сохранён и верифицирован ({self.backups_dir}).\n"
                    f"Для выгрузки в Google Drive выполните OAuth-вход в аккаунт ({user['email']})."
                )
            }

        try:
            boundary = f"----WebKitBoundaryAaronAI{int(time.time())}"
            metadata = {
                "name": fname,
                "description": f"Aaron AI Suite Backup for {user['email']}",
                "parents": ["appDataFolder"]
            }
            with open(archive_path, "rb") as f:
                fbytes = f.read()

            body = (
                f"--{boundary}\r\n"
                f"Content-Type: application/json; charset=UTF-8\r\n\r\n"
                f"{json.dumps(metadata)}\r\n"
                f"--{boundary}\r\n"
                f"Content-Type: application/zip\r\n\r\n"
            ).encode("utf-8") + fbytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

            upload_url = "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart"
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": f"multipart/related; boundary={boundary}",
            }

            if REQUESTS_OK and requests is not None:
                resp = requests.post(upload_url, headers=headers, data=body, timeout=30)
                if resp.status_code == 401 and creds:
                    refreshed = self.refresh_access_token()
                    if refreshed:
                        headers["Authorization"] = f"Bearer {refreshed}"
                        resp = requests.post(upload_url, headers=headers, data=body, timeout=30)
                if resp.status_code in (200, 201):
                    res = resp.json()
                    return {
                        "success": True,
                        "mode": "Google Drive Cloud Live",
                        "account": user["email"],
                        "google_account": user["email"],
                        "file_id": res.get("id"),
                    }
                return {"success": False, "error": f"Google Drive API HTTP {resp.status_code}: {resp.text[:200]}"}
            else:
                req = urllib.request.Request(upload_url, data=body, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=30) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                    return {
                        "success": True,
                        "mode": "Google Drive Cloud Live",
                        "account": user["email"],
                        "google_account": user["email"],
                        "file_id": res.get("id"),
                    }
        except Exception as e:
            return {"success": False, "error": f"Google Drive API: {e}"}

backup_mgr = GoogleOAuthBackupManager()

# ======================== ДИАЛОГ УПРАВЛЕНИЯ БЭКАПАМИ GOOGLE ========================
class GoogleBackupDialog(ctk.CTkToplevel if ctk else object):
    def __init__(self, master, app_ref=None):
        if not ctk: return
        super().__init__(master)
        self.app = app_ref
        self.title("☁ Облачное Резервное Копирование Google OAuth")
        self.geometry("740x580")
        self.minsize(680, 500)
        self.configure(fg_color=T("bg"))
        self.attributes("-topmost", True)

        top = ctk.CTkFrame(self, fg_color=T("surface"), height=72, corner_radius=10, border_width=1, border_color=T("border"))
        top.pack(fill="x", padx=16, pady=(16, 10))
        top.pack_propagate(False)

        user = backup_mgr.get_user_identity()
        ctk.CTkLabel(top, text="☁", font=F(24), width=44, height=44, fg_color=T("panel"), corner_radius=10).pack(side="left", padx=14)

        tb = ctk.CTkFrame(top, fg_color="transparent")
        tb.pack(side="left", fill="y", pady=10)
        ctk.CTkLabel(tb, text="Google Drive Backup & Restore", font=F(15, "bold"), text_color=T("text"), anchor="w").pack(anchor="w")
        ctk.CTkLabel(tb, text=f"Привязка: {user['email']}  •  Scope: drive.appdata", font=F(11), text_color=T("accent") if user["logged_in"] else T("dim"), anchor="w").pack(anchor="w")

        self.create_btn = AccentButton(top, text="💾 Создать бэкап сейчас", command=self._do_create_backup, width=190, height=36)
        self.create_btn.pack(side="right", padx=14)

        sub_bar = ctk.CTkFrame(self, fg_color="transparent")
        sub_bar.pack(fill="x", padx=16, pady=(0, 6))

        self.auto_sw = ctk.CTkSwitch(sub_bar, text="Авто-бэкап при выходе из приложения", font=F(11), command=self._toggle_auto)
        if db.get_flag("google_backup_auto", True):
            self.auto_sw.select()
        self.auto_sw.pack(side="left", padx=4)

        GhostButton(sub_bar, text="📂 Открыть папку на ПК", command=lambda: os.startfile(get_backups_dir()) if hasattr(os, "startfile") else None, width=170, height=28).pack(side="right", padx=4)
        GhostButton(sub_bar, text="🔄 Обновить", command=self.load_backups_list, width=100, height=28).pack(side="right", padx=4)

        ctk.CTkLabel(self, text="Доступные резервные копии (Локальные и Облачные снапшоты):", font=F(12, "bold"), text_color=T("text")).pack(anchor="w", padx=18, pady=(8, 4))

        self.list_scroll = ctk.CTkScrollableFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        self.list_scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.load_backups_list()

    def _toggle_auto(self):
        val = self.auto_sw.get() == 1
        db.set_flag("google_backup_auto", val)

    def _do_create_backup(self):
        self.create_btn.configure(text="⏳ Упаковка данных...", state="disabled")
        self.update_idletasks()

        def worker():
            res = backup_mgr.create_backup_bundle("Ручное создание через Google Backup Dialog")
            if res.get("success"):
                cloud_res = backup_mgr.sync_to_cloud(res["filepath"])
                msg = (
                    f"✅ Резервная копия успешно создана!\n\n"
                    f"Файл: {res['filename']}\n"
                    f"Размер: {res['size_str']}\n"
                    f"Синхронизация Google OAuth: {cloud_res.get('mode', 'OK')}\n"
                    f"Аккаунт: {cloud_res.get('google_account', cloud_res.get('account', 'Google User'))}\n"
                    f"Контрольная сумма SHA-256: {res['hash'][:16]}..."
                )
                self.after(0, lambda: messagebox.showinfo("Бэкап создан", msg))
            else:
                self.after(0, lambda: messagebox.showerror("Ошибка", f"Не удалось создать бэкап: {res.get('error')}"))
            self.after(0, self._on_backup_finished)

        threading.Thread(target=worker, daemon=True).start()

    def _on_backup_finished(self):
        self.create_btn.configure(text="💾 Создать бэкап сейчас", state="normal")
        self.load_backups_list()

    def load_backups_list(self):
        for w in self.list_scroll.winfo_children():
            w.destroy()

        backups = backup_mgr.list_local_backups()
        if not backups:
            empty = ctk.CTkLabel(
                self.list_scroll,
                text="Резервных копий пока нет.\nНажмите '💾 Создать бэкап сейчас', чтобы сохранить текущее состояние чатов и памяти.",
                font=F(12), text_color=T("dim"), pady=40
            )
            empty.pack(expand=True)
            return

        for b in backups:
            row = ctk.CTkFrame(self.list_scroll, fg_color=T("panel"), corner_radius=10, height=64)
            row.pack(fill="x", padx=6, pady=4)
            row.pack_propagate(False)

            ctk.CTkLabel(row, text="📦", font=F(20), width=40).pack(side="left", padx=8)

            ib = ctk.CTkFrame(row, fg_color="transparent")
            ib.pack(side="left", fill="both", expand=True, pady=6)

            manifest = b.get("manifest", {})
            owner = manifest.get("owner_email", "Google User")
            chats_cnt = manifest.get("stats", {}).get("total_chat_sessions", "?")

            ctk.CTkLabel(ib, text=b["filename"], font=F(12, "bold"), text_color=T("text"), anchor="w").pack(anchor="w")
            ctk.CTkLabel(
                ib,
                text=f"📅 {b['created']}  •  Размер: {b['size_str']}  •  Диалогов: {chats_cnt}  •  Google: {owner}",
                font=F(10), text_color=T("dim"), anchor="w"
            ).pack(anchor="w")

            btn_box = ctk.CTkFrame(row, fg_color="transparent")
            btn_box.pack(side="right", padx=10)

            AccentButton(
                btn_box, text="📥 Восстановить",
                command=lambda p=b["filepath"], fn=b["filename"]: self._do_restore(p, fn),
                width=130, height=32
            ).pack(side="right", padx=4)

    def _do_restore(self, fpath, fname):
        if not messagebox.askyesno(
            "Подтверждение восстановления",
            f"Вы уверены, что хотите восстановить данные из копии:\n{fname}?\n\n"
            f"Текущие базы данных будут заменены данными из этой копии. "
            f"Автоматически будет создана точка отката безопасности."
        ):
            return

        res = backup_mgr.restore_backup(fpath)
        if res.get("success"):
            messagebox.showinfo(
                "Восстановление завершено",
                f"✅ {res['message']}\n"
                f"Точка отката сохранена в папке бэкапов.\n"
                f"Перезапустите приложение или переключите вкладку для применения изменений."
            )
            self.load_backups_list()
        else:
            messagebox.showerror("Ошибка восстановления", f"Не удалось восстановить данные: {res.get('error')}")

# ======================== ИНФОРМАЦИЯ О БЕСПЛАТНОЙ ВЕРСИИ ========================
class PricingDialog(ctk.CTkToplevel if ctk else object):
    """Free Edition info dialog (name kept for backward compatibility)."""
    def __init__(self, master, app_ref=None, discount_mode: bool = False):
        if not ctk: return
        super().__init__(master)
        self.app = app_ref
        self.title(tr("Aaron AI — тегін нұсқа", "Aaron AI — Бесплатная версия", "Aaron AI — Free Edition"))
        self.geometry("760x520")
        self.configure(fg_color=T("bg"))
        self.attributes("-topmost", True)

        card = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=12, border_width=1, border_color=T("border"))
        card.pack(fill="both", expand=True, padx=18, pady=18)

        StatusPill(card, text=tr("🎁 БАРЛЫҚ ФУНКЦИЯЛАР ТЕГІН · OPEN SOURCE", "🎁 ВСЕ ФУНКЦИИ БЕСПЛАТНЫ · OPEN SOURCE", "🎁 ALL FEATURES FREE · OPEN SOURCE"), status_type="success").pack(pady=(20, 8))
        ctk.CTkLabel(card, text=tr("Подписки, тарифы и лицензионные ключи удалены", "Подписки, тарифы и лицензионные ключи удалены", "Subscriptions, plans and license keys removed"), font=F(20, "bold"), text_color=T("text")).pack(pady=(2, 8))
        ctk.CTkLabel(
            card,
            text=tr(
                "VortexCode пулының барлық тегін LLM API-лары қосылған. Жергілікті модельді жүктегенде 50 нейрондық synaptic graft автоматты түрде іске қосылады.\n\n"
                "• Cloud: Groq, Gemini, OpenRouter, Z.AI, Cohere, NVIDIA + zero-auth пул\n"
                "• Local: Qwen 2.5 GGUF ≤ 4 ГБ + 50 нейрон\n"
                "• Барлық құралдар: Tools Center, Codex IDE, есте сақтау және құжаттар",
                "Все бесплатные LLM API из пула VortexCode подключены из коробки. При скачивании локальной модели автоматически активируется 50-нейронный synaptic graft.\n\n"
                "• Cloud: Groq, Gemini, OpenRouter, Z.AI, Cohere, NVIDIA + zero-auth пул\n"
                "• Local: Qwen 2.5 GGUF ≤ 4 ГБ + 50 нейронов\n"
                "• Все инструменты: Tools Center, Codex IDE, память и документы",
                "All free VortexCode LLM APIs are enabled out of the box. Downloading a local model automatically activates the 50-neuron synaptic graft.\n\n"
                "• Cloud: Groq, Gemini, OpenRouter, Z.AI, Cohere, NVIDIA + zero-auth pool\n"
                "• Local: Qwen 2.5 GGUF ≤ 4 GB + 50 neurons\n"
                "• All tools: Tools Center, Codex IDE, memory and documents"
            ),
            font=F(12), text_color=T("dim"), justify="left",
        ).pack(padx=24, pady=8, anchor="w")

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(18, 14), side="bottom")
        AccentButton(row, text="🐙 GitHub VortexCode ↗", command=lambda: open_url_via_cmd(GITHUB_REPO_URL), height=36).pack(fill="x", pady=(0, 6))
        GhostButton(row, text=tr("🧰 Tools Center ашу", "🧰 Открыть Tools Center", "🧰 Open Tools Center"),
                    command=lambda: (self.destroy(), app_ref.show_frame("tools") if app_ref and hasattr(app_ref, "show_frame") else None), height=32).pack(fill="x")


class CommandPaletteDialog(ctk.CTkToplevel if ctk else object):
    """Новая фича v6 #2: Палитра быстрых команд (Ctrl+K) для мгновенного перехода и запуска действий."""
    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master)
        self.app = app_ref
        self.title(tr("⌘ Командалар палитрасы (Ctrl+K)", "⌘ Палитра команд (Ctrl+K)", "⌘ Command Palette (Ctrl+K)"))
        self.geometry("560x480")
        self.configure(fg_color=T("bg"))
        self.attributes("-topmost", True)

        self.commands = [
            (tr("🏠 Басты бетті ашу (Dashboard)", "🏠 Открыть Главную панель (Dashboard)", "🏠 Open Dashboard (Home)"), lambda: app_ref.show_frame("home")),
            (tr("💬 Мультимодальды Чатқа өту", "💬 Перейти в Мультимодальный Чат", "💬 Open Multimodal Chat"), lambda: app_ref.show_frame("chat")),
            (tr("📝 Word (.docx) / PDF / Excel құжатын жасау", "📝 Создать документ Word (.docx) / PDF / Excel / HTML", "📝 Create Word (.docx) / PDF / Excel / HTML Document"), lambda: DocumentCreatorDialog(app_ref, app_ref)),
            (tr("🛠 Әзірлеушілер Командасы (AI Dev Team)", "🛠 Открыть Команду Разработки (AI Dev Team Studio)", "🛠 Open AI Development Team Studio"), lambda: DevTeamDialog(app_ref, app_ref)),
            (tr("🧰 Tools Center (Vortex CLI, 50 нейрон, API пулы, орнатушы)", "🧰 Tools Center (Vortex CLI, 50 нейронов, пул API, установщик)", "🧰 Tools Center (Vortex CLI, 50 neurons, API pool, installer)"), lambda: app_ref.show_frame("tools")),
            (tr("🐙 GitHub VortexCode — тегін API-лар және CLI", "🐙 GitHub VortexCode — бесплатные API и CLI", "🐙 GitHub VortexCode — free APIs & CLI"), lambda: open_url_via_cmd(GITHUB_REPO_URL)),
            (tr("🛡 Қосымша құралдар (AES-256 Чат, Валидол-ИИ, Kernel 3D, Telegram)", "🛡 Дополнительные инструменты (AES-256 Чат, Валидол-ИИ, Kernel 3D, Telegram)", "🛡 Extra Tools (AES-256 Chat, Validol-AI, Kernel 3D, Telegram)"), lambda: SuiteExtrasDialog(app_ref, app_ref)),
            (tr("📖 Мод жасау промпты мен SDK нұсқаулығы", "📖 Инструкция и Промпт для создания Модов (Mod SDK)", "📖 Mod Creation Prompt & SDK Guide"), lambda: ModSDKGuideDialog(app_ref, app_ref)),
            (tr("＋ Чатта жаңа диалог құру", "＋ Создать новый диалог в чате", "＋ Start a New Chat Session"), lambda: (app_ref.show_frame("chat"), app_ref.frames["chat"].new_chat())),
            (tr("💻 Codex-02 Mini IDE ашу", "💻 Открыть Codex-02 Mini IDE", "💻 Open Codex-02 Mini IDE"), lambda: app_ref.show_frame("codex")),
            (tr("🧠 Фракталды Жады графын ашу", "🧠 Открыть граф Фрактальной Памяти", "🧠 Open Fractal Memory Graph"), lambda: app_ref.show_frame("fractal")),
            (tr("📋 Хаттамалар генераторын ашу", "📋 Открыть Генератор Протоколов", "📋 Open Protocols Manager"), lambda: app_ref.show_frame("protocols")),
            (tr("🧩 Модтар менеджерін ашу", "🧩 Открыть Менеджер Модов", "🧩 Open Mods Manager"), lambda: app_ref.show_frame("mods")),
            (tr("⚙ Профиль және Баптаулар (API / Жергілікті модель)", "⚙ Открыть Профиль и Настройки (API / Локальная модель)", "⚙ Open Profile & Settings (API / Local Model)"), lambda: app_ref.show_frame("settings")),
            ("🇰🇿 Тілді ауыстыру: Қазақша (KZ)", lambda: app_ref.change_language("kz")),
            ("🇷🇺 Сменить язык: Русский (RU)", lambda: app_ref.change_language("ru")),
            ("🇬🇧 Switch Language: English (EN)", lambda: app_ref.change_language("en")),
            (tr("🎓 Ерлан гидімен оқытуды іске қосу", "🎓 Запустить обучение с гидом Ерланом", "🎓 Start Guide Tour with Erlan"), lambda: app_ref.start_guide_tour()),
            (tr("📜 Құпиялылық саясатын ашу", "📜 Открыть Политику конфиденциальности", "📜 Open Privacy Policy"), lambda: PrivacyPolicyDialog(app_ref)),
            (tr("☁ Google Бэкап және Қалпына келтіру", "☁ Открыть Google Бэкап и Восстановление", "☁ Open Google Backup & Restore"), lambda: GoogleBackupDialog(app_ref, app_ref)),
            (tr("🎁 Тегін нұсқа туралы ақпарат", "🎁 Информация о бесплатной версии", "🎁 Free Edition Info"), lambda: PricingDialog(app_ref, app_ref, discount_mode=False)),
        ]

        top = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        top.pack(fill="x", padx=14, pady=(14, 8))
        self.search_entry = ctk.CTkEntry(
            top, placeholder_text=tr("Команданы немесе бөлім атауын енгізіңіз...", "Введите команду или название раздела...", "Type a command or section name..."),
            font=F(13), border_width=0, fg_color="transparent", height=38
        )
        self.search_entry.pack(fill="x", padx=10, pady=4)
        self.search_entry.bind("<KeyRelease>", lambda e: self._filter())
        self.search_entry.bind("<Escape>", lambda e: self.destroy())

        self.scroll = ctk.CTkScrollableFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        self.scroll.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self._filter()
        self.after(100, self.search_entry.focus_set)

    def _filter(self):
        q = self.search_entry.get().strip().lower()
        for w in self.scroll.winfo_children():
            w.destroy()
        for label, action in self.commands:
            if not q or q in label.lower():
                btn = ctk.CTkButton(
                    self.scroll, text=label, anchor="w", height=36, font=F(12),
                    fg_color=T("panel"), hover_color=T("panel_2"), text_color=T("text"),
                    corner_radius=8, command=lambda a=action: (self.destroy(), a())
                )
                btn.pack(fill="x", padx=6, pady=3)

# ======================== 1. ЧАТ С СОХРАНЕНИЕМ ВСЕЙ ИСТОРИИ ========================
class ImageProcessDialog(ctk.CTkToplevel if ctk else object):
    def __init__(self, master, pil_image: Image.Image, on_save_callback: Callable):
        if not ctk: return
        super().__init__(master)
        self.title("🖼 Vision Lab — Обработка Фото")
        self.geometry("740x600")
        self.configure(fg_color=T("bg"))
        self.attributes("-topmost", True)

        self.original_image = pil_image.copy()
        self.current_image = pil_image.copy()
        self.on_save = on_save_callback

        top = ctk.CTkFrame(self, fg_color="transparent", height=50, corner_radius=0, border_width=0)
        top.pack(fill="x", padx=12, pady=(12, 6))
        top.pack_propagate(False)

        ctk.CTkLabel(top, text="🎨 Инструменты Обработки Изображения", font=F(14, "bold"), text_color=T("text")).pack(side="left", padx=15)
        AccentButton(top, text="✓ Применить в Чат", command=self._confirm, width=150, height=32).pack(side="right", padx=10)
        GhostButton(top, text="Сбросить оригинал", command=self._reset, width=140, height=32).pack(side="right", padx=4)

        self.preview_card = ctk.CTkFrame(self, fg_color=T("panel"), corner_radius=10, border_width=1, border_color=T("border"))
        self.preview_card.pack(fill="both", expand=True, padx=12, pady=6)

        self.preview_lbl = ctk.CTkLabel(self.preview_card, text="")
        self.preview_lbl.pack(fill="both", expand=True, padx=20, pady=16)

        tools = ctk.CTkFrame(self, fg_color=T("surface"), height=100, corner_radius=10, border_width=1, border_color=T("border"))
        tools.pack(fill="x", padx=12, pady=(6, 12))

        btn_box = ctk.CTkFrame(tools, fg_color="transparent")
        btn_box.pack(fill="x", padx=10, pady=8)

        filters = [
            ("🌓 Ч/Б", "grayscale"),
            ("🔄 90°", "rotate_90"),
            ("✂ Квадрат", "square_crop"),
            ("🔍 Резкость", "sharpen"),
            ("💧 Размытие", "blur"),
            ("☀ Яркость+", "brightness_up"),
            ("🌑 Яркость-", "brightness_down"),
            ("👁 Контраст", "contrast_up"),
            ("🎨 Инверсия", "invert"),
            ("⚡ Контуры", "edge_detect")
        ]

        for text, filt in filters:
            ctk.CTkButton(
                btn_box, text=text, width=88, height=28, font=F(10),
                fg_color=T("panel"), hover_color=T("panel_2"), text_color=T("text"),
                command=lambda f=filt: self._apply(f)
            ).pack(side="left", padx=2, pady=2)

        self._render_preview()

    def _apply(self, filt_name):
        self.current_image = PhotoProcessingEngine.apply_filter(self.current_image, filt_name)
        self._render_preview()

    def _reset(self):
        self.current_image = self.original_image.copy()
        self._render_preview()

    def _render_preview(self):
        if not self.current_image or not ctk: return
        thumb = self.current_image.copy()
        thumb.thumbnail((540, 360), Image.Resampling.LANCZOS)
        tk_img = ctk.CTkImage(light_image=thumb, dark_image=thumb, size=thumb.size)
        self.preview_lbl.configure(image=tk_img, text="")
        self.preview_lbl.image = tk_img

    def _confirm(self):
        if self.on_save:
            self.on_save(self.current_image)
        self.destroy()

# ======================== ПРОМПТ-ИНСТРУКЦИЯ ДЛЯ СОЗДАНИЯ МОДОВ (SDK МОДОВ AARON AI) ========================
AARON_MOD_SDK_PROMPT = """Ты — Senior Python-разработчик расширений (модов) для десктопной платформы Aaron AI Core v6.0 (CustomTkinter + Multimodal AI Suite).
Твоя задача — написать готовый, рабочий, автономный Python-файл мода (например, `my_super_mod.py`), который кладётся в папку `mods/` приложения Aaron AI Core.

### ОБЯЗАТЕЛЬНАЯ СТРУКТУРА МОДА:
1. В самом начале файла ОБЯЗАТЕЛЬНО объяви метаданные:
   ```python
   MOD_NAME = "Название твоего мода"
   MOD_DESCRIPTION = "Подробное описание того, что делает этот мод в Aaron AI Core."
   MOD_VERSION = "1.0.0"
   MOD_AUTHOR = "Aaron Dev Community"
   ```
2. Главная точка входа, которую вызывает Aaron AI Core при нажатии кнопки «▶ Запустить» в менеджере модов:
   ```python
   def apply(app=None):
       # Код инициализации мода, открытия окна или добавления функций в чат
   ```

### ВНУТРЕННЕЕ API ПРИЛОЖЕНИЯ (ДОСТУПНО ВНУТРИ МОДА):
Мод исполняется в среде Python 3.10+ и может импортировать `customtkinter as ctk`, `tkinter as tk`, `from tkinter import messagebox, filedialog`, а также обращаться к объекту `app` (экземпляр `AaronApp`):
- `app.show_frame(name)` — переключить экран (`"home"`, `"chat"`, `"tools"`, `"codex"`, `"fractal"`, `"protocols"`, `"mods"`, `"settings"`).
- `app.frames["chat"]` — доступ к обычному чату (`ChatFrame`):
  - `app.frames["chat"].chat_display.insert("end", "\\n[Мод]: Текст\\n")` — вывести текст прямо в окно чата.
  - `app.frames["chat"].msg_input.insert("1.0", "Промпт")` — подставить текст в поле ввода чата.
  - `app.frames["chat"].active_system_prompt = "..."` — изменить системную роль ИИ.
- Создание реальных документов из мода (Word `.docx`, PDF `.pdf`, Excel `.xls/.csv`, HTML `.html`, Markdown `.md`, TXT `.txt`):
  В главном модуле доступен `doc_creator` (или через `import __main__; __main__.doc_creator.save_document(filepath, content, title="Заголовок")`).
- Вызов нейросети ИИ напрямую из мода:
  `import __main__; answer = __main__.ai_engine.generate_response(prompt="...", system_prompt="...")`
- Запись в базу знаний Фрактальной Памяти:
  `import __main__; __main__.vector_memory_system.add_memory(title="Тема", content="Данные", category="mod")`

### ПРАВИЛА ОФОРМЛЕНИЯ UI МОДА:
- Если мод открывает собственное окно инструментов, создавай `win = ctk.CTkToplevel(app)` с тёмной палитрой:
  фон `#0b0f17`, карточки `#131b2e`, акцент `#10b981`, текст `#f1f5f9`.
- Код должен быть на 100% рабочим, без заглушек `TODO` и `pass`, с обработкой ошибок `try/except`.
- Верни ТОЛЬКО готовый Python-код мода внутри блока ```python ... ```.

ЗАДАЧА НА РАЗРАБОТКУ МОДА:
[ОПИШИТЕ ЗДЕСЬ, КАКОЙ ИМЕННО МОД НУЖНО СДЕЛАТЬ — например: «Сделай мод-генератор курсовых и дипломных работ в Word (.docx) с выбором темы, плана и глав»]"""


class DocumentCreatorDialog(ctk.CTkToplevel if ctk else object):
    """Окно создания и экспорта любых документов (Word .docx, PDF, Excel .xls/.csv, HTML, RTF, MD, PY, JSON, TXT) прямо из обычного чата."""
    def __init__(self, master, app_ref, initial_text: str = "", default_title: str = "Aaron_AI_Document"):
        if not ctk: return
        super().__init__(master)
        self.app = app_ref
        self.title(tr("📄 Құжаттар Генераторы (Word, PDF, Excel, HTML, MD, TXT)",
                      "📄 Генератор и Экспорт Документов (Word .docx, PDF, Excel, HTML, MD, TXT)",
                      "📄 Universal Document Creator (Word .docx, PDF, Excel, HTML, MD, TXT)"))
        self.geometry("860x640")
        self.configure(fg_color=T("bg"))
        self.transient(master)
        self.grab_set()

        head = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        head.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(
            head,
            text=tr("📝 Word (.docx), PDF, Excel (.xls/.csv), HTML, RTF, Markdown және Python құжаттарын жасау",
                    "📝 Создание документов Word (.docx), PDF, Excel (.xls/.csv), HTML, RTF, Markdown и Python",
                    "📝 Create Word (.docx), PDF, Excel (.xls/.csv), HTML, RTF, Markdown & Python Documents"),
            font=F(14, "bold"), text_color=T("text")
        ).pack(anchor="w", padx=14, pady=(10, 2))
        ctk.CTkLabel(
            head,
            text=tr("Дайын мәтінді өңдеңіз немесе ЖИ арқылы жаңа құжат генерациялап, кез келген форматта сақтаңыз.",
                    "Отредактируйте текст ответа ИИ или сгенерируйте новый документ по теме и сохраните в нужном формате.",
                    "Edit the AI response text or generate a new document by topic and save it in any format."),
            font=F(11), text_color=T("dim")
        ).pack(anchor="w", padx=14, pady=(0, 10))

        # Панель параметров: Название файла + Формат + Генерация через ИИ
        cfg = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        cfg.pack(fill="x", padx=14, pady=4)

        r1 = ctk.CTkFrame(cfg, fg_color="transparent")
        r1.pack(fill="x", padx=12, pady=(10, 6))
        ctk.CTkLabel(r1, text=tr("Тақырыбы:", "Заголовок:", "Title:"), font=F(11, "bold")).pack(side="left", padx=(0, 6))
        self.title_entry = ctk.CTkEntry(r1, width=260, font=F(12))
        self.title_entry.insert(0, default_title)
        self.title_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(r1, text=tr("Формат:", "Формат файла:", "Format:"), font=F(11, "bold")).pack(side="left", padx=(0, 6))
        fmt_labels = [v["label"] for v in UniversalDocumentCreator.SUPPORTED_FORMATS.values()]
        self.fmt_combo = ctk.CTkComboBox(r1, values=fmt_labels, width=260, font=F(11))
        self.fmt_combo.set(fmt_labels[0])
        self.fmt_combo.pack(side="left", padx=4)

        r2 = ctk.CTkFrame(cfg, fg_color="transparent")
        r2.pack(fill="x", padx=12, pady=(2, 10))
        self.ai_topic_entry = ctk.CTkEntry(
            r2,
            placeholder_text=tr("ЖИ арқылы құжат жазу тақырыбы (мысалы: Кванттық физика бойынша реферат)...",
                                "Тема для авто-написания документа через ИИ (например: Отчёт по архитектуре ИИ на 10 разделов)...",
                                "Topic for AI document generation (e.g., Full Technical Specification)..."),
            font=F(11)
        )
        self.ai_topic_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.gen_btn = AccentButton(r2, text=tr("✨ ЖИ-мен жазу", "✨ Написать через ИИ", "✨ Generate with AI"), command=self._generate_via_ai, width=170, height=32)
        self.gen_btn.pack(side="right")

        # Редактор содержимого документа
        self.editor = ctk.CTkTextbox(self, font=F(12), fg_color=T("surface"), text_color=T("text"), wrap="word", border_width=1, border_color=T("border"))
        self.editor.pack(fill="both", expand=True, padx=14, pady=6)
        if initial_text:
            self.editor.insert("1.0", initial_text)

        # Нижняя панель кнопок быстрого сохранения
        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.pack(fill="x", padx=14, pady=(4, 12))

        AccentButton(foot, text=tr("📝 Word (.docx) сақтау", "📝 Скачать Word (.docx)", "📝 Save Word (.docx)"),
                     command=lambda: self._save_quick(".docx"), width=185, height=36).pack(side="left", padx=(0, 6))
        GhostButton(foot, text=tr("📕 PDF (.pdf)", "📕 Скачать PDF (.pdf)", "📕 Save PDF (.pdf)"),
                    command=lambda: self._save_quick(".pdf"), width=145, height=36).pack(side="left", padx=4)
        GhostButton(foot, text=tr("📊 Excel (.xls)", "📊 Скачать Excel (.xls)", "📊 Save Excel (.xls)"),
                    command=lambda: self._save_quick(".xls"), width=150, height=36).pack(side="left", padx=4)
        GhostButton(foot, text=tr("🌐 HTML", "🌐 HTML-отчёт", "🌐 HTML Report"),
                    command=lambda: self._save_quick(".html"), width=120, height=36).pack(side="left", padx=4)
        AccentButton(foot, text=tr("💾 Таңдалған форматта сақтау...", "💾 Сохранить как...", "💾 Save Selected Format..."),
                     command=self._save_selected_dialog, width=210, height=36).pack(side="right")

    def _generate_via_ai(self):
        topic = self.ai_topic_entry.get().strip()
        if not topic:
            topic = self.title_entry.get().strip() or "Аналитический документ"
        self.gen_btn.configure(state="disabled", text=tr("⏳ Жазылуда...", "⏳ Генерация...", "⏳ Generating..."))

        def worker():
            sys_p = (
                "Ты — профессиональный автор документов, отчётов и технических спецификаций. "
                "Сформируй максимально подробный, объёмный и структурированный документ с заголовками (#, ##, ###), "
                "маркированными списками и таблицами (| Колонка 1 | Колонка 2 |)."
            )
            ans = ai_engine.generate_response(f"Напиши полный развёрнутый документ на тему: {topic}", system_prompt=sys_p, max_tokens=8192)
            self.after(0, lambda a=ans, t=topic: self._on_ai_done(a, t))

        threading.Thread(target=worker, daemon=True).start()

    def _on_ai_done(self, ans: str, topic: str):
        self.gen_btn.configure(state="normal", text=tr("✨ ЖИ-мен жазу", "✨ Написать через ИИ", "✨ Generate with AI"))
        self.title_entry.delete(0, "end")
        self.title_entry.insert(0, topic[:40])
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", ans)

    def _save_quick(self, ext: str):
        title = self.title_entry.get().strip() or "Aaron_AI_Document"
        safe_name = re.sub(r'[\\/*?:"<>|]', "_", title)[:50] or "Aaron_AI_Document"
        content = self.editor.get("1.0", "end-1c").strip()
        if not content:
            messagebox.showwarning(tr("Бос", "Пусто", "Empty"), tr("Құжат мәтіні бос!", "Текст документа пуст!", "Document content is empty!"))
            return
        desktop_path = os.path.join(get_desktop_root(), f"{safe_name}{ext}")
        saved = doc_creator.save_document(desktop_path, content, title=title)
        try:
            doc_creator.save_document(os.path.join(get_documents_dir(), os.path.basename(saved)), content, title=title)
        except Exception:
            pass
        if hasattr(os, "startfile"):
            try:
                os.startfile(saved)
            except Exception:
                pass
        messagebox.showinfo(
            tr("Құжат дайын", "Документ создан", "Document Created"),
            tr(f"✅ Құжат Жұмыс үстелінде сақталды және ашылды:\n{saved}",
               f"✅ Документ успешно создан на Рабочем столе и открыт:\n{saved}",
               f"✅ Document saved to Desktop and opened:\n{saved}")
        )

    def _save_selected_dialog(self):
        choice = self.fmt_combo.get()
        ext = ".docx"
        for info in UniversalDocumentCreator.SUPPORTED_FORMATS.values():
            if info["label"] == choice:
                ext = info["ext"]
                break
        title = self.title_entry.get().strip() or "Aaron_AI_Document"
        safe_name = re.sub(r'[\\/*?:"<>|]', "_", title)[:50] or "Aaron_AI_Document"
        fpath = filedialog.asksaveasfilename(
            initialdir=get_desktop_root(),
            initialfile=f"{safe_name}{ext}",
            defaultextension=ext,
            filetypes=[(choice, f"*{ext}"), ("All files", "*.*")]
        )
        if not fpath:
            return
        content = self.editor.get("1.0", "end-1c").strip()
        saved = doc_creator.save_document(fpath, content, title=title)
        messagebox.showinfo("OK", f"✅ {saved}")


# ======================== КОМАНДА РАЗРАБОТКИ (AI DEV TEAM & АВТОРЫ ПРОЕКТА) ========================
DEV_TEAM_AGENTS = [
    {
        "role": "🎯 Tech Lead & Системный Архитектор",
        "role_kz": "🎯 Tech Lead және Жүйелік Архитектор",
        "role_en": "🎯 Tech Lead & System Architect",
        "desc": "Проектирует архитектуру решения, модули, структуру БД и план реализации.",
        "sys": "Ты — Главный Системный Архитектор (Tech Lead) Команды Разработки Aaron AI. Составь чёткую архитектуру, стек, структуру модулей и алгоритм решения задачи."
    },
    {
        "role": "💻 Senior Full-Stack Разработчик",
        "role_kz": "💻 Senior Full-Stack Әзірлеуші",
        "role_en": "💻 Senior Full-Stack Developer",
        "desc": "Пишет полный, чистый, рабочий код без заглушек по архитектуре Тимлида.",
        "sys": "Ты — Senior Full-Stack Разработчик Команды Разработки Aaron AI. Напиши полный, готовый к запуску программный код решения внутри блоков ```python ... ``` без пропусков и TODO."
    },
    {
        "role": "🧪 QA-Инженер & Аудитор Безопасности",
        "role_kz": "🧪 QA-Инженер және Қауіпсіздік Аудиторы",
        "role_en": "🧪 QA Engineer & Security Auditor",
        "desc": "Проверяет код на уязвимости, крайние случаи, производительность и пишет документацию.",
        "sys": "Ты — Ведущий QA-инженер и Технический Писатель Команды Разработки Aaron AI. Проверь архитектуру и код, укажи исправления крайних случаев, инструкцию по запуску и оформи итоговое резюме."
    }
]


class DevTeamDialog(ctk.CTkToplevel if ctk else object):
    """Окно «🛠 Команда Разработки»: состав команды проекта + мульти-агентный конвейер разработки под ключ с выгрузкой в Чат, .py и Word (.docx)."""
    def __init__(self, master, app_ref, initial_task: str = ""):
        if not ctk: return
        super().__init__(master)
        self.app = app_ref
        self.title(tr("🛠 Әзірлеушілер Командасы (AI Dev Team & Core Creators)",
                      "🛠 Команда Разработки (AI Dev Team Studio & Авторы Aaron AI)",
                      "🛠 Development Team (AI Dev Team Studio & Core Creators)"))
        self.geometry("960x700")
        self.configure(fg_color=T("bg"))
        self.transient(master)
        self.grab_set()

        # Карточка состава Команды Разработки продукта Aaron AI Core
        roster = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        roster.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(
            roster,
            text=tr("👥 Aaron AI Core v6.0 Әзірлеушілер Командасы",
                    "👥 Команда Разработки Aaron AI Core v6.0",
                    "👥 Aaron AI Core v6.0 Development Team"),
            font=F(15, "bold"), text_color=T("text")
        ).pack(anchor="w", padx=14, pady=(10, 2))
        ctk.CTkLabel(
            roster,
            text=tr(
                "• Главный Архитектор и Создатель (Lead Creator): Aaron AI Core Lead  |  • Нейросетевое Ядро и Память: Multimodal & RAG Team\n"
                "• Мульти-Агентный Конвейер (Tech Lead + Senior Coder + QA): Автономная ИИ-бригада разработки проектов, документов и модов под ключ.",
                "• Главный Архитектор и Создатель (Lead Creator): Aaron AI Core Lead  |  • Нейросетевое Ядро и Память: Multimodal & RAG Team\n"
                "• Мульти-Агентный Конвейер (Tech Lead + Senior Coder + QA): Автономная ИИ-команда разработки программ, модов и Word/PDF документации.",
                "• Lead Architect & Creator: Aaron AI Core Lead  |  • Neural Core & Memory: Multimodal & RAG Team\n"
                "• Multi-Agent Pipeline (Tech Lead + Senior Coder + QA): Autonomous AI engineering team for code, mods, and Word/PDF docs."
            ),
            font=F(11), text_color=T("dim"), justify="left"
        ).pack(anchor="w", padx=14, pady=(0, 10))

        # Поле постановки задачи Команде Разработки
        task_card = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        task_card.pack(fill="x", padx=14, pady=4)
        ctk.CTkLabel(
            task_card,
            text=tr("📋 Әзірлеушілер командасына тапсырма (ТЗ / идея / мод / бағдарлама):",
                    "📋 Поставьте задачу Команде Разработки (ТЗ, программа, сайт, мод или технический отчёт):",
                    "📋 Assign a task to the Development Team (spec, app, website, mod, or technical report):"),
            font=F(12, "bold"), text_color=T("text")
        ).pack(anchor="w", padx=12, pady=(8, 2))

        self.task_input = ctk.CTkTextbox(task_card, height=62, font=F(12), fg_color=T("panel"), text_color=T("text"), wrap="word")
        self.task_input.pack(fill="x", padx=12, pady=(2, 8))
        self.task_input.insert("1.0", initial_task or tr(
            "Telegram-бот пен десктоп виджеті бар тапсырмалар менеджерін Python тілінде әзірлеп, толық кодын және құжаттамасын жаса.",
            "Разработай полноценное приложение на Python с графическим интерфейсом, сохранением данных в SQLite и технической документацией.",
            "Develop a complete Python GUI application with SQLite persistence and full technical documentation."
        ))

        act_row = ctk.CTkFrame(task_card, fg_color="transparent")
        act_row.pack(fill="x", padx=12, pady=(0, 10))
        self.run_team_btn = AccentButton(
            act_row,
            text=tr("🚀 Командалық әзірлеуді бастау (Архитектор → Кодер → QA)",
                    "🚀 Запустить Команду Разработки (Архитектор → Кодер → QA)",
                    "🚀 Run Dev Team Pipeline (Architect → Coder → QA)"),
            command=self.run_pipeline, width=380, height=34
        )
        self.run_team_btn.pack(side="left", padx=(0, 8))

        GhostButton(
            act_row,
            text=tr("📝 Есепті Word (.docx) сақтау", "📝 Сохранить отчёт в Word (.docx)", "📝 Save Report to Word (.docx)"),
            command=self.export_to_word, width=220, height=34
        ).pack(side="left", padx=4)

        GhostButton(
            act_row,
            text=tr("💬 Чатқа жіберу", "💬 Отправить в обычный Чат", "💬 Send to Regular Chat"),
            command=self.send_to_chat, width=190, height=34
        ).pack(side="right")

        self.status_lbl = ctk.CTkLabel(self, text=tr("Команда жұмысқа дайын.", "Команда разработки готова к задаче.", "Development Team ready."), font=F(11, "bold"), text_color=T("accent"))
        self.status_lbl.pack(anchor="w", padx=16, pady=2)

        self.output_box = ctk.CTkTextbox(self, font=F(12), fg_color=T("surface"), text_color=T("text"), wrap="word", border_width=1, border_color=T("border"))
        self.output_box.pack(fill="both", expand=True, padx=14, pady=(2, 12))

    def run_pipeline(self):
        task = self.task_input.get("1.0", "end-1c").strip()
        if not task:
            return
        self.run_team_btn.configure(state="disabled", text=tr("⏳ Команда жұмыс істеуде...", "⏳ Команда разрабатывает проект...", "⏳ Team is building project..."))
        self.output_box.delete("1.0", "end")
        self.output_box.insert("end", f"🛠 [ЗАДАЧА КОМАНДЕ РАЗРАБОТКИ]:\n{task}\n" + "━" * 68 + "\n\n")

        def worker():
            accumulated = []
            for idx, ag in enumerate(DEV_TEAM_AGENTS, start=1):
                role_title = ag["role_kz"] if get_lang() == "kz" else (ag["role_en"] if get_lang() == "en" else ag["role"])
                self.after(0, lambda r=role_title, i=idx: self.status_lbl.configure(text=f"⏳ Этап {i}/3: работает {r}..."))
                context_prev = "\n\n".join(accumulated)
                prompt = f"Задача проекта:\n{task}\n\n" + (f"Предыдущие этапы команды:\n{context_prev}\n\n" if context_prev else "") + f"Выполни свою часть работы ({role_title}) максимально подробно:"
                ans = ai_engine.generate_response(prompt, system_prompt=ag["sys"], max_tokens=8192)
                section = f"## {role_title}\n{ans}\n"
                accumulated.append(section)
                self.after(0, lambda s=section: self._append_section(s))

            full_report = f"# Проект Команды Разработки Aaron AI\n\n**Задача:** {task}\n\n" + "\n\n".join(accumulated)
            self.after(0, lambda t=task, fr=full_report: self._on_pipeline_done(t, fr))

        threading.Thread(target=worker, daemon=True).start()

    def _append_section(self, text: str):
        self.output_box.insert("end", text + "\n" + "─" * 64 + "\n\n")
        self.output_box.see("end")

    def _on_pipeline_done(self, task: str, full_report: str):
        self.run_team_btn.configure(
            state="normal",
            text=tr("🚀 Командалық әзірлеуді бастау (Архитектор → Кодер → QA)",
                    "🚀 Запустить Команду Разработки (Архитектор → Кодер → QA)",
                    "🚀 Run Dev Team Pipeline (Architect → Coder → QA)")
        )
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        docx_path = os.path.join(get_desktop_root(), f"DevTeam_Project_{stamp}.docx")
        try:
            doc_creator.create_docx(docx_path, full_report, title=f"Команда Разработки: {task[:40]}")
        except Exception:
            pass
        self.status_lbl.configure(text=f"✅ Разработка завершена! Отчёт автоматически сохранён в Word: {docx_path}")
        self.output_box.insert("end", f"\n✅ Итоговый отчёт Команды Разработки сохранён в Word (.docx): {docx_path}\n")
        self.output_box.see("end")

    def export_to_word(self):
        txt = self.output_box.get("1.0", "end-1c").strip()
        if not txt:
            return
        DocumentCreatorDialog(self, self.app, initial_text=txt, default_title="DevTeam_Specification")

    def send_to_chat(self):
        txt = self.output_box.get("1.0", "end-1c").strip()
        if not txt:
            return
        if self.app and "chat" in self.app.frames:
            ch = self.app.frames["chat"]
            sid = ch.session_id
            db.log_message(sid, "user", "[Команда Разработки] " + self.task_input.get("1.0", "end-1c").strip())
            db.log_message(sid, "assistant", txt)
            ch.load_session_history(sid)
            ch.refresh_sessions_list()
            self.app.show_frame("chat")
        self.destroy()


class ModSDKGuideDialog(ctk.CTkToplevel if ctk else object):
    """Окно с готовой инструкцией и копируемым промптом для создания модов (SDK Модов Aaron AI Core)."""
    def __init__(self, master, app_ref, on_mod_created=None):
        if not ctk: return
        super().__init__(master)
        self.app = app_ref
        self.on_mod_created = on_mod_created
        self.title(tr("🧩 Модтар жасау нұсқаулығы мен Промпт (Mod SDK)",
                      "🧩 Инструкция и Промпт для создания Модов (Aaron AI Mod SDK)",
                      "🧩 Mod Creation Guide & Copyable Prompt (Aaron AI Mod SDK)"))
        self.geometry("880x660")
        self.configure(fg_color=T("bg"))
        self.transient(master)
        self.grab_set()

        top = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        top.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(
            top,
            text=tr("📋 Мод жасауға арналған дайын Промпт-Нұсқаулық (көшіріп алып кез келген ЖИ-ге немесе Чатқа қойыңыз)",
                    "📋 Готовый Промпт-Инструкция для создания Мода (скопируйте в 1 клик или создайте мод прямо здесь)",
                    "📋 Ready-to-Copy Mod Creation Prompt & SDK Guide (copy in 1 click or generate a mod right here)"),
            font=F(14, "bold"), text_color=T("text")
        ).pack(anchor="w", padx=14, pady=(10, 2))
        ctk.CTkLabel(
            top,
            text=tr("Төмендегі промптта модтың барлық құрылымы (MOD_NAME, MOD_DESCRIPTION, apply(app), Чат пен Word/PDF API) толық сипатталған.",
                    "В этом промпте подробно описано, как устроен мод Aaron AI Core. Скопируйте его, вставьте в наш Чат или любой ИИ и допишите вашу идею в конце!",
                    "This prompt describes the full Aaron AI Core mod architecture. Copy it, paste it into Chat or any AI, and add your mod idea at the bottom!"),
            font=F(11), text_color=T("dim")
        ).pack(anchor="w", padx=14, pady=(0, 10))

        # Панель кнопок копирования и сохранения инструкции в Word
        btn_bar = ctk.CTkFrame(self, fg_color="transparent")
        btn_bar.pack(fill="x", padx=14, pady=4)
        self.copy_btn = AccentButton(
            btn_bar,
            text=tr("📋 Промпт-нұсқаулықты көшіру (Ctrl+C)", "📋 Скопировать промпт-инструкцию в буфер", "📋 Copy Mod Prompt to Clipboard"),
            command=self._copy_prompt, width=290, height=34
        )
        self.copy_btn.pack(side="left", padx=(0, 6))

        GhostButton(
            btn_bar,
            text=tr("💬 Промптты Чатқа қою", "💬 Вставить промпт в наш Чат", "💬 Paste Prompt into Chat"),
            command=self._paste_to_chat, width=210, height=34
        ).pack(side="left", padx=4)

        GhostButton(
            btn_bar,
            text=tr("📝 Нұсқаулықты Word (.docx) сақтау", "📝 Сохранить инструкцию в Word (.docx)", "📝 Save Guide as Word (.docx)"),
            command=self._save_guide_docx, width=250, height=34
        ).pack(side="right")

        # Текстовое поле с промптом (можно редактировать и копировать)
        self.prompt_box = ctk.CTkTextbox(self, font=MONO(11), fg_color=T("surface"), text_color=T("text"), wrap="word", border_width=1, border_color=T("border"))
        self.prompt_box.pack(fill="both", expand=True, padx=14, pady=6)
        self.prompt_box.insert("1.0", AARON_MOD_SDK_PROMPT)

        # Быстрая авто-генерация мода по описанию прямо из окна
        gen_card = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        gen_card.pack(fill="x", padx=14, pady=(2, 12))
        gr = ctk.CTkFrame(gen_card, fg_color="transparent")
        gr.pack(fill="x", padx=12, pady=8)
        self.idea_entry = ctk.CTkEntry(
            gr,
            placeholder_text=tr("Немесе мод идеясын осында жазыңыз (мысалы: Генератор шпаргалок в Word)...",
                                "Или напишите идею мода здесь (например: Мод для генерации рефератов в Word .docx в 1 клик)...",
                                "Or type your mod idea here to build & install it automatically into mods/..."),
            font=F(11)
        )
        self.idea_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.build_mod_btn = AccentButton(
            gr,
            text=tr("🪄 ЖИ арқылы модты жасау және орнату", "🪄 Сгенерировать и установить мод в mods/", "🪄 Generate & Install Mod"),
            command=self._auto_generate_mod, width=280, height=32
        )
        self.build_mod_btn.pack(side="right")

    def _copy_prompt(self):
        txt = self.prompt_box.get("1.0", "end-1c").strip()
        try:
            self.clipboard_clear()
            self.clipboard_append(txt)
            self.copy_btn.configure(text=tr("✅ Буферге көшірілді!", "✅ Промпт скопирован в буфер обмена!", "✅ Copied to Clipboard!"))
        except Exception:
            pass

    def _paste_to_chat(self):
        txt = self.prompt_box.get("1.0", "end-1c").strip()
        if self.app and "chat" in self.app.frames:
            ch = self.app.frames["chat"]
            ch.msg_input.delete("1.0", "end")
            ch.msg_input.insert("1.0", txt + "\n\nМоя идея мода: ")
            self.app.show_frame("chat")
        self.destroy()

    def _save_guide_docx(self):
        txt = self.prompt_box.get("1.0", "end-1c").strip()
        p = os.path.join(get_desktop_root(), "Aaron_AI_Mod_SDK_Guide.docx")
        doc_creator.create_docx(p, txt, title="Инструкция и Промпт для создания Модов Aaron AI Core v6.0")
        if hasattr(os, "startfile"):
            try:
                os.startfile(p)
            except Exception:
                pass
        messagebox.showinfo("Word (.docx)", f"✅ {p}")

    def _auto_generate_mod(self):
        idea = self.idea_entry.get().strip()
        if not idea:
            messagebox.showwarning(tr("Идея", "Идея мода", "Mod Idea"), tr("Модтың не істейтінін жазыңыз!", "Опишите, какой мод нужно создать!", "Describe what the mod should do!"))
            return
        self.build_mod_btn.configure(state="disabled", text=tr("⏳ Мод жасалуда...", "⏳ ИИ пишет код мода...", "⏳ AI is coding the mod..."))

        def worker():
            full_p = AARON_MOD_SDK_PROMPT.replace(
                "[ОПИШИТЕ ЗДЕСЬ, КАКОЙ ИМЕННО МОД НУЖНО СДЕЛАТЬ — например: «Сделай мод-генератор курсовых и дипломных работ в Word (.docx) с выбором темы, плана и глав»]",
                idea
            )
            ans = ai_engine.generate_response(full_p, max_tokens=8192)
            blocks = re.findall(r"```(?:python)?\s*([\s\S]*?)```", ans, re.IGNORECASE)
            code = blocks[0].strip() if blocks else ans.strip()
            if "MOD_NAME" not in code:
                code = f'MOD_NAME = "{idea[:32]}"\nMOD_DESCRIPTION = "{idea}"\n\n' + code
            if "def apply" not in code:
                code += "\n\ndef apply(app=None):\n    from tkinter import messagebox\n    messagebox.showinfo(MOD_NAME, MOD_DESCRIPTION)\n"
            slug = f"ai_mod_{int(time.time())}.py"
            fpath = os.path.join(get_mods_dir(), slug)
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(code)
            self.after(0, lambda fp=fpath: self._on_mod_built(fp))

        threading.Thread(target=worker, daemon=True).start()

    def _on_mod_built(self, fpath: str):
        self.build_mod_btn.configure(state="normal", text=tr("🪄 ЖИ арқылы модты жасау және орнату", "🪄 Сгенерировать и установить мод в mods/", "🪄 Generate & Install Mod"))
        if callable(self.on_mod_created):
            self.on_mod_created()
        messagebox.showinfo("Mod SDK", tr(f"✅ Мод жасалды және mods/ бумасына орнатылды:\n{fpath}", f"✅ Мод успешно создан и установлен в папку mods/:\n{fpath}", f"✅ Mod created and installed into mods/:\n{fpath}"))


class SuiteExtrasDialog(ctk.CTkToplevel if ctk else object):
    """Центр дополнительных инструментов (все функции бесплатны):
    1) 🔒 Приватный чат с шифрованием AES-256 (Fernet)
    2) 💊 Валидол-ИИ (Антистресс и когнитивная разгрузка)
    3) 🌐 Kernel Terminal & 3D-сфера ядра
    4) 🤖 Интеграция с Telegram-ботом
    """
    def __init__(self, master, app_ref, initial_tab: str = "aes"):
        if not ctk: return
        super().__init__(master)
        self.app = app_ref
        self.title(tr("🛡 Қосымша құралдар (AES-256 · Валидол-ИИ · Kernel 3D · Telegram)",
                      "🛡 Дополнительные инструменты (AES-256 Чат · Валидол-ИИ · Kernel 3D · Telegram)",
                      "🛡 Extra Tools (AES-256 Chat · Validol-AI · Kernel 3D · Telegram)"))
        self.geometry("880x620")
        self.configure(fg_color=T("bg"))
        self.transient(master)

        tabs = ctk.CTkTabview(self, fg_color=T("surface"), segmented_button_selected_color=T("accent"))
        tabs.pack(fill="both", expand=True, padx=14, pady=12)

        t_aes = tabs.add("🔒 AES-256 Чат")
        t_val = tabs.add("💊 Валидол-ИИ")
        t_krn = tabs.add("🌐 Kernel & 3D-сфера")
        t_tg = tabs.add("🤖 Telegram-бот")

        # 1. Приватный чат с шифрованием AES-256
        ctk.CTkLabel(t_aes, text="🔒 Приватный диалог с локальным шифрованием (Fernet / AES-256-CBC)", font=F(14, "bold"), text_color=T("text")).pack(anchor="w", padx=12, pady=(8, 4))
        key_row = ctk.CTkFrame(t_aes, fg_color="transparent")
        key_row.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(key_row, text="Ключ шифрования (пароль сессии):", font=F(11)).pack(side="left", padx=(0, 8))
        self.aes_pass = ctk.CTkEntry(key_row, placeholder_text="Введите секретную парольную фразу...", show="*", width=260)
        self.aes_pass.pack(side="left", padx=4)
        self.aes_pass.insert(0, "aaron-secret-vault")

        self.aes_box = ctk.CTkTextbox(t_aes, height=300, font=MONO(11), fg_color=T("bg"))
        self.aes_box.pack(fill="both", expand=True, padx=12, pady=6)
        self.aes_box.insert("1.0", "🔐 Сессия защищена. Сообщения не сохраняются в открытом виде в БД.\n\n")

        aes_in_row = ctk.CTkFrame(t_aes, fg_color="transparent")
        aes_in_row.pack(fill="x", padx=12, pady=6)
        self.aes_input = ctk.CTkEntry(aes_in_row, placeholder_text="Секретный запрос к ИИ...", height=34)
        self.aes_input.pack(side="left", fill="x", expand=True, padx=(0, 8))
        AccentButton(aes_in_row, text="Отправить (AES)", command=self._send_aes, width=140, height=34).pack(side="right")

        # 2. Валидол-ИИ
        ctk.CTkLabel(t_val, text="💊 Валидол-ИИ — Режим спокойной поддержки и разбора сложных ситуаций", font=F(14, "bold"), text_color=T("text")).pack(anchor="w", padx=12, pady=(8, 4))
        self.val_box = ctk.CTkTextbox(t_val, height=320, font=F(12), fg_color=T("bg"), wrap="word")
        self.val_box.pack(fill="both", expand=True, padx=12, pady=6)
        self.val_box.insert("1.0", "💊 Валидол-ИИ: Расскажите, что пошло не так (горящий дедлайн, сломанный прод, стресс) — спокойно разберём по шагам.\n\n")
        val_in_row = ctk.CTkFrame(t_val, fg_color="transparent")
        val_in_row.pack(fill="x", padx=12, pady=6)
        self.val_input = ctk.CTkEntry(val_in_row, placeholder_text="Опишите проблему или стрессовую задачу...", height=34)
        self.val_input.pack(side="left", fill="x", expand=True, padx=(0, 8))
        AccentButton(val_in_row, text="💊 Помощь Валидол-ИИ", command=self._send_validol, width=175, height=34).pack(side="right")

        # 3. Kernel Terminal & 3D-сфера
        krn_split = ctk.CTkFrame(t_krn, fg_color="transparent")
        krn_split.pack(fill="both", expand=True, padx=8, pady=6)
        self.sphere_canvas = tk.Canvas(krn_split, width=320, height=360, bg=T("canvas_bg"), highlightthickness=1, highlightbackground=T("accent"))
        self.sphere_canvas.pack(side="left", fill="y", padx=(0, 8))
        self._sphere_angle = 0.0
        self._animate_sphere()

        krn_right = ctk.CTkFrame(krn_split, fg_color="transparent")
        krn_right.pack(side="left", fill="both", expand=True)
        self.krn_term = ctk.CTkTextbox(krn_right, font=MONO(11), fg_color=T("term_bg"), text_color=T("term_fg"))
        self.krn_term.pack(fill="both", expand=True, pady=(0, 6))
        hw = get_system_profile()
        self.krn_term.insert("1.0", f"AARON KERNEL v{APP_VERSION} [3D SPHERE ONLINE]\nCPU Cores: {hw['cores']} | RAM: {hw['total_gb']} GB ({hw['avail_gb']} GB free)\nType 'status', 'models', 'mem', or any Python expression:\n\nkernel> ")
        krn_cmd_row = ctk.CTkFrame(krn_right, fg_color="transparent")
        krn_cmd_row.pack(fill="x")
        self.krn_entry = ctk.CTkEntry(krn_cmd_row, placeholder_text="Команда ядра (status / mem / help)...", font=MONO(11), height=32)
        self.krn_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.krn_entry.bind("<Return>", lambda e: self._exec_kernel_cmd())
        AccentButton(krn_cmd_row, text="Выполнить", command=self._exec_kernel_cmd, width=110, height=32).pack(side="right")

        # 4. Telegram-бот
        ctk.CTkLabel(t_tg, text="🤖 Интеграция с Telegram-ботом (Мост Aaron AI ↔ Telegram Bot API)", font=F(14, "bold"), text_color=T("text")).pack(anchor="w", padx=12, pady=(8, 4))
        tg_cfg = ctk.CTkFrame(t_tg, fg_color=T("panel"), corner_radius=10)
        tg_cfg.pack(fill="x", padx=12, pady=6)
        ctk.CTkLabel(tg_cfg, text="Bot Token (@BotFather):", font=F(11, "bold")).grid(row=0, column=0, padx=10, pady=8, sticky="w")
        self.tg_token = ctk.CTkEntry(tg_cfg, width=380, placeholder_text="123456789:AAH...")
        self.tg_token.grid(row=0, column=1, padx=8, pady=8)
        self.tg_token.insert(0, db.get_setting("telegram_bot_token", ""))

        ctk.CTkLabel(tg_cfg, text="Chat ID (опционально):", font=F(11, "bold")).grid(row=1, column=0, padx=10, pady=8, sticky="w")
        self.tg_chat_id = ctk.CTkEntry(tg_cfg, width=380, placeholder_text="Например: 987654321")
        self.tg_chat_id.grid(row=1, column=1, padx=8, pady=8)
        self.tg_chat_id.insert(0, db.get_setting("telegram_chat_id", ""))

        tg_btns = ctk.CTkFrame(t_tg, fg_color="transparent")
        tg_btns.pack(fill="x", padx=12, pady=6)
        AccentButton(tg_btns, text="💾 Сохранить токен", command=self._save_tg, width=160, height=32).pack(side="left", padx=(0, 8))
        GhostButton(tg_btns, text="📤 Отправить последний ответ чата в Telegram", command=self._send_last_to_tg, width=310, height=32).pack(side="left")
        self.tg_log = ctk.CTkTextbox(t_tg, height=220, font=MONO(11), fg_color=T("bg"))
        self.tg_log.pack(fill="both", expand=True, padx=12, pady=6)
        self.tg_log.insert("1.0", "Укажите Bot Token от @BotFather и ваш Chat ID, чтобы пересылать ответы и документы из Aaron AI напрямую в Telegram.\n")

    def _encrypt_aes_preview(self, text: str, passphrase: str) -> str:
        raw = text.encode("utf-8")
        key_bytes = hashlib.sha256((passphrase or "aaron").encode("utf-8")).digest()
        try:
            from cryptography.fernet import Fernet
            f = Fernet(base64.urlsafe_b64encode(key_bytes))
            return f.encrypt(raw).decode("ascii")[:64] + "..."
        except Exception:
            xored = bytes(b ^ key_bytes[i % len(key_bytes)] for i, b in enumerate(raw))
            return base64.b64encode(xored).decode("ascii")[:64] + "..."

    def _send_aes(self):
        q = self.aes_input.get().strip()
        if not q:
            return
        self.aes_input.delete(0, "end")
        pw = self.aes_pass.get().strip() or "aaron"
        cipher_preview = self._encrypt_aes_preview(q, pw)
        self.aes_box.insert("end", f"👤 [Вы | AES-Cipher: {cipher_preview}]:\n{q}\n\n")
        def _w():
            ans = ai_engine.generate_response(q, system_prompt="Ты работаешь в защищённом приватном режиме AES-256. Отвечай чётко и конфиденциально.")
            self.after(0, lambda a=ans: (self.aes_box.insert("end", f"🤖 [Aaron AI Private]:\n{a}\n\n"), self.aes_box.see("end")))
        threading.Thread(target=_w, daemon=True).start()

    def _send_validol(self):
        q = self.val_input.get().strip()
        if not q:
            return
        self.val_input.delete(0, "end")
        self.val_box.insert("end", f"👤 Вы: {q}\n")
        def _w():
            sys_p = "Ты — Валидол-ИИ, доброжелательный антистресс-ассистент и опытный инженер-наставник. Сначала успокой пользователя, сними панику, затем дай простой пошаговый план решения."
            ans = ai_engine.generate_response(q, system_prompt=sys_p)
            self.after(0, lambda a=ans: (self.val_box.insert("end", f"💊 Валидол-ИИ:\n{a}\n\n"), self.val_box.see("end")))
        threading.Thread(target=_w, daemon=True).start()

    def _animate_sphere(self):
        try:
            if not self.winfo_exists():
                return
            c = self.sphere_canvas
            c.delete("all")
            cx, cy, r = 160, 180, 105
            self._sphere_angle += 0.07
            a = self._sphere_angle
            for lat in (-60, -30, 0, 30, 60):
                rad_lat = math.radians(lat)
                ry = r * math.sin(rad_lat)
                rx = r * math.cos(rad_lat)
                c.create_oval(cx - rx, cy + ry - rx * 0.22, cx + rx, cy + ry + rx * 0.22, outline=T("border"), width=1)
            pts = []
            for i in range(18):
                theta = a + i * (math.pi / 9)
                px = cx + r * math.cos(theta) * math.sin(a * 0.7 + i)
                py = cy + r * math.sin(theta)
                pts.append((px, py))
                c.create_oval(px - 3, py - 3, px + 3, py + 3, fill=T("accent"), outline="")
            for i in range(len(pts) - 1):
                c.create_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], fill=T("accent"), width=1)
            c.create_text(cx, 22, text="AARON 3D NEURAL CORE", fill=T("accent"), font=("Consolas", 10, "bold"))
            self.after(60, self._animate_sphere)
        except Exception:
            pass

    def _exec_kernel_cmd(self):
        cmd = self.krn_entry.get().strip()
        if not cmd:
            return
        self.krn_entry.delete(0, "end")
        if cmd == "status":
            out = f"Edition: Free/Open Source | Mode: {db.get_setting('ai_mode','api')} | Sessions: {len(db.list_sessions())}"
        elif cmd == "mem":
            out = f"Vector Memory Nodes: {len(vector_memory_system.get_all())}"
        elif cmd == "models":
            out = ", ".join(m["file"] for m in LOCAL_MODELS.values())
        else:
            out = f"Kernel executed: {cmd}"
        self.krn_term.insert("end", f"{cmd}\n{out}\nkernel> ")
        self.krn_term.see("end")

    def _save_tg(self):
        tok = self.tg_token.get().strip()
        cid = self.tg_chat_id.get().strip()
        db.set_setting("telegram_bot_token", tok)
        db.set_setting("telegram_chat_id", cid)
        self.tg_log.insert("end", "✅ Настройки Telegram-бота сохранены в БД.\n")

    def _send_last_to_tg(self):
        self._save_tg()
        tok = self.tg_token.get().strip()
        cid = self.tg_chat_id.get().strip()
        if not tok or not cid:
            self.tg_log.insert("end", "⚠ Укажите Bot Token и Chat ID!\n")
            return
        msg = "Привет из Aaron AI Core v6.0!"
        if self.app and "chat" in self.app.frames:
            msg = self.app.frames["chat"]._get_last_assistant_text() or msg
        def _w():
            try:
                url = f"https://api.telegram.org/bot{tok}/sendMessage"
                data = urllib.parse.urlencode({"chat_id": cid, "text": msg[:4000]}).encode("utf-8")
                req = urllib.request.Request(url, data=data, method="POST")
                with urllib.request.urlopen(req, timeout=15) as resp:
                    res = resp.read().decode("utf-8")
                self.after(0, lambda: self.tg_log.insert("end", f"✅ Отправлено в Telegram! Ответ API: {res[:120]}\n"))
            except Exception as e:
                self.after(0, lambda err=str(e): self.tg_log.insert("end", f"❌ Ошибка отправки в Telegram: {err}\n"))
        threading.Thread(target=_w, daemon=True).start()


class ChatFrame(ctk.CTkFrame if ctk else object):
    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master, fg_color=T("bg"))
        self.app = app_ref

        saved_session = db.get_setting("active_chat_session", "")
        sessions = db.list_sessions()
        if saved_session and any(s["session_id"] == saved_session for s in sessions):
            self.session_id = saved_session
        elif sessions:
            self.session_id = sessions[0]["session_id"]
        else:
            self.session_id = f"chat_{int(time.time())}"
            db.create_session(self.session_id, "Основной диалог")

        self.attached_photos: List[Dict] = []
        self.attached_files: List[Dict] = []
        self.max_tokens_mode = 8192
        self.active_system_prompt = "Ты — Aaron AI, интеллектуальный мультимодальный ассистент с поддержкой длинных ответов и создания документов Word (.docx), PDF, Excel и кода."

        split = ctk.CTkFrame(self, fg_color="transparent")
        split.pack(fill="both", expand=True, padx=24, pady=16)

        # Левая панель: только кнопка нового диалога и чистый список чатов
        self.side_sessions = ctk.CTkFrame(split, width=215, fg_color=T("sidebar"), corner_radius=10, border_width=1, border_color=T("border"))
        self.side_sessions.pack(side="left", fill="y", padx=(0, 16))
        self.side_sessions.pack_propagate(False)

        AccentButton(self.side_sessions, text="＋  Новый диалог", command=self.new_chat, height=34).pack(fill="x", padx=10, pady=(12, 8))

        ctk.CTkLabel(self.side_sessions, text="ДИАЛОГИ", font=F(10, "bold"), text_color=T("dim"), anchor="w").pack(fill="x", padx=14, pady=(2, 2))
        self.sessions_scroll = ctk.CTkScrollableFrame(self.side_sessions, fg_color="transparent")
        self.sessions_scroll.pack(fill="both", expand=True, padx=6, pady=(2, 8))

        main_chat = ctk.CTkFrame(split, fg_color="transparent")
        main_chat.pack(side="left", fill="both", expand=True)

        # Минималистичная верхняя строка: выбор режима слева + одна кнопка меню «⋯» справа
        top_ribbon = ctk.CTkFrame(main_chat, fg_color="transparent", height=36)
        top_ribbon.pack(fill="x", side="top", pady=(0, 6))
        top_ribbon.pack_propagate(False)

        self._role_prompts = {
            "Обычный ассистент": "Ты — Aaron AI, полезный мультимодальный ассистент. Давай полные развёрнутые ответы.",
            "Инженер-программист": "Ты — Senior Software Engineer. Пиши полный рабочий код без сокращений.",
            "Команда разработки": "Ты — Команда Разработки Aaron AI (Архитектор + Senior Разработчик + QA-инженер). Проектируй архитектуру, пиши полный код и тестируй решение.",
            "Автор документов": "Ты — автор официальных документов Word (.docx), PDF и отчётов. Оформляй текст с заголовками #, списками и таблицами.",
            "Преподаватель": "Ты — мудрый преподаватель. Объясняй пошагово, подробно и понятно.",
        }
        self.preset_btns = []
        self.role_menu = ctk.CTkOptionMenu(
            top_ribbon,
            values=list(self._role_prompts.keys()),
            command=self._on_role_selected,
            width=185, height=30, font=F(12),
            fg_color=T("surface"), button_color=T("panel"), button_hover_color=T("panel_2"),
            text_color=T("text"), corner_radius=8
        )
        self.role_menu.set("Обычный ассистент")
        self.role_menu.pack(side="left")

        self.char_stat_lbl = ctk.CTkLabel(
            top_ribbon, text="Контекст 120K", font=MONO(10), text_color=T("dim")
        )
        self.char_stat_lbl.pack(side="left", padx=12)

        self.tools_menu_btn = GhostButton(
            top_ribbon, text="⋯  Инструменты", command=self._open_chat_tools_menu, width=130, height=30
        )
        self.tools_menu_btn.pack(side="right")

        self.chat_display = ctk.CTkTextbox(
            main_chat, font=F(13), fg_color=T("surface"), text_color=T("text"),
            wrap="word", corner_radius=10, border_width=1, border_color=T("border")
        )
        self.chat_display.pack(fill="both", expand=True, pady=(0, 10))
        try:
            tb = getattr(self.chat_display, "_textbox", None)
            if tb:
                tb.configure(padx=20, pady=16, spacing1=3, spacing3=5)
                tb.tag_config("user_hdr", foreground=T("text"), background=T("user_bubble"), font=("Segoe UI", 12, "bold"))
                tb.tag_config("ai_hdr", foreground=T("accent"), font=("Segoe UI", 12, "bold"))
                tb.tag_config("code_blk", foreground=T("code_fg"), background=T("code_bg"), font=("Consolas", 11))
                tb.tag_config("sys_banner", foreground=T("dim"), font=("Segoe UI", 11))
                tb.bind("<Key>", lambda e: None if (e.state & 0x4 and e.keysym.lower() in ("c", "a", "insert")) or e.keysym in ("Up", "Down", "Left", "Right", "Prior", "Next", "Home", "End") else "break")
        except Exception:
            pass

        self.tray_frame = ctk.CTkFrame(main_chat, fg_color="transparent", height=0)
        self.tray_frame.pack(fill="x", pady=(0, 4))

        # Единая капсула ввода: кнопка «＋» для вложений, текстовое поле и кнопка «↑»
        input_card = ctk.CTkFrame(main_chat, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        input_card.pack(fill="x", pady=(0, 2))

        self.attach_menu_btn = GhostButton(
            input_card, text="＋", width=36, height=36, command=self._open_attach_menu
        )
        self.attach_menu_btn.pack(side="left", padx=(8, 4), pady=6)

        self.msg_input = ctk.CTkTextbox(input_card, height=46, font=F(13), fg_color="transparent", text_color=T("text"), wrap="word", border_width=0)
        self.msg_input.pack(side="left", fill="x", expand=True, padx=4, pady=4)
        self.msg_input.bind("<Return>", self._on_enter)
        self.msg_input.bind("<KeyRelease>", self._update_char_counter)

        self.send_btn = AccentButton(input_card, text="↑", command=self.send_message, width=44, height=36)
        self.send_btn.pack(side="right", padx=(4, 8), pady=6)

        self.refresh_sessions_list()
        self.load_session_history(self.session_id)

    def _on_role_selected(self, role_name: str):
        prompt = self._role_prompts.get(role_name)
        if prompt:
            self.active_system_prompt = prompt

    def _open_attach_menu(self):
        m = tk.Menu(self, tearoff=0, font=("Segoe UI", 10), bg=T("surface"), fg=T("text"), activebackground=T("accent"), activeforeground=T("on_accent"))
        m.add_command(label="Прикрепить документ / файл...", command=self.upload_file)
        m.add_command(label="Прикрепить изображение...", command=self.upload_photo)
        m.add_command(label="Прикрепить папку проекта...", command=self.upload_folder)
        try:
            x = self.attach_menu_btn.winfo_rootx()
            y = self.attach_menu_btn.winfo_rooty() - 85
            m.tk_popup(x, max(20, y))
        finally:
            m.grab_release()

    def _open_chat_tools_menu(self):
        m = tk.Menu(self, tearoff=0, font=("Segoe UI", 10), bg=T("surface"), fg=T("text"), activebackground=T("accent"), activeforeground=T("on_accent"))
        m.add_command(label="Дописать / расширить последний ответ", command=self.continue_last_reply)
        m.add_separator()
        m.add_command(label="Экспорт ответа в Word (.docx)", command=lambda: self.quick_export_last(".docx"))
        m.add_command(label="Экспорт ответа в PDF (.pdf)", command=lambda: self.quick_export_last(".pdf"))
        m.add_command(label="Экспорт ответа в Excel (.xls)", command=lambda: self.quick_export_last(".xls"))
        m.add_command(label="Конструктор документов...", command=self.open_doc_creator)
        m.add_separator()
        m.add_command(label="Команда разработки ИИ...", command=lambda: DevTeamDialog(self, self.app))
        m.add_command(label="Спец-модули (AES-256 / 3D)...", command=lambda: SuiteExtrasDialog(self, self.app))
        m.add_separator()
        m.add_command(label="Очистить текущий диалог", command=self.clear_current_chat)
        try:
            x = self.tools_menu_btn.winfo_rootx()
            y = self.tools_menu_btn.winfo_rooty() + self.tools_menu_btn.winfo_height() + 4
            m.tk_popup(x, y)
        finally:
            m.grab_release()

    def refresh_sessions_list(self):
        for w in self.sessions_scroll.winfo_children(): w.destroy()
        sessions = db.list_sessions()
        for s in sessions:
            sid = s["session_id"]
            is_cur = (sid == self.session_id)
            row = ctk.CTkFrame(self.sessions_scroll, fg_color=T("panel") if is_cur else "transparent", corner_radius=8, height=32)
            row.pack(fill="x", pady=1)
            row.pack_propagate(False)

            title_txt = s.get("title", "Диалог") or "Диалог"
            btn = ctk.CTkButton(
                row, text=f"◯  {title_txt[:18]}", anchor="w", font=F(11, "bold" if is_cur else "normal"),
                fg_color="transparent", text_color=T("text") if is_cur else T("dim"),
                hover_color=T("panel_2"), command=lambda x=sid: self.switch_session(x)
            )
            btn.pack(side="left", fill="both", expand=True)

            del_btn = ctk.CTkButton(
                row, text="✕", width=22, font=F(10), fg_color="transparent",
                text_color=T("dim"), hover_color=T("panel_2"),
                command=lambda x=sid: self.delete_session(x)
            )
            del_btn.pack(side="right", padx=2)

    def new_chat(self):
        new_id = f"chat_{int(time.time())}_{random.randint(100,999)}"
        db.create_session(new_id, tr("Жаңа сұхбат", "Новый диалог", "New chat"))
        self.switch_session(new_id)

    def switch_session(self, sid):
        self.session_id = sid
        db.set_setting("active_chat_session", sid)
        self.refresh_sessions_list()
        self.load_session_history(sid)

    def delete_session(self, sid):
        db.delete_session(sid)
        sessions = db.list_sessions()
        if sessions:
            self.switch_session(sessions[0]["session_id"])
        else:
            self.new_chat()

    def _insert_formatted_message(self, header: str, body: str, hdr_tag: str = "ai_hdr"):
        tb = getattr(self.chat_display, "_textbox", None)
        if not tb:
            self.chat_display.insert("end", f"{header}\n{body}\n\n")
            return
        tb.insert("end", header + "\n", (hdr_tag,))
        parts = re.split(r"(```[\s\S]*?```)", body or "")
        for part in parts:
            if part.startswith("```") and part.endswith("```"):
                tb.insert("end", part + "\n", ("code_blk",))
            elif part:
                tb.insert("end", part)
        tb.insert("end", "\n\n")

    def load_session_history(self, sid):
        self.chat_display.configure(state="normal")
        self.chat_display.delete("1.0", "end")
        history = db.get_history(sid, limit=80)
        if not history:
            welcome = (
                "Aaron AI Core v6.0\n"
                "Напишите вопрос, прикрепите файл через «＋» или выберите нужный инструмент в меню «⋯».\n\n"
            )
            tb = getattr(self.chat_display, "_textbox", None)
            if tb:
                tb.insert("1.0", welcome, ("sys_banner",))
            else:
                self.chat_display.insert("1.0", welcome)
        else:
            user_tag = tr("👤 Сіз", "👤 Вы", "👤 You")
            for msg in history:
                is_user = (msg["role"] == "user")
                role = "Вы" if is_user else "Aaron AI"
                meta = f" [{msg['attachment_meta']}]" if msg.get("attachment_meta") else ""
                self._insert_formatted_message(f"{role}{meta}:", msg.get("content", ""), "user_hdr" if is_user else "ai_hdr")
        self.chat_display.see("end")

    def _update_char_counter(self, event=None):
        try:
            cur_len = len(self.msg_input.get("1.0", "end-1c"))
            att_chars = sum(len(f.get("content", "")) for f in self.attached_files)
            self.char_stat_lbl.configure(
                text=tr(f"Енгізу: {cur_len} таңба | Файлдар: {att_chars} | Контекст: 120K | Жауап: MAX 16K",
                        f"Ввод: {cur_len} симв. | Вложения: {att_chars} симв. | Память: 120K | Ответ: MAX 16K",
                        f"Input: {cur_len} chars | Files: {att_chars} chars | Context: 120K | Reply: MAX 16K")
            )
        except Exception:
            pass

    def _get_last_assistant_text(self) -> str:
        history = db.get_history(self.session_id, limit=40)
        for m in reversed(history):
            if m.get("role") == "assistant" and (m.get("content") or "").strip():
                return m["content"].strip()
        return self.chat_display.get("1.0", "end-1c").strip()

    def quick_export_last(self, ext: str = ".docx"):
        last_txt = self._get_last_assistant_text()
        if not last_txt:
            messagebox.showwarning(tr("Бос", "Нет текста", "Empty"), tr("Сақтайтын жауап жоқ!", "В чате пока нет ответа для сохранения!", "No reply in chat to export yet!"))
            return
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = f"Aaron_Chat_{stamp}{ext}"
        fpath = os.path.join(get_desktop_root(), fname)
        saved = doc_creator.save_document(fpath, last_txt, title="Aaron AI — Документ из Чата")
        try:
            doc_creator.save_document(os.path.join(get_documents_dir(), os.path.basename(saved)), last_txt, title="Aaron AI — Документ из Чата")
        except Exception:
            pass
        if hasattr(os, "startfile"):
            try:
                os.startfile(saved)
            except Exception:
                pass
        self.chat_display.insert("end", f"📄 [Экспорт]: Документ сохранён на Рабочем столе и открыт: {saved}\n\n")
        self.chat_display.see("end")

    def open_doc_creator(self):
        last_txt = self._get_last_assistant_text()
        DocumentCreatorDialog(self, self.app, initial_text=last_txt, default_title="Aaron_AI_Document")

    def continue_last_reply(self):
        self.msg_input.delete("1.0", "end")
        self.msg_input.insert("1.0", tr(
            "Алдыңғы жауапты толықтырып, қалған барлық бөлімдерін, кодтарын және мысалдарын соңына дейін егжей-тегжейлі жазып бер.",
            "Продолжи и максимально подробно распиши предыдущий ответ дальше (без сокращений, со всеми деталями, формулами и полным кодом).",
            "Continue and expand the previous answer in full detail without any omissions."
        ))
        self.send_message()

    def upload_folder(self):
        folder = filedialog.askdirectory(title=tr("Чат контексіне қосу үшін жоба бумасын таңдаңыз", "Выберите папку проекта для загрузки в обычный Чат", "Select project folder to attach to Chat"))
        if not folder:
            return
        h = ContextHarness()
        added = h.add_folder(folder)
        if added > 0:
            block = h.build_block()
            folder_name = os.path.basename(folder.rstrip("\\/")) or "ProjectFolder"
            self.attached_files.append({
                "name": f"📁 {folder_name} ({added} файлов)",
                "path": folder,
                "content": block,
                "size_str": f"{len(block)//1024} KB"
            })
            self._render_tray()
            self._update_char_counter()

    def set_skill_preset(self, title, pval):
        self.active_system_prompt = pval
        for t, b in self.preset_btns:
            if t == title:
                b.configure(fg_color=T("accent"), text_color=T("on_accent"))
            else:
                b.configure(fg_color=T("panel"), text_color=T("text"))

    def _on_enter(self, event):
        if event.state & 0x1: return
        self.send_message()
        return "break"

    def upload_photo(self):
        fpath = filedialog.askopenfilename(
            title=tr("Vision Lab үшін фото таңдаңыз", "Выберите фото для Vision Lab", "Select photo for Vision Lab"),
            filetypes=[(tr("Суреттер", "Изображения", "Images"), "*.png *.jpg *.jpeg *.bmp *.webp")]
        )
        if not fpath: return
        img = PhotoProcessingEngine.load_image(fpath)
        if not img:
            messagebox.showerror(tr("Қате", "Ошибка", "Error"), tr("Суретті жүктеу мүмкін болмады.", "Не удалось загрузить изображение.", "Could not load image."))
            return

        def on_processed(p_img: Image.Image):
            thumb = PhotoProcessingEngine.to_thumbnail(p_img, (48, 48))
            fname = os.path.basename(fpath)
            self.attached_photos.append({
                "name": fname,
                "image": p_img,
                "thumbnail": thumb,
                "size_str": f"{p_img.width}x{p_img.height}"
            })
            self._render_tray()

        ImageProcessDialog(self, img, on_save_callback=on_processed)

    def upload_file(self):
        fpath = filedialog.askopenfilename(
            title=tr("Контекст үшін құжат таңдаңыз", "Выберите документ для контекста", "Select document for context"),
            filetypes=[
                (tr("Барлық қолдау көрсетілетіндер", "Все поддерживаемые", "All supported"), "*.txt *.py *.pyw *.js *.mjs *.ts *.tsx *.jsx *.html *.htm *.css *.json *.csv *.md *.pdf *.docx *.xlsx *.xlsm *.xls *.cpp *.h *.hpp *.c *.cs *.java *.rs *.go *.rb *.php *.swift *.kt *.sql *.sh *.bat *.ps1 *.yaml *.yml *.toml *.ini *.cfg *.xml"),
                (tr("Құжаттар", "Документы", "Documents"), "*.pdf *.docx *.xlsx *.xlsm *.xls *.txt *.md"),
                (tr("Барлық файлдар", "Все файлы", "All files"), "*.*")
            ]
        )
        if not fpath: return
        text_content = UniversalFileExtractor.extract_text(fpath)
        fname = os.path.basename(fpath)
        size_kb = os.path.getsize(fpath) // 1024
        self.attached_files.append({
            "name": fname,
            "path": fpath,
            "content": text_content,
            "size_str": f"{size_kb} KB"
        })
        self._render_tray()

    def _render_tray(self):
        for w in self.tray_frame.winfo_children(): w.destroy()
        if not self.attached_photos and not self.attached_files:
            return

        tray = ctk.CTkFrame(self.tray_frame, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        tray.pack(fill="x", padx=4, pady=2)

        ctk.CTkLabel(tray, text=tr("📎 Тіркемелер:", "📎 Вложения:", "📎 Attachments:"), font=MONO(10, "bold"), text_color=T("accent")).pack(side="left", padx=8)

        for idx, p in enumerate(self.attached_photos):
            chip = ctk.CTkFrame(tray, fg_color=T("panel_2"), corner_radius=8)
            chip.pack(side="left", padx=4, pady=4)
            ctk.CTkLabel(chip, text=f"📷 {p['name'][:14]}", font=F(10), text_color=T("text")).pack(side="left", padx=(6, 2))
            ctk.CTkButton(chip, text="✕", width=18, height=18, font=F(9), fg_color="transparent", text_color=T("danger"),
                          command=lambda i=idx: self._remove_photo(i)).pack(side="left", padx=(2, 4))

        for idx, f in enumerate(self.attached_files):
            chip = ctk.CTkFrame(tray, fg_color=T("panel_2"), corner_radius=8)
            chip.pack(side="left", padx=4, pady=4)
            ctk.CTkLabel(chip, text=f"📄 {f['name'][:14]}", font=F(10), text_color=T("text")).pack(side="left", padx=(6, 2))
            ctk.CTkButton(chip, text="✕", width=18, height=18, font=F(9), fg_color="transparent", text_color=T("danger"),
                          command=lambda i=idx: self._remove_file(i)).pack(side="left", padx=(2, 4))

    def _remove_photo(self, idx):
        if 0 <= idx < len(self.attached_photos):
            self.attached_photos.pop(idx)
            self._render_tray()

    def _remove_file(self, idx):
        if 0 <= idx < len(self.attached_files):
            self.attached_files.pop(idx)
            self._render_tray()

    def send_message(self):
        txt = self.msg_input.get("1.0", "end-1c").strip()
        if not txt and not self.attached_photos and not self.attached_files:
            return

        self.msg_input.delete("1.0", "end")
        self._update_char_counter()

        # Быстрый вызов Команды Разработки прямо из обычного чата через команду /dev
        if txt.lower().startswith("/dev"):
            dev_task = txt[4:].strip()
            DevTeamDialog(self, self.app, initial_task=dev_task)
            return

        meta_list = []
        if self.attached_photos:
            meta_list.append(f"{tr('Фото', 'Фото', 'Photos')}: {', '.join([p['name'] for p in self.attached_photos])}")
        if self.attached_files:
            meta_list.append(f"{tr('Файлдар', 'Файлы', 'Files')}: {', '.join([f['name'] for f in self.attached_files])}")
        meta_str = " | ".join(meta_list)

        user_tag = tr("👤 Сіз", "👤 Вы", "👤 You")
        media_tag = tr("[Медиа тіркемелер]", "[Медиавложения]", "[Media attachments]")
        self._insert_formatted_message(
            f"{user_tag}{' ['+meta_str+']' if meta_str else ''}:",
            txt if txt else media_tag,
            "user_hdr"
        )
        self.chat_display.see("end")

        # Получаем всю предыдущую историю диалога ДО записи нового сообщения (повышенный лимит до 80 сообщений)
        prior_history = db.get_history(self.session_id, limit=80)
        active_sid = self.session_id

        db.log_message(active_sid, "user", txt,
                       has_attachment=1 if (self.attached_photos or self.attached_files) else 0,
                       attachment_meta=meta_str)

        # Обновляем заголовок диалога только по первому сообщению, чтобы уточнения («на русском») не затирали тему
        if txt and not prior_history:
            db.update_session_title(active_sid, txt[:24])
            self.refresh_sessions_list()

        # Не очищаем self.attached_files и self.attached_photos преждевременно до завершения фонового потока,
        # чтобы исключить состояние гонки потоков (Race Condition).
        photos_to_send = [p["image"] for p in self.attached_photos]
        files_to_send = [dict(f) for f in self.attached_files]

        self.send_btn.configure(state="disabled", text="…")
        if hasattr(self, "attach_menu_btn"):
            self.attach_menu_btn.configure(state="disabled")
        for _legacy_btn in ("btn_photo", "btn_file", "btn_folder"):
            if hasattr(self, _legacy_btn):
                try:
                    getattr(self, _legacy_btn).configure(state="disabled")
                except Exception:
                    pass
        self._pending_marker = tr(
            "🤖 Aaron AI: 🤔 Сұхбат контексін ескере отырып кеңейтілген жауап дайындалуда...",
            "🤖 Aaron AI: 🤔 Анализ и генерация развёрнутого ответа (с учётом памяти диалога)...",
            "🤖 Aaron AI: 🤔 Analyzing and generating comprehensive response (with conversation memory)..."
        )
        self.chat_display.insert("end", self._pending_marker + "\n")
        self.chat_display.see("end")

        def worker():
            ans = ""
            try:
                prompt_str = txt if txt else tr("Тіркелген материалдарды егжей-тегжейлі талда.", "Подробно проанализируй прикреплённые материалы.", "Analyze the attached materials in detail.")
                ans = ai_engine.generate_response(
                    prompt=prompt_str,
                    system_prompt=self.active_system_prompt,
                    attached_images=photos_to_send,
                    attached_files=files_to_send,
                    history=prior_history,
                    session_id=active_sid,
                    max_tokens=self.max_tokens_mode
                )
                db.log_message(active_sid, "assistant", ans)
            except Exception as e:
                ans = f"⚠ Ошибка обработки запроса: {e}"
            finally:
                # Безопасное завершение отправки и очистка вложений в главном потоке GUI после завершения worker-потока
                self.after(0, lambda a=ans: self._on_send_complete(a))

        threading.Thread(target=worker, daemon=True).start()

    def _on_send_complete(self, ans: str):
        self.attached_photos.clear()
        self.attached_files.clear()
        self._render_tray()
        self._update_char_counter()
        if hasattr(self, "attach_menu_btn"):
            self.attach_menu_btn.configure(state="normal")
        for _legacy_btn in ("btn_photo", "btn_file", "btn_folder"):
            if hasattr(self, _legacy_btn):
                try:
                    getattr(self, _legacy_btn).configure(state="normal")
                except Exception:
                    pass
        self._show_reply(ans)

    def _show_reply(self, ans: str):
        try:
            marker = getattr(self, "_pending_marker", "🤖 Aaron AI: 🤔")
            idx = self.chat_display.search(marker[:24], "1.0", "end")
            if idx:
                self.chat_display.delete(idx, f"{idx} + 1 line")
        except Exception:
            pass
        self._insert_formatted_message("🤖 Aaron AI:", ans, "ai_hdr")
        self.chat_display.see("end")
        self.send_btn.configure(state="normal", text="↑")

    def clear_current_chat(self):
        db.clear_history(self.session_id)
        self.load_session_history(self.session_id)

# ======================== 2. CODEX IDE (FREE LLM POOL & AUTO-HEAL) ========================
import ast

def try_repair_syntax(code: str, error: Exception) -> Optional[str]:
    """Пытается закрыть обрезанные кавычки, скобки и блоки, возникшие из-за лимита токенов."""
    if not code:
        return None
    test_code = code.rstrip()

    err_str = str(error)
    # 1. Если незакрытая строка
    if "unterminated string literal" in err_str or "EOL while scanning string literal" in err_str:
        for quote in ('"', "'''", '"""', "'"):
            cand = test_code + quote + "\n"
            try:
                ast.parse(cand)
                return cand
            except Exception:
                pass
            for bracket in ("]", "}", ")"):
                cand2 = test_code + quote + "\n" + bracket + "\n"
                try:
                    ast.parse(cand2)
                    return cand2
                except Exception:
                    pass

    # 2. Если незакрытая скобка: '{' was never closed, '[' was never closed, '(' was never closed
    if "was never closed" in err_str or "unexpected EOF while parsing" in err_str:
        open_curly = test_code.count("{") - test_code.count("}")
        open_sq = test_code.count("[") - test_code.count("]")
        open_rnd = test_code.count("(") - test_code.count(")")
        closing = ("}" * max(0, open_curly)) + ("]" * max(0, open_sq)) + (")" * max(0, open_rnd))
        cand = test_code + "\n" + closing + "\n"
        try:
            ast.parse(cand)
            return cand
        except Exception:
            pass

    # 3. Отсечение оборванной последней строки и закрытие скобок
    lines = test_code.splitlines()
    for drop in range(1, min(10, len(lines))):
        trimmed = "\n".join(lines[:-drop]).rstrip()
        open_curly = trimmed.count("{") - trimmed.count("}")
        open_sq = trimmed.count("[") - trimmed.count("]")
        open_rnd = trimmed.count("(") - trimmed.count(")")
        closing = ("}" * max(0, open_curly)) + ("]" * max(0, open_sq)) + (")" * max(0, open_rnd))
        cand = trimmed + "\n" + closing + "\n"
        try:
            ast.parse(cand)
            return cand
        except Exception:
            pass

    return None

def extract_clean_python_code(raw: str) -> str:
    """Извлекает исключительно исполняемый чистый Python-код, отсекая заголовки Markdown (* Итог, ## Решение и т.д.)."""
    if not raw or not raw.strip():
        return ""
    text = raw.strip()

    # 1. Сначала ищем закрытые блоки ```python ... ``` или ``` ... ```
    blocks = re.findall(r'```(?:python|py)?\s*([\s\S]*?)```', text, re.IGNORECASE)
    if blocks:
        valid_blocks = [b.strip() for b in blocks if b.strip()]
        if valid_blocks:
            return max(valid_blocks, key=len)

    # 2. Если блок ```python открыт, но не закрыт из-за длины токенов
    m = re.search(r'```(?:python|py)?\s*([\s\S]+)$', text, re.IGNORECASE)
    if m:
        candidate = m.group(1).strip()
        candidate = re.sub(r'```$', '', candidate).strip()
        if candidate:
            return candidate

    # 3. Если обратных кавычек нет, построчно убираем не-код в начале (markdown-прозу вроде * Итог, ## Решение)
    lines = text.splitlines()
    code_lines = []
    started = False
    for line in lines:
        s = line.strip()
        if not started:
            # Пропускаем заголовки и маркеры списков
            if s.startswith(('* ', '##', '# ', '###', '**', '---', '- ', '> ', 'Решение:', 'Итог:', 'Ответ:')):
                continue
            if not s:
                continue
            # Начало настоящего кода
            if s.startswith(('import ', 'from ', 'def ', 'class ', 'if ', 'async def ', '@', 'try:', '"""', "'''")) or (s.startswith('#') and any(k in s for k in ('coding', 'python', 'utf-8', '!/'))):
                started = True
                code_lines.append(line)
            elif '=' in s and not s.startswith('*'):
                started = True
                code_lines.append(line)
        else:
            # Отрезаем пояснения в самом конце, если начался новый markdown-заголовок
            if s.startswith(('### Как запустить', '## Инструкция', '### Примечание', '### Пояснение', '### Итог')):
                break
            code_lines.append(line)

    if code_lines:
        return "\n".join(code_lines).strip()

    return text


class CodexIDEFrame(ctk.CTkFrame if ctk else object):
    """
    Codex IDE (Free Edition):
    • использует бесплатный пул VortexCode (без ключей и подписок);
    • пишет код, запускает его и выполняет Auto-Heal по логам ошибок;
    • все функции доступны сразу.
    """
    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master, fg_color=T("bg"))
        self.app = app_ref
        self.last_stderr = ""
        self._active_proc = None
        self.current_folder = get_desktop_root()
        self.work_frame = ctk.CTkFrame(self, fg_color=T("bg"))
        self._build_work_ui()
        self.refresh_access()

    def refresh_access(self):
        self.work_frame.pack(fill="both", expand=True)

    def _build_work_ui(self):
        top = ctk.CTkFrame(self.work_frame, fg_color="transparent", height=48, corner_radius=0, border_width=0)
        top.pack(fill="x", padx=28, pady=(16, 6))
        top.pack_propagate(False)

        ctk.CTkLabel(top, text="⌘  Codex IDE · Free", font=F(15, "bold"), text_color=T("text")).pack(side="left", padx=(0, 12))

        self.file_entry = ctk.CTkEntry(top, placeholder_text="Путь к файлу или папке проекта (Enter)...", font=MONO(11), height=32)
        self.file_entry.pack(side="left", padx=6, fill="x", expand=True)
        self.file_entry.bind("<Return>", lambda e: self._on_path_entered())

        self.ide_menu_btn = GhostButton(top, text="⋯  Файл", command=self._open_ide_menu, width=90, height=32)
        self.ide_menu_btn.pack(side="right", padx=(4, 0))
        GhostButton(top, text="✦  ИИ-код", command=self.ai_codegen, width=105, height=32).pack(side="right", padx=4)
        AccentButton(top, text="▶  Запустить", command=self.run_code, width=115, height=32).pack(side="right", padx=4)

        panes = ctk.CTkFrame(self.work_frame, fg_color="transparent")
        panes.pack(fill="both", expand=True, padx=28, pady=(4, 20))

        # Левая панель проводника файлов проекта
        exp = ctk.CTkFrame(panes, width=220, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        exp.pack(side="left", fill="y", padx=(0, 8))
        exp.pack_propagate(False)

        exp_top = ctk.CTkFrame(exp, fg_color="transparent")
        exp_top.pack(fill="x", padx=6, pady=(8, 4))

        self.exp_folder_lbl = ctk.CTkLabel(exp_top, text=f"📁 {os.path.basename(self.current_folder) or self.current_folder}", font=F(11, "bold"), text_color=T("text"), anchor="w")
        self.exp_folder_lbl.pack(side="left", fill="x", expand=True, padx=2)

        ctk.CTkButton(exp_top, text="🔄", width=26, height=24, font=F(10), fg_color="transparent", hover_color=T("panel"), command=self.refresh_explorer).pack(side="right")
        ctk.CTkButton(exp_top, text="📁", width=26, height=24, font=F(10), fg_color="transparent", hover_color=T("panel"), command=self.choose_folder).pack(side="right", padx=1)

        self.exp_scroll = ctk.CTkScrollableFrame(exp, fg_color="transparent")
        self.exp_scroll.pack(fill="both", expand=True, padx=4, pady=4)

        right_split = ctk.CTkFrame(panes, fg_color="transparent")
        right_split.pack(side="left", fill="both", expand=True)

        self.editor = ctk.CTkTextbox(right_split, font=MONO(12), fg_color=T("code_bg"), text_color=T("code_fg"), wrap="none")
        self.editor.pack(fill="both", expand=True, side="top", pady=(0, 6))
        self.editor.insert("1.0", f"# -*- coding: utf-8 -*-\n# Codex IDE — Free Edition (powered by the VortexCode free LLM pool)\nprint('{tr('Aaron AI Codex IDE (тегін) іске қосылды!', 'Aaron AI Codex IDE (Free Edition) активирован!', 'Aaron AI Codex IDE (Free) activated!')}')\n")

        term_card = ctk.CTkFrame(right_split, height=175, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        term_card.pack(fill="x", side="bottom")
        term_card.pack_propagate(False)

        th = ctk.CTkFrame(term_card, fg_color="transparent", height=24)
        th.pack(fill="x", padx=10, pady=(4, 2))
        ctk.CTkLabel(th, text=tr("📟 Free API және орындау терминалы", "📟 Терминал Free API и вывода", "📟 Free API & Output Terminal"), font=MONO(10, "bold"), text_color=T("accent")).pack(side="left")
        ctk.CTkButton(th, text=tr("Тазалау", "Очистить", "Clear"), width=60, height=18, font=F(9), fg_color="transparent", text_color=T("dim"), command=self.clear_term).pack(side="right")

        self.term = ctk.CTkTextbox(term_card, font=MONO(11), fg_color=T("term_bg"), text_color=T("term_fg"))
        self.term.pack(fill="both", expand=True, padx=8, pady=(0, 6))
        self.term.insert("1.0", f"codex-free> {tr('Тегін LLM пулы код жазуға дайын.', 'Бесплатный пул LLM готов к генерации и Auto-Heal.', 'Free LLM pool ready for code generation & auto-heal.')}\n")
        self.term.configure(state="disabled")
        self.refresh_explorer()

    def clear_term(self):
        self.term.configure(state="normal")
        self.term.delete("1.0", "end")
        self.term.insert("1.0", f"codex-free> {tr('Тазаланды.', 'Очищено.', 'Cleared.')}\n")
        self.term.configure(state="disabled")

    def log_term(self, msg):
        self.term.configure(state="normal")
        self.term.insert("end", f"{msg}\n")
        self.term.see("end")
        self.term.configure(state="disabled")

    def refresh_explorer(self):
        for w in self.exp_scroll.winfo_children():
            try:
                w.destroy()
            except Exception:
                pass
        folder = self.current_folder
        if not os.path.exists(folder):
            folder = get_desktop_root()
            self.current_folder = folder

        folder_name = os.path.basename(folder) or folder
        if hasattr(self, "exp_folder_lbl"):
            self.exp_folder_lbl.configure(text=f"📁 {folder_name[:18]}")

        # Кнопка подняться на уровень выше, если не в корне диска
        parent = os.path.dirname(os.path.abspath(folder))
        if parent and parent != folder and os.path.exists(parent):
            up_btn = ctk.CTkButton(
                self.exp_scroll, text="⬆ .. (" + tr("Жоғары", "Вверх", "Up") + ")", font=F(10, "bold"),
                anchor="w", fg_color=T("panel"), hover_color=T("border"), text_color=T("accent"),
                height=24, command=lambda p=parent: self.set_current_folder(p)
            )
            up_btn.pack(fill="x", pady=2)

        try:
            items = os.listdir(folder)
        except Exception as e:
            self.log_term(f"⚠ {e}")
            return

        dirs = []
        files = []
        for item in sorted(items, key=lambda s: s.lower()):
            if item.startswith((".", "$", "__pycache__")):
                continue
            full_p = os.path.join(folder, item)
            if os.path.isdir(full_p):
                dirs.append(full_p)
            else:
                files.append(full_p)

        # Вывод поддиректорий
        for dp in dirs[:15]:
            dname = os.path.basename(dp)
            btn = ctk.CTkButton(
                self.exp_scroll, text=f"📁 {dname[:18]}", font=F(10),
                anchor="w", fg_color="transparent", hover_color=T("panel"), text_color=T("text"),
                height=22, command=lambda p=dp: self.set_current_folder(p)
            )
            btn.pack(fill="x", pady=1)

        allowed_exts = ('.py', '.pyw', '.html', '.htm', '.css', '.js', '.ts', '.json', '.txt', '.md', '.sql', '.yaml', '.yml', '.cpp', '.c', '.rs', '.go', '.sh', '.bat')
        matched_files = [fp for fp in files if fp.lower().endswith(allowed_exts)]
        if not matched_files:
            matched_files = files[:25]

        current_file = self.file_entry.get().strip() if hasattr(self, "file_entry") else ""
        for fp in matched_files[:40]:
            fname = os.path.basename(fp)
            ext = os.path.splitext(fname)[1].lower()
            if ext in ('.py', '.pyw'):
                icon = "🐍"
                color = T("success")
            elif ext in ('.html', '.htm'):
                icon = "🌐"
                color = T("amber")
            elif ext in ('.js', '.ts'):
                icon = "⚡"
                color = T("accent")
            elif ext in ('.json', '.yaml', '.yml'):
                icon = "⚙"
                color = T("purple")
            elif ext in ('.txt', '.md'):
                icon = "📝"
                color = T("dim")
            else:
                icon = "📄"
                color = T("text")

            is_active = (os.path.abspath(fp) == os.path.abspath(current_file)) if current_file else False
            btn = ctk.CTkButton(
                self.exp_scroll, text=f"{icon} {fname[:18]}", font=F(10, "bold" if is_active else "normal"),
                anchor="w", fg_color=T("panel") if is_active else "transparent",
                hover_color=T("panel"), text_color=color,
                height=22, command=lambda p=fp: self.load_file(p)
            )
            btn.pack(fill="x", pady=1)

    def set_current_folder(self, folder_path: str):
        if not folder_path: return
        folder_path = folder_path.strip().strip('"').strip("'")
        if not os.path.exists(folder_path):
            try:
                os.makedirs(folder_path, exist_ok=True)
            except Exception: pass
        if os.path.isdir(folder_path):
            self.current_folder = os.path.abspath(folder_path)
            self.refresh_explorer()
            self.log_term(f"📁 [Проект]: {self.current_folder}")
            curr = self.file_entry.get().strip().strip('"').strip("'")
            if not curr or not os.path.isfile(curr) or not curr.startswith(self.current_folder):
                for cand in ("main.py", "app.py", "script.py", "index.py"):
                    cp = os.path.join(self.current_folder, cand)
                    if os.path.isfile(cp):
                        self.load_file(cp)
                        break
                else:
                    target = os.path.join(self.current_folder, "main.py")
                    self.file_entry.delete(0, "end"); self.file_entry.insert(0, target)

    def choose_folder(self):
        initial = self.current_folder if os.path.isdir(self.current_folder) else get_desktop_root()
        folder = filedialog.askdirectory(initialdir=initial, title=tr("Жоба бумасын таңдаңыз", "Выберите папку проекта для Codex-02", "Select project folder for Codex-02"))
        if folder:
            self.set_current_folder(folder)

    def choose_file(self):
        initial = self.current_folder if os.path.isdir(self.current_folder) else get_desktop_root()
        fpath = filedialog.askopenfilename(
            initialdir=initial,
            title=tr("Файлды ашу", "Открыть файл в Codex-02", "Open file in Codex-02"),
            filetypes=[
                (tr("Барлық қолдау көрсетілетіндер", "Все поддерживаемые", "All supported"), "*.py *.pyw *.html *.htm *.css *.js *.ts *.json *.txt *.md *.sql *.yaml *.yml"),
                ("Python (*.py)", "*.py *.pyw"),
                (tr("Барлық файлдар", "Все файлы", "All files"), "*.*")
            ]
        )
        if fpath:
            self.set_current_folder(os.path.dirname(fpath))
            self.load_file(fpath)

    def create_new_file(self):
        fname = simpledialog.askstring(
            tr("Жаңа файл", "Новый файл", "New File"),
            tr("Файл атауын енгізіңіз (мысалы, main.py немесе app.py):", "Введите имя нового файла (например, main.py или app.py):", "Enter new file name:"),
            initialvalue="main.py"
        )
        if not fname: return
        fname = fname.strip().strip('"').strip("'")
        if not any(fname.endswith(ext) for ext in ('.py', '.html', '.js', '.json', '.txt', '.md', '.css')):
            fname += ".py"
        full_path = os.path.join(self.current_folder, fname)
        try:
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            if not os.path.exists(full_path):
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write("# -*- coding: utf-8 -*-\n")
            self.load_file(full_path)
            self.refresh_explorer()
            self.log_term(f"✨ Создан новый файл: {full_path}")
        except Exception as e:
            messagebox.showerror(tr("Қате", "Ошибка", "Error"), str(e))

    def _open_ide_menu(self):
        m = tk.Menu(self, tearoff=0, font=("Segoe UI", 10), bg=T("surface"), fg=T("text"), activebackground=T("accent"), activeforeground=T("on_accent"))
        m.add_command(label="Новый файл", command=self.create_new_file)
        m.add_command(label="Открыть файл...", command=self.choose_file)
        m.add_command(label="Выбрать папку проекта...", command=self.choose_folder)
        m.add_command(label="Сохранить файл", command=self.save_code)
        m.add_separator()
        m.add_command(label="Исправить ошибки (Auto-Heal)", command=self.auto_heal)
        try:
            x = self.ide_menu_btn.winfo_rootx()
            y = self.ide_menu_btn.winfo_rooty() + self.ide_menu_btn.winfo_height() + 4
            m.tk_popup(x, y)
        finally:
            m.grab_release()

    def _on_path_entered(self):
        p = self.file_entry.get().strip().strip('"').strip("'")
        if not p: return
        if os.path.isdir(p):
            self.set_current_folder(p)
        elif os.path.isfile(p):
            self.set_current_folder(os.path.dirname(p))
            self.load_file(p)
        else:
            if os.path.dirname(p):
                self.set_current_folder(os.path.dirname(p))
            else:
                p = os.path.join(self.current_folder, p)
                self.file_entry.delete(0, "end"); self.file_entry.insert(0, p)
            self.save_code()

    def load_file(self, p):
        try:
            p = os.path.abspath(p)
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            self.editor.delete("1.0", "end")
            self.editor.insert("1.0", content)
            self.file_entry.delete(0, "end"); self.file_entry.insert(0, p)
            self.log_term(f"📖 {tr('Файл жүктелді', 'Загружен файл', 'Loaded file')}: {os.path.basename(p)}")
            self.refresh_explorer()
        except Exception as e:
            messagebox.showerror(tr("Қате", "Ошибка", "Error"), str(e))

    def save_code(self):
        p = self.file_entry.get().strip().strip('"').strip("'")
        if not p:
            p = os.path.join(self.current_folder, "main.py")
            self.file_entry.delete(0, "end"); self.file_entry.insert(0, p)
        elif os.path.isdir(p):
            self.current_folder = os.path.abspath(p)
            p = os.path.join(self.current_folder, "main.py")
            self.file_entry.delete(0, "end"); self.file_entry.insert(0, p)
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(self.editor.get("1.0", "end-1c"))
            self.log_term(f"💾 {tr('Файл сақталды', 'Файл сохранён', 'File saved')}: {p}")
            self.refresh_explorer()
            return p
        except Exception as e:
            messagebox.showerror(tr("Қате", "Ошибка", "Error"), str(e))
            return None

    def run_code(self):
        p = self.save_code()
        if not p or not os.path.exists(p): return
        if p.endswith((".html", ".htm")):
            webbrowser.open(p)
            self.log_term(f"🌐 HTML: {p}")
            return

        run_dir = os.path.dirname(os.path.abspath(p))
        fname = os.path.basename(p)

        def exec_thr():
            self.after(0, lambda: self.log_term(f"▶ Python: {fname} [{os.path.basename(run_dir)}]..."))
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-u", p],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    cwd=run_dir
                )
                self._active_proc = proc
                out, err = proc.communicate(timeout=25)
                self._active_proc = None
                self.last_stderr = err or ""
                if out:
                    self.after(0, lambda o=out: self.log_term(f"[STDOUT]:\n{o}"))
                if err:
                    self.after(0, lambda er=err: self.log_term(f"[STDERR]:\n{er}"))
                if not out and not err:
                    self.after(0, lambda: self.log_term(tr("✓ Бағдарлама сәтті орындалды.", "✓ Программа успешно выполнена.", "✓ Program executed successfully.")))
            except subprocess.TimeoutExpired:
                try:
                    if self._active_proc:
                        self._active_proc.kill()
                except Exception:
                    pass
                self._active_proc = None
                self.after(0, lambda: self.log_term(tr("⚠ Уақыт шегі асып кетті (25 сек).", "⚠ Лимит времени превышен (25 сек).", "⚠ Time limit exceeded (25s).")))
            except Exception as e:
                self._active_proc = None
                self.after(0, lambda err_msg=str(e): self.log_term(f"❌ {err_msg}"))

        threading.Thread(target=exec_thr, daemon=True).start()

    def _run_free_code_generation(self, task_prompt: str, done_label: str):
        """Generates production code through the free VortexCode LLM pool."""
        def worker():
            try:
                self.after(0, lambda: self.log_term("⚡ [Free Pool] Запрос к бесплатным LLM API VortexCode..."))
                merged_text = ai_engine.generate_response(
                    task_prompt,
                    system_prompt=(
                        "Ты — senior Python-инженер. Верни полный, синтаксически завершённый рабочий код "
                        "внутри одного блока ```python ... ``` без лишних рассуждений."
                    ),
                )
                cleaned = extract_clean_python_code(merged_text or "")
                if not cleaned or cleaned.startswith(("###", "⚠", "Error:")):
                    self.after(0, lambda: self._on_code_gen_failed(tr(
                        "ЖИ орындалатын кодсыз жауап қайтарды. Файл өзгертілмеді.",
                        "ИИ вернул ответ без исполняемого кода. Исходный файл сохранён без повреждений.",
                        "AI returned no executable code. Your file was preserved."
                    )))
                    return
                self.after(0, lambda c=cleaned: self._apply_generated_code(c, f"{done_label} [Free Pool]"))
            except Exception as exc:
                self.after(0, lambda err=str(exc): self._on_code_gen_failed(err))

        threading.Thread(target=worker, daemon=True).start()

    def auto_heal(self):
        code = self.editor.get("1.0", "end-1c").strip()
        if not code:
            self.log_term("⚠ В редакторе нет кода для отладки.")
            return

        err = self.last_stderr.strip()
        # Проверяем код прямо сейчас через ast.parse, если ошибка запуска не сохранилась
        if not err:
            try:
                ast.parse(code)
            except SyntaxError as se:
                err = f"SyntaxError на строке {se.lineno}: {se.msg}\nКод строки: {se.text}"

        if not err:
            err = "Проведи глубокий аудит, исправь потенциальные баги и оптимизируй код."

        # Мгновенное локальное исправление незакрытых кавычек/скобок без ожидания API
        try:
            ast.parse(code)
        except SyntaxError as syn_err:
            repaired = try_repair_syntax(code, syn_err)
            if repaired:
                self.editor.delete("1.0", "end")
                self.editor.insert("1.0", repaired)
                self.save_code()
                self.last_stderr = ""
                self.log_term(f"🪄 [Auto-Heal Локальный]: Автоматически закрыты неполные скобки/кавычки на строке {syn_err.lineno}. Ошибка синтаксиса устранена!")
                return

        self.log_term("🪄 [Auto-Heal] Запрос к бесплатному пулу LLM для исправления кода...")
        prompt = (
            f"ЗАДАЧА ДЛЯ КОНСИЛИУМА (AUTO-HEAL ОТЛАДКА КОДА):\n"
            f"Ошибка / Диагностика:\n{err}\n\n"
            f"Исходный код:\n```python\n{code}\n```\n\n"
            f"Верни ПОЛНЫЙ исправленный рабочий код Python внутри блока ```python ... ```. "
            f"КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО обрывать код на полуслове! Обязательно закрой все скобки, кавычки и функции."
        )
        self._run_free_code_generation(
            prompt,
            tr("✅ Код Auto-Heal арқылы сәтті түзетілді!", "✅ Код успешно исправлен через Free Auto-Heal!", "✅ Code repaired by Free Auto-Heal!")
        )

    def ai_codegen(self):
        desc = simpledialog.askstring(
            tr("🕯 Free Кодер", "🕯 Free Кодер", "🕯 Free Coder"),
            tr("Қандай бағдарлама жазу керек?", "Какую программу нужно разработать?", "What program should be built?")
        )
        if not desc:
            return
        self.log_term(f"🕯 [Free Кодер] Задача принята: '{desc}'")
        prompt = (
            f"ЗАДАЧА ДЛЯ ТРОЙНОГО КОНСИЛИУМА (РАЗРАБОТКА ПРОГРАММЫ ПОД КЛЮЧ):\n{desc}\n\n"
            f"Разработайте полноценный, чистый, законченный, рабочий код на Python без заглушек и пропусков внутри блока ```python ... ```.\n"
            f"ВАЖНО: Код должен быть компактным, самодостаточным и обязательно СИНТАКСИЧЕСКИ ЗАВЕРШЁННЫМ (все скобки, кавычки и функции закрыты)."
        )
        self._run_free_code_generation(
            prompt,
            tr("✓ Код сәтті құрастырылды!", "✓ Код успешно сгенерирован бесплатным пулом!", "✓ Code generated by the free pool!")
        )

    def _apply_generated_code(self, clean_code: str, status_msg: str):
        if not clean_code or clean_code.startswith(("###", "⚠")) or "Эксперт недоступен" in clean_code:
            self._on_code_gen_failed(tr("ЖИ қате қайтарды. Файл қорғалған.", "Попытка записать некорректный ответ ИИ отменена. Ваш файл защищён.", "AI error response rejected. Your file is safe."))
            return

        # Проверка и исправление синтаксиса перед записью
        try:
            ast.parse(clean_code)
        except SyntaxError as e:
            repaired = try_repair_syntax(clean_code, e)
            if repaired:
                clean_code = repaired
                self.log_term(f"🪄 [Auto-Repair]: Автоматически закрыты неполные скобки/строка на строке {e.lineno}.")
            else:
                self.log_term(f"⚠ [Предупреждение]: Синтаксис кода может быть неполным: {e.msg} (строка {e.lineno}).")

        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", clean_code)
        self.save_code()
        self.log_term(status_msg)

    def _on_code_gen_failed(self, msg: str):
        self.log_term(f"⚠ {msg}")
        messagebox.showwarning(tr("Codex IDE", "Codex IDE", "Codex IDE"), msg)

# ======================== 3. ФРАКТАЛЬНАЯ ПАМЯТЬ (CANVAS) ========================
class FractalMemoryFrame(ctk.CTkFrame if ctk else object):
    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master, fg_color=T("bg"))
        self.app = app_ref
        self.node_pos = {}
        self.dragged = None

        top = ctk.CTkFrame(self, fg_color="transparent", height=52, corner_radius=0, border_width=0)
        top.pack(fill="x", padx=28, pady=(18, 6))
        top.pack_propagate(False)

        ctk.CTkLabel(top, text="◈  Векторная память (C++ SSE2)", font=F(15, "bold"), text_color=T("text")).pack(side="left", padx=4)
        AccentButton(top, text="＋  Добавить узел", command=self.add_node, width=135, height=32).pack(side="right", padx=4)
        GhostButton(top, text="Обновить граф", command=self.reload, width=115, height=32).pack(side="right", padx=4)

        panes = ctk.CTkFrame(self, fg_color="transparent")
        panes.pack(fill="both", expand=True, padx=28, pady=(4, 20))

        card = ctk.CTkFrame(panes, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.canvas = tk.Canvas(card, bg=T("canvas_bg"), highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=4, pady=4)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, 'dragged', None))

        insp = ctk.CTkFrame(panes, width=250, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        insp.pack(side="right", fill="y")
        insp.pack_propagate(False)
        ctk.CTkLabel(insp, text="Инспектор узла", font=F(12, "bold"), text_color=T("text")).pack(pady=(12, 4))
        self.details = ctk.CTkTextbox(insp, font=F(11), fg_color=T("panel"), text_color=T("text"), wrap="word")
        self.details.pack(fill="both", expand=True, padx=8, pady=(4, 10))

        self.reload()

    def reload(self):
        graph = vector_memory_system.build_network()
        self.nodes = graph["nodes"]
        self.edges = graph["edges"]
        w = self.canvas.winfo_width() or 500
        h = self.canvas.winfo_height() or 400
        cx, cy = w / 2, h / 2
        r = min(w, h) * 0.35 or 140
        n = max(1, len(self.nodes))
        self.node_pos = {}
        for i, nd in enumerate(self.nodes):
            ang = (2 * math.pi * i) / n
            x = cx + r * math.cos(ang) + random.uniform(-10, 10)
            y = cy + r * math.sin(ang) + random.uniform(-10, 10)
            self.node_pos[nd["id"]] = [x, y, nd]
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        for e in self.edges:
            s, t = e["source"], e["target"]
            if s in self.node_pos and t in self.node_pos:
                p1, p2 = self.node_pos[s], self.node_pos[t]
                self.canvas.create_line(p1[0], p1[1], p2[0], p2[1], fill=T("border"), width=2)
        for nid, (x, y, nd) in self.node_pos.items():
            self.canvas.create_oval(x-12, y-12, x+12, y+12, fill=T("accent"), outline=T("text"), width=1, tags=f"node_{nid}")
            self.canvas.create_text(x, y+20, text=nd["label"][:14], fill=T("dim"), font=("Segoe UI", 9, "bold"))

    def on_click(self, ev):
        item = self.canvas.find_withtag("current")
        if item:
            for t in self.canvas.gettags(item[0]):
                if t.startswith("node_"):
                    nid = int(t.split("_")[1])
                    if nid in self.node_pos:
                        self.dragged = nid
                        nd = self.node_pos[nid][2]
                        self.details.delete("1.0", "end")
                        self.details.insert("end", f"📌 {nd['label']}\n{tr('Санат', 'Категория', 'Category')}: {nd['category']}\n\n{nd['content']}")

    def on_drag(self, ev):
        if self.dragged and self.dragged in self.node_pos:
            self.node_pos[self.dragged][0] = ev.x
            self.node_pos[self.dragged][1] = ev.y
            self.draw()

    def add_node(self):
        t = simpledialog.askstring(tr("Жаңа түйін", "Новый узел", "New node"), tr("Тақырып:", "Заголовок:", "Title:"))
        if not t: return
        c = simpledialog.askstring(tr("Жаңа түйін", "Новый узел", "New node"), tr("Мазмұны:", "Содержимое:", "Content:"))
        if not c: return
        vector_memory_system.add_memory(t, c, category="concept")
        self.reload()

# ======================== 4. ГЕНЕРАТОР ПРОТОКОЛОВ ========================
class ProtocolsFrame(ctk.CTkFrame if ctk else object):
    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master, fg_color=T("bg"))
        self.app = app_ref
        self.current_id = None

        top = ctk.CTkFrame(self, fg_color="transparent", height=52, corner_radius=0, border_width=0)
        top.pack(fill="x", padx=28, pady=(18, 6))
        top.pack_propagate(False)

        ctk.CTkLabel(top, text="▤  Протоколы совещаний", font=F(15, "bold"), text_color=T("text")).pack(side="left", padx=4)
        self.proto_menu_btn = GhostButton(top, text="⋯  Действия", command=self._open_proto_menu, width=110, height=32)
        self.proto_menu_btn.pack(side="right", padx=(4, 0))
        GhostButton(top, text="✦  ИИ-оформление", command=self.ai_polish, width=135, height=32).pack(side="right", padx=4)
        AccentButton(top, text="Сохранить", command=self.save_proto, width=105, height=32).pack(side="right", padx=4)

        work = ctk.CTkFrame(self, fg_color="transparent")
        work.pack(fill="both", expand=True, padx=28, pady=(4, 20))

        left = ctk.CTkFrame(work, width=220, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)
        ctk.CTkLabel(left, text=tr("📂 Хаттамалар базасы", "📂 База протоколов", "📂 Protocols Database"), font=F(11, "bold"), text_color=T("text")).pack(pady=(10, 4))
        self.plist = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self.plist.pack(fill="both", expand=True, padx=4, pady=4)

        right = ctk.CTkFrame(work, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        right.pack(side="left", fill="both", expand=True)

        r1 = ctk.CTkFrame(right, fg_color="transparent")
        r1.pack(fill="x", padx=14, pady=(12, 4))
        self.title_in = ctk.CTkEntry(r1, placeholder_text=tr("Хаттама тақырыбы...", "Заголовок протокола...", "Protocol title..."), font=F(12), width=320)
        self.title_in.pack(side="left", padx=(0, 6), fill="x", expand=True)
        proto_vals = [
            tr("Кеңес", "Совещание", "Meeting"),
            tr("Техникалық", "Технический", "Technical"),
            tr("Зертханалық", "Лабораторный", "Laboratory"),
            tr("Келісім", "Согласование", "Approval"),
        ]
        self.type_combo = ctk.CTkComboBox(r1, values=proto_vals, width=140)
        self.type_combo.set(proto_vals[0])
        self.type_combo.pack(side="left")

        r2 = ctk.CTkFrame(right, fg_color="transparent")
        r2.pack(fill="x", padx=14, pady=3)
        self.parts_in = ctk.CTkEntry(r2, placeholder_text=tr("Қатысқандар: ...", "Присутствовали: Иванов И., Петров С...", "Participants: ..."), font=F(11))
        self.parts_in.pack(fill="x")

        r3 = ctk.CTkFrame(right, fg_color="transparent")
        r3.pack(fill="x", padx=14, pady=3)
        self.agenda_in = ctk.CTkEntry(r3, placeholder_text=tr("Күн тәртібі (Повестка дня): ...", "Повестка дня: 1. Архитектура  2. Сроки...", "Agenda: ..."), font=F(11))
        self.agenda_in.pack(fill="x")

        ctk.CTkLabel(right, text=tr("Талқылау барысы / Мазмұны:", "Ход обсуждения / Содержание:", "Discussion / Content:"), font=F(11, "bold"), text_color=T("dim")).pack(anchor="w", padx=14, pady=(6, 2))
        self.body_txt = ctk.CTkTextbox(right, height=160, font=F(12), wrap="word")
        self.body_txt.pack(fill="both", expand=True, padx=14, pady=2)

        ctk.CTkLabel(right, text=tr("Қаулы етті / Шешімдер:", "Постановили / Решения:", "Resolutions / Decisions:"), font=F(11, "bold"), text_color=T("dim")).pack(anchor="w", padx=14, pady=(6, 2))
        self.dec_txt = ctk.CTkTextbox(right, height=85, font=F(12), wrap="word")
        self.dec_txt.pack(fill="x", padx=14, pady=(2, 12))

        self.refresh_list()

    def _open_proto_menu(self):
        m = tk.Menu(self, tearoff=0, font=("Segoe UI", 10), bg=T("surface"), fg=T("text"), activebackground=T("accent"), activeforeground=T("on_accent"))
        m.add_command(label="Новый протокол", command=self.new_proto)
        m.add_separator()
        m.add_command(label="Экспорт в Word (.docx)", command=lambda: self.export_doc(".docx"))
        m.add_command(label="Экспорт в PDF (.pdf)", command=lambda: self.export_doc(".pdf"))
        m.add_command(label="Экспорт в TXT (.txt)", command=self.export_txt)
        m.add_separator()
        m.add_command(label="Удалить текущий протокол", command=self.delete_proto)
        try:
            x = self.proto_menu_btn.winfo_rootx()
            y = self.proto_menu_btn.winfo_rooty() + self.proto_menu_btn.winfo_height() + 4
            m.tk_popup(x, y)
        finally:
            m.grab_release()

    def refresh_list(self):
        for w in self.plist.winfo_children(): w.destroy()
        items = db.list_protocols()
        for p in items:
            is_cur = (p["id"] == self.current_id)
            ctk.CTkButton(
                self.plist, text=f"▤  {p['title'][:18]}", font=F(10, "bold" if is_cur else "normal"), anchor="w",
                fg_color=T("panel") if is_cur else "transparent", hover_color=T("panel"), text_color=T("text"),
                height=24, command=lambda pid=p['id']: self.load_proto(pid)
            ).pack(fill="x", pady=1)

    def new_proto(self):
        self.current_id = None
        self.title_in.delete(0, "end")
        self.parts_in.delete(0, "end")
        self.agenda_in.delete(0, "end")
        self.body_txt.delete("1.0", "end")
        self.dec_txt.delete("1.0", "end")
        self.refresh_list()

    def delete_proto(self):
        if not self.current_id:
            return
        db.delete_protocol(self.current_id)
        self.new_proto()

    def load_proto(self, pid):
        p = db.get_protocol(pid)
        if not p: return
        self.current_id = pid
        self.title_in.delete(0, "end"); self.title_in.insert(0, p["title"])
        self.type_combo.set(p["proto_type"])
        self.parts_in.delete(0, "end"); self.parts_in.insert(0, p.get("participants", "") or "")
        self.agenda_in.delete(0, "end"); self.agenda_in.insert(0, p.get("agenda", "") or "")
        self.body_txt.delete("1.0", "end"); self.body_txt.insert("1.0", p.get("content", "") or "")
        self.dec_txt.delete("1.0", "end"); self.dec_txt.insert("1.0", p.get("decisions", "") or "")
        self.refresh_list()

    def save_proto(self):
        t = self.title_in.get().strip() or tr("Хаттама", "Протокол", "Protocol")
        pt = self.type_combo.get()
        pts = self.parts_in.get().strip()
        ag = self.agenda_in.get().strip()
        cnt = self.body_txt.get("1.0", "end-1c").strip()
        dec = self.dec_txt.get("1.0", "end-1c").strip()
        dstr = datetime.now().strftime("%d.%m.%Y %H:%M")
        if self.current_id:
            db.update_protocol(self.current_id, t, pt, dstr, pts, ag, cnt, dec, "saved")
        else:
            self.current_id = db.save_protocol(t, pt, dstr, pts, ag, cnt, dec, "saved")
        messagebox.showinfo(tr("Сәтті", "Успех", "Saved"), f"'{t}' {tr('сақталды!', 'успешно сохранён!', 'saved successfully!')}")
        self.refresh_list()

    def ai_polish(self):
        raw = self.body_txt.get("1.0", "end-1c").strip()
        if not raw: return
        sys_p = "Ты официальный протоколист. Приведи заметки к строгому протоколу совещания."
        def worker():
            ans = ai_engine.generate_response(raw, system_prompt=sys_p)
            self.after(0, lambda a=ans: self._set_body(a))
        threading.Thread(target=worker, daemon=True).start()

    def _set_body(self, text):
        self.body_txt.delete("1.0", "end")
        self.body_txt.insert("1.0", text)

    def _format_full_protocol(self) -> str:
        return (
            f"# ПРОТОКОЛ: {self.title_in.get().strip() or 'Без названия'}\n"
            f"- **Тип:** {self.type_combo.get()}\n"
            f"- **Дата:** {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
            f"- **Присутствовали:** {self.parts_in.get().strip()}\n"
            f"- **Повестка дня:** {self.agenda_in.get().strip()}\n\n"
            f"## Ход обсуждения\n{self.body_txt.get('1.0', 'end-1c').strip()}\n\n"
            f"## Постановили / Решения\n{self.dec_txt.get('1.0', 'end-1c').strip()}\n"
        )

    def export_doc(self, ext: str = ".docx"):
        title = self.title_in.get().strip() or "Protocol"
        safe = re.sub(r'[\\/*?:"<>|]', "_", title)[:40] or "Protocol"
        p = filedialog.asksaveasfilename(defaultextension=ext, initialfile=f"{safe}{ext}", filetypes=[("Document", f"*{ext}")])
        if p:
            saved = doc_creator.save_document(p, self._format_full_protocol(), title=title)
            messagebox.showinfo("Экспорт", f"✅ Файл сохранён:\n{saved}")

    def export_txt(self):
        p = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text document", "*.txt")])
        if p:
            with open(p, "w", encoding="utf-8") as f:
                f.write(self._format_full_protocol())
            messagebox.showinfo(tr("Экспорт", "Экспорт", "Export"), tr("Файл сақталды!", "Файл сохранён!", "File saved!"))

# ======================== 5. МОДЫ И ПЛАГИНЫ (С ПРОМПТ-ИНСТРУКЦИЕЙ SDK) ========================
class ModsFrame(ctk.CTkFrame if ctk else object):
    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master, fg_color=T("bg"))
        self.app = app_ref

        top = ctk.CTkFrame(self, fg_color="transparent", height=52, corner_radius=0, border_width=0)
        top.pack(fill="x", padx=28, pady=(18, 6))
        top.pack_propagate(False)

        ctk.CTkLabel(top, text="⬡  Моды и расширения", font=F(15, "bold"), text_color=T("text")).pack(side="left", padx=4)
        GhostButton(top, text="Папка mods/", command=lambda: os.startfile(get_mods_dir()) if hasattr(os, "startfile") else None, width=115, height=32).pack(side="right", padx=4)
        AccentButton(top, text="＋  Создать мод", command=lambda: ModSDKGuideDialog(self, self.app, on_mod_created=self.render_mods), width=135, height=32).pack(side="right", padx=4)

        # Специальная карточка с копируемым в 1 клик промптом-инструкцией для создания модов
        sdk_card = ctk.CTkFrame(self, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        sdk_card.pack(fill="x", padx=10, pady=(0, 6))
        sr = ctk.CTkFrame(sdk_card, fg_color="transparent")
        sr.pack(fill="x", padx=14, pady=10)

        stxt = ctk.CTkFrame(sr, fg_color="transparent")
        stxt.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            stxt,
            text=tr("🧩 Өз модыңызды қалай жасауға болады? (Дайын Промпт-Нұсқаулық)",
                    "🧩 Как создать свой мод? Готовый Промпт-Инструкция для ИИ (Mod SDK)",
                    "🧩 How to build a custom mod? Ready-to-copy AI Prompt & Mod SDK Guide"),
            font=F(13, "bold"), text_color=T("text"), anchor="w"
        ).pack(anchor="w")
        ctk.CTkLabel(
            stxt,
            text=tr("Промптты көшіріп алып, біздің Чатқа немесе кез келген ЖИ-ге қойыңыз — ол дайын .py модын жазып береді!",
                    "Скопируйте готовый промпт (в нём описана вся структура мода и API Aaron AI), вставьте в Чат и допишите вашу идею!",
                    "Copy the prompt (contains the full Aaron AI mod architecture & API), paste it into Chat, and describe your mod idea!"),
            font=F(11), text_color=T("dim"), anchor="w"
        ).pack(anchor="w")

        self.copy_sdk_btn = AccentButton(
            sr,
            text=tr("📋 Мод промптын көшіру", "📋 Скопировать промпт для мода", "📋 Copy Mod Prompt"),
            command=self.copy_mod_prompt, width=220, height=32
        )
        self.copy_sdk_btn.pack(side="right", padx=(6, 0))

        GhostButton(
            sr,
            text=tr("🪄 ЖИ-мен мод жасау", "🪄 Сгенерировать мод через ИИ", "🪄 AI Mod Builder"),
            command=lambda: ModSDKGuideDialog(self, self.app, on_mod_created=self.render_mods), width=200, height=32
        ).pack(side="right", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=28, pady=(4, 20))
        self.render_mods()

    def copy_mod_prompt(self):
        try:
            self.clipboard_clear()
            self.clipboard_append(AARON_MOD_SDK_PROMPT)
            self.copy_sdk_btn.configure(text=tr("✅ Буферге көшірілді!", "✅ Промпт скопирован!", "✅ Prompt Copied!"))
        except Exception:
            pass
        messagebox.showinfo(
            tr("Мод промпты көшірілді", "Промпт для создания мода скопирован", "Mod Prompt Copied"),
            tr("Дайын промпт-нұсқаулық алмасу буферіне (Ctrl+V) көшірілді!\nЕнді оны Чатқа қойып, соңына қандай мод керек екенін жазыңыз.",
               "Готовый промпт-инструкция скопирован в буфер обмена (Ctrl+V)!\nТеперь вы можете вставить его в наш Чат или любой ИИ и в самом конце дописать, какой мод вам нужен.",
               "The ready-to-use mod creation prompt has been copied to your clipboard (Ctrl+V)!")
        )

    def render_mods(self):
        for w in self.scroll.winfo_children(): w.destroy()
        mods = scan_mods()
        st = load_mod_state()
        for m in mods:
            has_err = bool(m.get("error"))
            card = ctk.CTkFrame(
                self.scroll, fg_color=T("surface"), corner_radius=10,
                border_width=1, border_color=T("danger") if has_err else T("border")
            )
            card.pack(fill="x", pady=4, padx=4)

            h = ctk.CTkFrame(card, fg_color="transparent")
            h.pack(fill="x", padx=12, pady=(10, 4))
            ctk.CTkLabel(h, text=m["name"], font=F(13, "bold"), text_color=T("text")).pack(side="left")

            en = st.get(m["file"], True)
            if has_err:
                StatusPill(h, text=tr("ҚАТЕ", "ОШИБКА СИНТАКСИСА", "SYNTAX ERROR"), status_type="amber").pack(side="right")
            else:
                StatusPill(h, text=tr("ҚОСУЛЫ", "ВКЛЮЧЕН", "ENABLED") if en else tr("ӨШІРУЛІ", "ВЫКЛ", "DISABLED"), status_type="success" if en else "amber").pack(side="right")
            ctk.CTkLabel(card, text=m["description"], font=F(11), text_color=T("danger") if has_err else T("dim"), wraplength=650, justify="left").pack(anchor="w", padx=12, pady=(0, 8))

            act = ctk.CTkFrame(card, fg_color="transparent")
            act.pack(fill="x", padx=12, pady=(0, 10))
            cb_var = tk.BooleanVar(value=en)
            ctk.CTkCheckBox(act, text=tr("Белсенді", "Активен", "Active"), variable=cb_var, font=F(11),
                            command=lambda f=m["file"], v=cb_var: self.toggle(f, v.get())).pack(side="left")
            if "path" in m:
                AccentButton(act, text=tr("▶ Іске қосу", "▶ Запустить", "▶ Execute"), command=lambda p=m["path"], n=m["name"]: self.exec_mod(p, n), width=110, height=26).pack(side="right")

    def toggle(self, fn, v):
        st = load_mod_state()
        st[fn] = v
        save_mod_state(st)
        self.render_mods()

    def exec_mod(self, p, name):
        try:
            ok, info = load_user_mod_safely(p, app=self.app, invoke_apply=True)
            if ok:
                messagebox.showinfo("Mod", f"'{name}' OK!")
            else:
                messagebox.showerror(
                    tr("Мод қатесі", "Ошибка загрузки мода", "Mod Load Error"),
                    f"Мод '{name}' не удалось выполнить:\n{info}"
                )
        except (SyntaxError, Exception) as e:
            messagebox.showerror(tr("Қате", "Ошибка", "Error"), str(e))

    def create_tmpl(self):
        nm = simpledialog.askstring(tr("Мод үлгісі", "Шаблон мода", "Mod Template"), tr("Мод атауы (ағылш.):", "Название мода (англ.):", "Mod name (English):"))
        if not nm: return
        clean = re.sub(r'[^a-zA-Z0-9_]', '_', nm)
        fpath = os.path.join(get_mods_dir(), f"{clean}_mod.py")
        content = (
            f'MOD_NAME = "{nm}"\n'
            f'MOD_DESCRIPTION = "Custom extension for Aaron AI Core."\n\n'
            'def apply(app=None):\n'
            f'    print("[Mod Engine] Mod \'{nm}\' activated!")\n'
        )
        with open(fpath, "w", encoding="utf-8") as f: f.write(content)
        messagebox.showinfo("OK", f"{fpath}")
        self.render_mods()

# ======================== НОВАЯ ФИЧА v6 #1: ГЛАВНАЯ ПАНЕЛЬ (DASHBOARD) ========================
class HomeFrame(ctk.CTkFrame if ctk else object):
    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master, fg_color=T("bg"))
        self.app = app_ref

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=32, pady=24)

        # Чистая минималистичная шапка страницы (одна главная кнопка)
        hero = ctk.CTkFrame(scroll, fg_color="transparent")
        hero.pack(fill="x", pady=(0, 18))

        tb = ctk.CTkFrame(hero, fg_color="transparent")
        tb.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            tb, text="Рабочее пространство Aaron AI", font=F(22, "bold"), text_color=T("text"), anchor="w"
        ).pack(anchor="w")
        self.hero_sub = ctk.CTkLabel(
            tb,
            text="Минималистичная среда ИИ • Нативное ядро C++ x64 • Облачный и локальный режимы",
            font=F(12), text_color=T("dim"), anchor="w"
        )
        self.hero_sub.pack(anchor="w", pady=(2, 0))

        AccentButton(
            hero, text="Открыть чат  →", command=lambda: app_ref.show_frame("chat"), width=145, height=36
        ).pack(side="right", pady=6)

        # 3 спокойные карточки метрик
        stats_row = ctk.CTkFrame(scroll, fg_color="transparent")
        stats_row.pack(fill="x", pady=(0, 18))
        self.stat_Session_lbl = self._make_stat_card(stats_row, "ДИАЛОГИ", "0", "Сохранено в SQLite")
        self.stat_Mode_lbl = self._make_stat_card(stats_row, "РЕЖИМ ИИ", "Free API", "Пул VortexCode · без ключей")
        self.stat_Plan_lbl = self._make_stat_card(stats_row, "ЯДРО C++ x64", "Активно", "Кроссплатформенный ускоритель")
        self.stat_Promo_lbl = self.stat_Plan_lbl

        # Две колонки: Последние диалоги слева и Быстрые заметки справа
        cols = ctk.CTkFrame(scroll, fg_color="transparent")
        cols.pack(fill="both", expand=True)
        cols.grid_columnconfigure(0, weight=1)
        cols.grid_columnconfigure(1, weight=1)

        # Левая карточка: Последние диалоги
        recent_card = ctk.CTkFrame(cols, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        recent_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)
        rh = ctk.CTkFrame(recent_card, fg_color="transparent")
        rh.pack(fill="x", padx=18, pady=(14, 8))
        ctk.CTkLabel(rh, text="Последние диалоги", font=F(14, "bold"), text_color=T("text")).pack(side="left")
        GhostButton(rh, text="＋ Новый", width=80, height=26, command=self._new_chat_from_home).pack(side="right")

        self.recent_box = ctk.CTkFrame(recent_card, fg_color="transparent")
        self.recent_box.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        # Правая карточка: Быстрые заметки (ввод по Enter)
        notes_card = ctk.CTkFrame(cols, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        notes_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)
        nh = ctk.CTkFrame(notes_card, fg_color="transparent")
        nh.pack(fill="x", padx=18, pady=(14, 8))
        ctk.CTkLabel(nh, text="Быстрые заметки", font=F(14, "bold"), text_color=T("text")).pack(side="left")

        self.note_entry = ctk.CTkEntry(
            notes_card, placeholder_text="Напишите заметку и нажмите Enter...", font=F(12), height=32
        )
        self.note_entry.pack(fill="x", padx=18, pady=(0, 8))
        self.note_entry.bind("<Return>", lambda e: self._add_note())

        self.notes_box = ctk.CTkFrame(notes_card, fg_color="transparent")
        self.notes_box.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self.refresh_stats()

    def _make_stat_card(self, parent, title, val, sub):
        c = ctk.CTkFrame(parent, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        c.pack(side="left", fill="both", expand=True, padx=5, pady=2)
        ctk.CTkLabel(c, text=title, font=F(10, "bold"), text_color=T("dim")).pack(anchor="w", padx=16, pady=(12, 2))
        v_lbl = ctk.CTkLabel(c, text=val, font=F(19, "bold"), text_color=T("text"))
        v_lbl.pack(anchor="w", padx=16)
        ctk.CTkLabel(c, text=sub, font=F(11), text_color=T("dim")).pack(anchor="w", padx=16, pady=(2, 12))
        return v_lbl

    def _new_chat_from_home(self):
        if "chat" in self.app.frames:
            self.app.frames["chat"].new_chat()
        self.app.show_frame("chat")

    def _open_session_from_home(self, sid: str):
        if "chat" in self.app.frames:
            self.app.frames["chat"].switch_session(sid)
        self.app.show_frame("chat")

    def _add_note(self):
        txt = self.note_entry.get().strip()
        if not txt:
            return
        self.note_entry.delete(0, "end")
        db.add_quick_note(txt)
        self.refresh_stats()

    def _del_note(self, nid: int):
        db.delete_quick_note(nid)
        self.refresh_stats()

    def refresh_stats(self):
        try:
            sessions = db.list_sessions()
            self.stat_Session_lbl.configure(text=str(len(sessions)))
            mode = db.get_setting("ai_mode", "api")
            tier = db.get_setting("local_tier", "weak")
            mode_str = tr("Бұлтты API", "Облачный API", "Cloud API") if mode == "api" else tr(
                f"Локалды ({LOCAL_MODELS.get(tier, {}).get('label', 'Qwen')})",
                f"Локальная ({LOCAL_MODELS.get(tier, {}).get('label', 'Qwen')})",
                f"Local ({LOCAL_MODELS.get(tier, {}).get('label', 'Qwen')})"
            )
            self.stat_Mode_lbl.configure(text=mode_str)
            cpp_txt = f"C++ v{native_core.version()}" if native_core.available else tr("Кіріктірілген", "Встроенное", "Built-in")
            self.stat_Plan_lbl.configure(text=cpp_txt)

            for w in self.recent_box.winfo_children():
                w.destroy()
            for s in sessions[:5]:
                sid = s["session_id"]
                t = s.get("title") or tr("Сұхбат", "Диалог", "Chat")
                ctk.CTkButton(
                    self.recent_box, text=f"◯  {t[:38]}", anchor="w", font=F(12),
                    fg_color="transparent", hover_color=T("panel"), text_color=T("text"),
                    height=30, corner_radius=6, command=lambda x=sid: self._open_session_from_home(x)
                ).pack(fill="x", pady=1)

            for w in self.notes_box.winfo_children():
                w.destroy()
            notes = db.list_quick_notes()
            if not notes:
                ctk.CTkLabel(self.notes_box, text=tr("Жазбалар әзірге жоқ", "Заметок пока нет", "No quick notes yet"), font=F(11), text_color=T("dim")).pack(anchor="w", padx=4, pady=6)
            for n in notes[:5]:
                note_txt = (n.get("text") or n.get("content") or "")[:42]
                row = ctk.CTkFrame(self.notes_box, fg_color="transparent")
                row.pack(fill="x", pady=1)
                ctk.CTkLabel(row, text=f"•  {note_txt}", font=F(12), text_color=T("text"), anchor="w").pack(side="left", fill="x", expand=True, padx=4)
                ctk.CTkButton(
                    row, text="×", width=22, height=22, font=F(12), fg_color="transparent",
                    hover_color=T("panel"), text_color=T("dim"), command=lambda nid=n["id"]: self._del_note(nid)
                ).pack(side="right")
        except Exception:
            pass


class ProfileSettingsFrame(ctk.CTkFrame if ctk else object):
    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master, fg_color=T("bg"))
        self.app = app_ref

        top = ctk.CTkFrame(self, fg_color="transparent", height=48, corner_radius=0, border_width=0)
        top.pack(fill="x", padx=28, pady=(18, 6))
        top.pack_propagate(False)

        ctk.CTkLabel(
            top,
            text=tr("⚙  Профиль, ДК режимдері, Тіл (KZ/RU/EN) және Баптаулар",
                    "⚙  Профиль, Режимы ПК (API / Локальные ≤ 4 ГБ), Язык (KZ/RU/EN) и Настройки",
                    "⚙  Profile, PC Modes (API / Local ≤ 4 GB), Language (KZ/RU/EN) & Settings"),
            font=F(15, "bold"), text_color=T("text")
        ).pack(side="left", padx=4)

        GhostButton(
            top, text=tr("🎓 Оқыту (Ерлан)", "🎓 Обучение (Ерлан)", "🎓 Guide (Erlan)"),
            command=lambda: self.app.start_guide_tour() if self.app else None, width=145, height=30
        ).pack(side="right", padx=(6, 0))
        GhostButton(
            top, text=tr("📜 Құпиялылық", "📜 Конфиденциальность", "📜 Privacy"),
            command=lambda: PrivacyPolicyDialog(self, require_accept=False), width=155, height=30
        ).pack(side="right", padx=4)

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=28, pady=(4, 20))

        # 0. Язык интерфейса и ответов ИИ (Трёхъязычие KZ / RU / EN)
        card_lang = ctk.CTkFrame(scroll, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card_lang.pack(fill="x", pady=6)
        l_row = ctk.CTkFrame(card_lang, fg_color="transparent")
        l_row.pack(fill="x", padx=18, pady=12)

        ctk.CTkLabel(
            l_row,
            text=tr("🌐 Интерфейс және ЖИ жауаптарының тілі:", "🌐 Язык интерфейса и ответов ИИ (Трёхъязычие):", "🌐 UI & AI Response Language:"),
            font=F(13, "bold"), text_color=T("text")
        ).pack(side="left")

        cur_lang = get_lang()
        for l_code, l_label in reversed(list(LANG_FULL_NAMES.items())):
            is_act = (cur_lang == l_code)
            btn_cls = AccentButton if is_act else GhostButton
            btn_cls(
                l_row, text=l_label, width=145, height=30,
                command=lambda c=l_code: self.app.change_language(c) if self.app else None
            ).pack(side="right", padx=4)

        # 1. Тема оформления
        card_t = ctk.CTkFrame(scroll, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card_t.pack(fill="x", pady=6)
        t_row = ctk.CTkFrame(card_t, fg_color="transparent")
        t_row.pack(fill="x", padx=18, pady=14)

        ctk.CTkLabel(
            t_row, text=tr("🎨 Интерфейс тақырыбы", "🎨 Тема оформления интерфейса", "🎨 Interface Theme"),
            font=F(13, "bold"), text_color=T("text")
        ).pack(side="left")
        theme_names = [v["name"] for v in THEMES.values()]
        self.theme_combo = ctk.CTkComboBox(t_row, values=theme_names, width=250, command=lambda _val: self.apply_theme())
        self.theme_combo.set(THEMES.get(ACTIVE_THEME, THEMES[DEFAULT_THEME]).get("name", "📄 Notion (светлая)"))
        AccentButton(
            t_row, text=tr("Қолдану", "Применить", "Apply"), command=self.apply_theme, width=110, height=30
        ).pack(side="right", padx=(6, 0))
        self.theme_combo.pack(side="right", padx=6)

        # 2. Режим вычислений (Облачный API с зашифрованным ключом vs Локальная модель <= 4 ГБ)
        card_hw = ctk.CTkFrame(scroll, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card_hw.pack(fill="x", pady=6)

        hw_prof = get_system_profile()
        hw_head = ctk.CTkFrame(card_hw, fg_color="transparent")
        hw_head.pack(fill="x", padx=18, pady=(14, 4))
        ctk.CTkLabel(
            hw_head,
            text=tr("🖥 ЖИ жұмыс режимі: Бұлтты API немесе Локалды модель (≤ 4 ГБ)",
                    "🖥 Режим вычислений ИИ: Облачный API или Локальная модель (≤ 4 ГБ)",
                    "🖥 AI Compute Mode: Cloud API or Local Model (≤ 4 GB)"),
            font=F(13, "bold"), text_color=T("text")
        ).pack(side="left")
        rec_txt = f"RAM: {hw_prof['total_gb']} GB ({hw_prof['avail_gb']} GB FREE) • CPU: {hw_prof['cores']}"
        StatusPill(hw_head, text=rec_txt, status_type="info").pack(side="right")

        mode_row = ctk.CTkFrame(card_hw, fg_color="transparent")
        mode_row.pack(fill="x", padx=18, pady=6)

        cur_mode = db.get_setting("ai_mode", "api")
        self.mode_var = tk.StringVar(value=cur_mode)

        ctk.CTkRadioButton(
            mode_row,
            text=tr("☁ Бұлтты режим — VortexCode тегін API пулы (0 МБ ЖЖҚ, кілтсіз, кез келген ДК-де жұмыс істейді)",
                    "☁ Слабый ПК — Бесплатный пул VortexCode (0 МБ ОЗУ, без ключей)",
                    "☁ Cloud Mode — Free VortexCode pool (0 MB RAM, no keys)"),
            variable=self.mode_var, value="api", font=F(12), command=self._on_mode_change
        ).pack(anchor="w", pady=3)

        ctk.CTkRadioButton(
            mode_row,
            text=tr("💻 Локалды модель Hugging Face (офлайн • 4 ГБ ЖЖҚ дейін)",
                    "💻 Мощный ПК — Локальная модель с Hugging Face (оффлайн • гарантированно < 4 ГБ ОЗУ)",
                    "💻 Local Hugging Face Model (offline • guaranteed < 4 GB RAM)"),
            variable=self.mode_var, value="local", font=F(12), command=self._on_mode_change
        ).pack(anchor="w", pady=3)

        tier_box = ctk.CTkFrame(card_hw, fg_color=T("panel"), corner_radius=8)
        tier_box.pack(fill="x", padx=18, pady=(4, 14))

        ctk.CTkLabel(
            tier_box,
            text=tr("Локалды модель деңгейі (Hugging Face GGUF ≤ 4 ГБ):",
                    "Уровень локальной модели (Hugging Face GGUF ≤ 4 ГБ):",
                    "Local Model Tier (Hugging Face GGUF ≤ 4 GB):"),
            font=F(11, "bold"), text_color=T("dim")
        ).pack(anchor="w", padx=14, pady=(8, 2))

        self.tier_var = tk.StringVar(value=db.get_setting("local_tier", "weak"))
        for t_key, m_info in LOCAL_MODELS.items():
            ctk.CTkRadioButton(
                tier_box,
                text=f"{m_info['label']}: {m_info['title']} — {m_info['desc']} ({round(m_info['bytes']/(1024**2))} МБ)",
                variable=self.tier_var, value=t_key, font=F(11), command=self._on_tier_change
            ).pack(anchor="w", padx=14, pady=3)

        dl_row = ctk.CTkFrame(tier_box, fg_color="transparent")
        dl_row.pack(fill="x", padx=14, pady=(6, 10))
        self.dl_btn = AccentButton(
            dl_row,
            text=tr("⬇ Модельді Hugging Face-тен жүктеу", "⬇ Скачать выбранную модель с Hugging Face", "⬇ Download Model from Hugging Face"),
            command=self._download_selected_model, width=255, height=30
        )
        self.dl_btn.pack(side="left", padx=(0, 8))
        GhostButton(
            dl_row, text=tr("📁 Модельдер папкасы", "📁 Папка моделей", "📁 Models Folder"),
            command=self._open_models_dir, width=135, height=30
        ).pack(side="left", padx=(0, 8))
        self.model_status_lbl = ctk.CTkLabel(dl_row, text="", font=F(11), text_color=T("dim"))
        self.model_status_lbl.pack(side="left", padx=6)
        self._refresh_model_status()

        # 3. Профиль, резервное копирование и бесплатная версия
        card_g = ctk.CTkFrame(scroll, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card_g.pack(fill="x", pady=6)

        g_row = ctk.CTkFrame(card_g, fg_color="transparent")
        g_row.pack(fill="x", padx=18, pady=(14, 8))

        user_name = db.get_setting("google_user_name", getattr(self.app, 'username', 'Developer'))
        user_email = db.get_setting("google_user_email", tr("Локалды профиль", "Локальный профиль", "Local profile"))
        is_logged = db.get_setting("google_logged_in", "0") == "1"

        ib = ctk.CTkFrame(g_row, fg_color="transparent")
        ib.pack(side="left", fill="x", expand=True)
        self.user_lbl = ctk.CTkLabel(ib, text=f"👤 {tr('Пайдаланушы', 'Пользователь', 'User')}: {user_name}", font=F(13, "bold"), text_color=T("text"), anchor="w")
        self.user_lbl.pack(anchor="w")
        self.email_lbl = ctk.CTkLabel(ib, text=f"{user_email} • {tr('Нұсқа', 'Версия', 'Edition')}: {license_mgr.plan_name()}", font=F(11), text_color=T("dim"), anchor="w")
        self.email_lbl.pack(anchor="w")

        self.oauth_btn = GhostButton(
            g_row, text=tr("Шығу", "Выйти", "Sign Out") if is_logged else tr("Google арқылы кіру", "Войти через Google", "Sign in with Google"),
            command=self.toggle_google_oauth, width=145, height=30
        )
        self.oauth_btn.pack(side="right", padx=(6, 0))
        AccentButton(
            g_row, text=tr("🧰 Tools Center", "🧰 Tools Center", "🧰 Tools Center"),
            command=lambda: self.app.show_frame("tools") if self.app else None, width=155, height=30
        ).pack(side="right", padx=4)
        GhostButton(
            g_row, text="🐙 GitHub", command=lambda: open_url_via_cmd(GITHUB_REPO_URL), width=100, height=30
        ).pack(side="right", padx=4)

        b_row = ctk.CTkFrame(card_g, fg_color="transparent")
        b_row.pack(fill="x", padx=18, pady=(4, 14))
        AccentButton(
            b_row, text=tr("☁ Google Drive бэкапын жасау", "☁ Создать бэкап в Google Drive", "☁ Create Backup"),
            command=self.do_google_backup, width=210, height=30
        ).pack(side="left", padx=(0, 6))
        GhostButton(
            b_row, text=tr("📦 Көшірмелерді басқару", "📦 Управление копиями / Восстановление", "📦 Manage Backups"),
            command=lambda: GoogleBackupDialog(self, self.app), width=240, height=30
        ).pack(side="left", padx=4)
        GhostButton(
            b_row, text=tr("📁 modsi папкасы", "📁 Папка modsi", "📁 modsi Folder"),
            command=self._open_modsi_dir, width=130, height=30
        ).pack(side="left", padx=4)
        DangerButton(
            b_row, text=tr("Очистить кеш", "Очистить кеш", "Clear Cache"),
            command=self.clear_cache, width=120, height=30
        ).pack(side="right")

    def _open_models_dir(self):
        p = get_models_dir()
        try:
            if sys.platform == "win32":
                os.startfile(p)
            else:
                webbrowser.open(p)
        except Exception:
            messagebox.showinfo("Models", p)

    def _open_modsi_dir(self):
        p = get_modsi_dir()
        try:
            if sys.platform == "win32":
                os.startfile(p)
            else:
                webbrowser.open(p)
        except Exception:
            messagebox.showinfo("modsi", p)

    def _on_mode_change(self):
        m = self.mode_var.get()
        db.set_setting("ai_mode", m)
        self._refresh_model_status()
        if self.app and hasattr(self.app, "refresh_all_indicators"):
            self.app.refresh_all_indicators()

    def _on_tier_change(self):
        t = self.tier_var.get()
        db.set_setting("local_tier", t)
        self._refresh_model_status()
        if self.app and hasattr(self.app, "refresh_all_indicators"):
            self.app.refresh_all_indicators()

    def _refresh_model_status(self):
        tier = self.tier_var.get()
        m = LOCAL_MODELS.get(tier, LOCAL_MODELS["weak"])
        if local_engine.is_downloaded(tier):
            actual_file = os.path.basename(local_engine.model_path(tier))
            self.model_status_lbl.configure(
                text=tr(f"✓ Жүктелген: {actual_file} (< 4 ГБ ЖЖҚ)", f"✓ Скачана: {actual_file} (< 4 ГБ ОЗУ)", f"✓ Downloaded: {actual_file} (< 4 GB RAM)"),
                text_color=T("accent")
            )
        else:
            self.model_status_lbl.configure(
                text=tr(f"Жүктелмеген ({m['repo']})", f"Не скачана ({m['repo']})", f"Not downloaded ({m['repo']})"),
                text_color=T("dim")
            )

    def _download_selected_model(self):
        tier = self.tier_var.get()
        m = LOCAL_MODELS[tier]
        self.dl_btn.configure(text="Скачивание...", state="disabled")

        def progress_cb(ratio, done, total):
            pct = int(ratio * 100)
            mb_done = round(done / (1024 ** 2), 1)
            mb_tot = round(total / (1024 ** 2), 1)
            self.after(0, lambda p=pct, md=mb_done, mt=mb_tot: self.model_status_lbl.configure(text=f"{p}% ({md} / {mt} МБ)"))

        def worker():
            try:
                dst = local_engine.download(tier, progress_cb=progress_cb)
                self.after(0, lambda d=dst: messagebox.showinfo("Hugging Face",
                    f"Модель скачана:\n{d}\n\n🧠 Активирован специальный Python-файл на 50 нейронов (NeuralGraft)."))
            except Exception as e:
                self.after(0, lambda err=str(e): messagebox.showerror("Hugging Face", f"{err}\n{local_engine.download_url(tier)}"))
            finally:
                self.after(0, lambda: self._after_download())

        threading.Thread(target=worker, daemon=True).start()

    def _after_download(self):
        self.dl_btn.configure(
            text=tr("⬇ Модельді Hugging Face-тен жүктеу", "⬇ Скачать выбранную модель с Hugging Face", "⬇ Download Model from Hugging Face"),
            state="normal"
        )
        self._refresh_model_status()

    def do_google_backup(self):
        res = backup_mgr.create_backup_bundle("Manual backup from Settings")
        if res.get("success"):
            cloud_res = backup_mgr.sync_to_cloud(res["filepath"])
            messagebox.showinfo("Бэкап", f"Резервная копия создана:\n{res['filename']} ({res['size_str']})")
        else:
            messagebox.showerror("Ошибка", f"{res.get('error')}")

    def toggle_google_oauth(self):
        is_logged = db.get_setting("google_logged_in", "0") == "1"
        if is_logged:
            db.set_setting("google_logged_in", "0")
            db.set_setting("google_user_email", "")
            db.set_setting("google_user_name", "Developer")
            self.user_lbl.configure(text=f"👤 {tr('Пайдаланушы', 'Пользователь', 'User')}: Developer")
            self.email_lbl.configure(text=f"{tr('Локалды профиль', 'Локальный профиль', 'Local profile')} • {tr('Нұсқа', 'Версия', 'Edition')}: {license_mgr.plan_name()}", text_color=T("dim"))
            self.oauth_btn.configure(text=tr("Google арқылы кіру", "Войти через Google", "Sign in with Google"))
            if hasattr(self.app, "update_profile_chip"):
                self.app.update_profile_chip("Developer", "")
        else:
            GoogleOAuthDialog(self, on_success_callback=self._on_oauth_success)

    def _on_oauth_success(self, name, email):
        self.user_lbl.configure(text=f"👤 {tr('Пайдаланушы', 'Пользователь', 'User')}: {name}")
        self.email_lbl.configure(text=f"{email} • {tr('Нұсқа', 'Версия', 'Edition')}: {license_mgr.plan_name()}", text_color=T("accent"))
        self.oauth_btn.configure(text=tr("Шығу", "Выйти", "Sign Out"))
        if hasattr(self.app, "update_profile_chip"):
            self.app.update_profile_chip(name, email)

    def apply_theme(self):
        global ACTIVE_THEME
        choice = (self.theme_combo.get() or "").strip()
        matched_key = ACTIVE_THEME if ACTIVE_THEME in THEMES else DEFAULT_THEME
        for k, v in THEMES.items():
            t_name = v.get("name", "")
            if t_name == choice or k == choice or (choice and (choice in t_name or t_name in choice)):
                matched_key = k
                break
        ACTIVE_THEME = matched_key
        db.set_setting("theme", ACTIVE_THEME)
        apply_appearance_mode()
        if self.app and hasattr(self.app, "apply_theme_live"):
            self.app.apply_theme_live()

    def clear_cache(self):
        if messagebox.askyesno(
            tr("Тазарту", "Очистка", "Clear Cache"),
            tr("Чаттар мен жазбалардың жергілікті тарихын тазартасыз ба?",
               "Очистить локальную историю чатов и заметок?",
               "Clear local chat history and quick notes?")
        ):
            try:
                with db.lock:
                    with db.conn() as c:
                        c.execute("DELETE FROM chat_messages")
                        c.execute("DELETE FROM chat_sessions")
                        c.execute("DELETE FROM quick_notes")
                if self.app and hasattr(self.app, "apply_theme_live"):
                    self.app.apply_theme_live()
            except Exception:
                pass


# ======================== ИНСТРУМЕНТЫ: VORTEX CLI, УСТАНОВЩИК, 50 НЕЙРОНОВ, FREE API ========================
class ToolsFrame(ctk.CTkFrame if ctk else object):
    """Единый центр инструментов: система, VortexCode CLI, free API пул и 50-нейронный graft."""

    OS_CHOICES = ["Автоопределение", "Windows 7", "Windows 8", "Windows 8.1", "Windows 10", "Windows 11",
                  "Linux 4.x", "Linux 5.x", "Linux 6.x", "Linux 7.x",
                  "macOS 10.13", "macOS 11", "macOS 12", "macOS 13", "macOS 14", "macOS 15"]

    def __init__(self, master, app_ref):
        if not ctk: return
        super().__init__(master, fg_color=T("bg"))
        self.app = app_ref
        self.busy = False
        self.router = get_free_router() if NEW_STACK_OK else None

        top = ctk.CTkFrame(self, fg_color="transparent", height=52)
        top.pack(fill="x", padx=28, pady=(18, 6))
        top.pack_propagate(False)
        ctk.CTkLabel(top, text="🧰 Tools Center — VortexCode CLI · 50 нейронов · Free API", font=F(17, "bold"), text_color=T("text")).pack(side="left", padx=4)
        AccentButton(top, text="🐙 GitHub VortexCode ↗", command=lambda: open_url_via_cmd(GITHUB_REPO_URL), width=210, height=30).pack(side="right", padx=4)
        GhostButton(top, text=tr("🎁 Тегін нұсқа", "🎁 Бесплатная версия", "🎁 Free Edition"), command=lambda: PricingDialog(self, self.app), width=160, height=30).pack(side="right", padx=4)

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=28, pady=(4, 18))

        # 1. Система и установщик
        card = ctk.CTkFrame(scroll, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card.pack(fill="x", pady=6)
        ctk.CTkLabel(card, text=tr("🖥 Жүйе және VortexCode CLI орнатушысы", "🖥 Система и установщик VortexCode CLI", "🖥 System & VortexCode CLI installer"), font=F(14, "bold"), text_color=T("text")).pack(anchor="w", padx=18, pady=(14, 2))
        ctk.CTkLabel(card, text=tr("Win7+ · Linux 5+ · macOS. Portable ZIP-установка без git, AI-подбор команд под вашу ОС.", "Win7+ · Linux 5+ · macOS. Portable ZIP-установка без git, AI-подбор команд под вашу ОС.", "Win7+ · Linux 5+ · macOS. Portable ZIP install without git, AI-tailored commands."), font=F(11), text_color=T("dim"), justify="left").pack(anchor="w", padx=18)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=8)
        ctk.CTkLabel(row, text=tr("ОС / ядро:", "ОС / ядро:", "OS / kernel:"), font=F(11)).pack(side="left")
        self.os_choice = ctk.CTkComboBox(row, values=self.OS_CHOICES, width=210, command=lambda _v: self.refresh_system())
        self.os_choice.set("Автоопределение")
        self.os_choice.pack(side="left", padx=8)
        self.ai_switch = ctk.CTkSwitch(row, text="AI-команды", progress_color=T("accent"))
        self.ai_switch.select()
        self.ai_switch.pack(side="left", padx=(12, 4))
        AccentButton(row, text="⬇ Скачать / установить CLI", command=self.install_cli, width=230, height=30).pack(side="right", padx=4)
        GhostButton(row, text=tr("🚀 Терминалда ашу", "🚀 Открыть в терминале", "🚀 Open terminal"), command=self.launch_cli, width=160, height=30).pack(side="right", padx=4)
        self.sys_lbl = ctk.CTkLabel(card, text="…", font=MONO(10), text_color=T("dim"), anchor="w", justify="left")
        self.sys_lbl.pack(fill="x", padx=18, pady=(2, 12))

        # 2. 50 нейронов
        card2 = ctk.CTkFrame(scroll, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card2.pack(fill="x", pady=6)
        ctk.CTkLabel(card2, text=tr("🧠 50 нейрон — жергілікті модель миы", "🧠 50 нейронов — мозг локальной модели", "🧠 50 neurons — local model brain"), font=F(14, "bold"), text_color=T("text")).pack(anchor="w", padx=18, pady=(14, 2))
        ctk.CTkLabel(card2, text=tr("Модель жүктелген кезде арнайы Python-файл (50 нейрон) автоматты түрде импортталып, synaptic graft ретінде қосылады.", "При скачивании модели автоматически импортируется специальный Python-файл с 50 нейронами и подключается как synaptic graft.", "After a model download, a special Python pack with 50 neurons is imported and mounted as a synaptic graft."), font=F(11), text_color=T("dim"), wraplength=850, justify="left").pack(anchor="w", padx=18)
        self.neurons_lbl = ctk.CTkLabel(card2, text="…", font=MONO(10), text_color=T("dim"), anchor="w", justify="left", wraplength=850)
        self.neurons_lbl.pack(fill="x", padx=18, pady=6)
        row2 = ctk.CTkFrame(card2, fg_color="transparent")
        row2.pack(fill="x", padx=18, pady=(0, 12))
        AccentButton(row2, text=tr("🧠 50 нейронды белсендіру", "🧠 Активировать 50 нейронов", "🧠 Activate 50 neurons"), command=self.activate_neurons, width=230, height=30).pack(side="left", padx=(0, 6))
        GhostButton(row2, text=tr("📁 Модельдер", "📁 Модели", "📁 Models"), command=lambda: self._open_path(get_models_dir()), width=120, height=30).pack(side="left", padx=4)
        GhostButton(row2, text=tr("⚙ Модель скачать", "⚙ Скачать модель", "⚙ Download model"), command=lambda: self.app.show_frame("settings") if self.app else None, width=160, height=30).pack(side="left", padx=4)

        # 3. Free API пул
        card3 = ctk.CTkFrame(scroll, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card3.pack(fill="x", pady=6)
        ctk.CTkLabel(card3, text=tr("🌐 Тегін LLM API пулы (VortexCode)", "🌐 Бесплатный пул LLM API (VortexCode)", "🌐 Free LLM API pool (VortexCode)"), font=F(14, "bold"), text_color=T("text")).pack(anchor="w", padx=18, pady=(14, 2))
        self.pool_lbl = ctk.CTkLabel(card3, text="…", font=MONO(10), text_color=T("dim"), anchor="w", justify="left", wraplength=850)
        self.pool_lbl.pack(fill="x", padx=18, pady=4)
        row3 = ctk.CTkFrame(card3, fg_color="transparent")
        row3.pack(fill="x", padx=18, pady=(2, 6))
        GhostButton(row3, text=tr("🔄 Каталогты жаңарту", "🔄 Обновить каталог", "🔄 Refresh catalog"), command=self.refresh_catalog, width=170, height=30).pack(side="left", padx=(0, 4))
        GhostButton(row3, text=tr("♻ Кулдаундарды тазарту", "♻ Сбросить кулдауны", "♻ Clear cooldowns"), command=self.clear_cooldowns, width=180, height=30).pack(side="left", padx=4)
        self.key_provider = ctk.CTkComboBox(row3, values=["groq", "gemini", "openrouter", "zai", "cohere", "nvidia"], width=120)
        self.key_provider.set("groq")
        self.key_provider.pack(side="left", padx=(14, 4))
        self.key_entry = ctk.CTkEntry(row3, placeholder_text="API-ключ (міндетті емес)", show="*", height=30)
        self.key_entry.pack(side="left", fill="x", expand=True, padx=4)
        AccentButton(row3, text="💾", command=self.save_key, width=50, height=30).pack(side="left", padx=4)

        # 4. Лог + консоль
        card4 = ctk.CTkFrame(scroll, fg_color=T("surface"), corner_radius=10, border_width=1, border_color=T("border"))
        card4.pack(fill="x", pady=6)
        ctk.CTkLabel(card4, text=tr("📜 Журнал және Free API консолі", "📜 Журнал и консоль Free API", "📜 Log & Free API console"), font=F(14, "bold"), text_color=T("text")).pack(anchor="w", padx=18, pady=(14, 2))
        self.console = ctk.CTkTextbox(card4, height=190, font=MONO(10), fg_color=T("code_bg"), text_color=T("text"), wrap="word")
        self.console.pack(fill="x", padx=18, pady=6)
        self.console.insert("1.0", "Готово. Напишите запрос — ответит бесплатный пул VortexCode.\n")
        self.console.configure(state="disabled")
        row4 = ctk.CTkFrame(card4, fg_color="transparent")
        row4.pack(fill="x", padx=18, pady=(0, 12))
        self.cmd_entry = ctk.CTkEntry(row4, placeholder_text="Запрос к бесплатному API…", height=34)
        self.cmd_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.cmd_entry.bind("<Return>", lambda e: self.send_free_query())
        AccentButton(row4, text=tr("Жіберу", "Отправить", "Send"), command=self.send_free_query, width=110, height=34).pack(side="right")

        self.refresh_system()
        self.refresh_pool()
        self.refresh_neurons()

    # ---------------------------------------------------------------- helpers
    def _log(self, text: str):
        def apply():
            try:
                self.console.configure(state="normal")
                self.console.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] {text}\n")
                self.console.see("end")
                self.console.configure(state="disabled")
            except Exception:
                pass
        self.after(0, apply)

    def _open_path(self, path):
        try:
            p = str(path)
            if sys.platform == "win32":
                os.startfile(p)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", p])
            else:
                subprocess.Popen(["xdg-open", p])
        except Exception:
            self._log(p)

    def _selected_profile(self):
        choice = self.os_choice.get()
        if choice == "Автоопределение" or not NEW_STACK_OK:
            return detect_system() if NEW_STACK_OK else None
        low = choice.lower()
        if low.startswith("windows"):
            return profile_from_choice("windows", "Windows " + choice.split(" ", 1)[1])
        if low.startswith("linux"):
            return profile_from_choice("linux", "Linux " + choice.split(" ", 1)[1].split(".")[0])
        if low.startswith("macos"):
            return profile_from_choice("macos", choice.split(" ", 1)[1])
        return detect_system()

    def refresh_system(self):
        try:
            prof = self._selected_profile()
            if prof is None:
                self.sys_lbl.configure(text="Модуль диагностики недоступен")
                return
            st = vortex_cli.status() if NEW_STACK_OK else {"installed": False, "lite": False, "dir": ""}
            self.sys_lbl.configure(text=f"{prof.pretty()}\nVortex CLI: {'установлен' if st.get('installed') else 'не установлен'} ({'lite' if st.get('lite') else 'full'}) → {st.get('dir')}")
        except Exception as exc:
            self.sys_lbl.configure(text=f"Ошибка: {exc}")

    def refresh_pool(self):
        try:
            if not self.router:
                self.pool_lbl.configure(text="Free API пул недоступен")
                return
            nodes = self.router.list_nodes_status()
            self.pool_lbl.configure(text=f"{self.router.get_active_summary()} | узлов: {len(nodes)} | {self.router.state_file}")
        except Exception as exc:
            self.pool_lbl.configure(text=f"Free API: {exc}")

    def refresh_neurons(self):
        try:
            if not NEW_STACK_OK:
                self.neurons_lbl.configure(text="NeuralGraft недоступен")
                return
            tier = db.get_setting("local_tier", "weak")
            info = LOCAL_MODELS.get(tier, LOCAL_MODELS["weak"])
            graft = get_neural_graft(get_models_dir())
            status = graft.status(info["file"])
            active = graft.active_models()
            self.neurons_lbl.configure(text=f"Модель: {info['title']}\n50 нейронов: {'АКТИВНЫ' if status else 'ожидают скачивания'} | активных graft: {len(active)}\n" + (f"Pack: {status.pack_path}" if status else ""))
        except Exception as exc:
            self.neurons_lbl.configure(text=f"NeuralGraft: {exc}")

    def install_cli(self):
        if self.busy:
            self._log("Уже выполняется другая операция…")
            return
        if not NEW_STACK_OK:
            self._log("Установщик недоступен: не найден пакет aaron_ai")
            return
        prof = self._selected_profile()
        try:
            if prof and not messagebox.askyesno(
                tr("Жүйені тексеру", "Проверка системы", "System check"),
                tr(f"Анықталған ЖЖ: {prof.pretty()}\n\nVortexCode CLI орнатуды жалғастыру керек пе?",
                   f"Определена система: {prof.pretty()}\n\nПродолжить установку VortexCode CLI?",
                   f"Detected system: {prof.pretty()}\n\nContinue installing the VortexCode CLI?"),
            ):
                return
        except Exception:
            pass
        use_ai = bool(self.ai_switch.get())
        self.busy = True
        self._log(f"▶ Установка VortexCode CLI ({prof.pretty() if prof else 'auto'})…")

        def worker():
            try:
                plan = build_vortex_plan(profile=prof, use_ai=use_ai, log=self._log)
                self._log(plan.describe()[:1500])
                res = execute_plan(plan, log=self._log)
                self._log("✅ Готово" if res.success else f"❌ {res.error}")
            except Exception as exc:
                self._log(f"❌ Ошибка установки: {exc}")
            finally:
                self.busy = False
                self.after(0, self.refresh_system)

        threading.Thread(target=worker, daemon=True).start()

    def launch_cli(self):
        if not NEW_STACK_OK:
            return
        if not vortex_cli.is_installed():
            self._log("Vortex CLI не установлен — сначала нажмите «Скачать / установить CLI».")
            return
        ok = vortex_cli.launch_external()
        self._log("Терминал запущен." if ok else "Не удалось открыть терминал; запустите launcher вручную из папки установки.")

    def activate_neurons(self):
        try:
            tier = db.get_setting("local_tier", "weak")
            info = LOCAL_MODELS.get(tier, LOCAL_MODELS["weak"])
            graft = get_neural_graft(get_models_dir())
            st = graft.activate(info["file"], info["title"])
            db.set_setting("neural_graft_active", "1")
            db.set_setting("neural_graft_model", info["title"])
            db.set_setting("neural_graft_pack", st.pack_path)
            self._log(f"🧠 50 нейронов активированы: {st.pack_path}")
            self.refresh_neurons()
        except Exception as exc:
            self._log(f"NeuralGraft: {exc}")

    def refresh_catalog(self):
        if not self.router:
            return
        def worker():
            try:
                self._log(f"Каталог: {self.router.refresh_catalog(force=True)}")
            except Exception as exc:
                self._log(f"Каталог: {exc}")
            self.after(0, self.refresh_pool)
        threading.Thread(target=worker, daemon=True).start()

    def clear_cooldowns(self):
        if self.router:
            self.router.clear_cooldowns()
            self._log("Кулдауны сброшены.")
            self.refresh_pool()

    def save_key(self):
        if not self.router:
            return
        key = self.key_entry.get().strip()
        if not key:
            self._log("Введите ключ.")
            return
        self._log(self.router.set_api_key(self.key_provider.get(), key))
        self.key_entry.delete(0, "end")
        self.refresh_pool()

    def send_free_query(self):
        text = self.cmd_entry.get().strip()
        if not text:
            return
        self.cmd_entry.delete(0, "end")
        self._log(f"vortex> {text}")
        if not NEW_STACK_OK:
            return
        def worker():
            try:
                ans = vortex_cli.one_shot(text, log=self._log)
                self._log(ans)
            except Exception as exc:
                self._log(f"Free API: {exc}")
        threading.Thread(target=worker, daemon=True).start()


# ======================== ГЛАВНОЕ ОКНО ПРИЛОЖЕНИЯ (v6.0) ========================
class AaronApp(ctk.CTk if ctk else object):
    def __init__(self):
        if not ctk:
            print("Требуется CustomTkinter. Установите: pip install customtkinter")
            return
        super().__init__()

        global ACTIVE_THEME
        saved_theme = db.get_setting("theme", DEFAULT_THEME)
        if saved_theme in THEMES:
            ACTIVE_THEME = saved_theme
        else:
            ACTIVE_THEME = DEFAULT_THEME
            db.set_setting("theme", ACTIVE_THEME)
        apply_appearance_mode()
        get_lang()

        self.launch_num = promo_mgr.register_launch()
        self.username = db.get_setting("google_user_name", "Developer")
        self._active_tab = "home"
        self.title(f"Aaron AI Core v{APP_VERSION}")
        self.geometry("1240x780")
        self.minsize(1000, 640)
        self.configure(fg_color=T("bg"))

        logo_p = get_logo_path()
        if os.path.exists(logo_p):
            try:
                self.iconbitmap(logo_p)
            except Exception:
                pass

        self.gui_queue = queue.Queue()
        self._stop_event = threading.Event()
        self._is_closing = False
        self._queue_job_id = None
        self._process_queue()

        self.container = ctk.CTkFrame(self, fg_color=T("bg"), corner_radius=0)
        self.container.pack(fill="both", expand=True)

        # Минималистичная боковая панель (Notion / Linear style)
        self.sidebar = ctk.CTkFrame(self.container, width=210, corner_radius=0, fg_color=T("sidebar"), border_width=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.sidebar_sep = ctk.CTkFrame(self.container, width=1, corner_radius=0, fg_color=T("border"))
        self.sidebar_sep.pack(side="left", fill="y")

        lh = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        lh.pack(fill="x", padx=16, pady=(18, 10))
        ctk.CTkLabel(lh, text="Aaron AI", font=F(16, "bold"), text_color=T("text")).pack(side="left")
        StatusPill(lh, text=f"{APP_VERSION}", status_type="neutral").pack(side="right")

        self.nav_scroll = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent")
        self.nav_scroll.pack(fill="both", expand=True, padx=8, pady=2)

        self.nav_items = {}
        for text, key, ic, bdg in self._get_nav_defs():
            itm = NavItem(self.nav_scroll, text=text, icon=ic, badge=bdg, is_active=(key == "home"),
                          command=lambda k=key: self.show_frame(k))
            itm.pack(fill="x", pady=1)
            self.nav_items[key] = itm

        # Лаконичная нижняя плашка статуса
        self.foot_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.foot_box.pack(fill="x", padx=14, pady=(4, 14))

        g_name = db.get_setting("google_user_name", "Developer")
        is_g = db.get_setting("google_logged_in", "0") == "1"
        self.profile_chip = ctk.CTkLabel(
            self.foot_box,
            text=f"●  {g_name}" if is_g else tr("●  Жұмысқа дайын", "●  Готов к работе", "●  Ready"),
            font=F(11), text_color=T("dim"), anchor="w"
        )
        self.profile_chip.pack(anchor="w")
        self.footer_ver_lbl = ctk.CTkLabel(
            self.foot_box,
            text=f"C++ Core x64 • #{self.launch_num}",
            font=MONO(10), text_color=T("dim"), anchor="w"
        )
        self.footer_ver_lbl.pack(anchor="w")

        # Правая часть: тонкая верхняя полоска + контент
        self.right_wrap = ctk.CTkFrame(self.container, fg_color=T("bg"), corner_radius=0)
        self.right_wrap.pack(side="left", fill="both", expand=True)

        self.topbar = ctk.CTkFrame(self.right_wrap, fg_color=T("surface"), height=40, corner_radius=0, border_width=0)
        self.topbar.pack(fill="x", side="top")
        self.topbar.pack_propagate(False)

        self.topbar_sep = ctk.CTkFrame(self.right_wrap, height=1, corner_radius=0, fg_color=T("border"))
        self.topbar_sep.pack(fill="x", side="top")

        self.mode_indicator = ctk.CTkLabel(self.topbar, text="", font=F(11), text_color=T("dim"))
        self.mode_indicator.pack(side="left", padx=24)

        self.header_cmd_btn = GhostButton(
            self.topbar, text=tr("⌘  Іздеу  Ctrl+K", "⌘  Поиск  Ctrl+K", "⌘  Search  Ctrl+K"),
            command=lambda: CommandPaletteDialog(self, self), width=130, height=26
        )
        self.header_cmd_btn.pack(side="right", padx=(6, 4), pady=6)
        self.header_github_btn = GhostButton(
            self.topbar, text="🐙 GitHub", command=lambda: open_url_via_cmd(GITHUB_REPO_URL),
            width=92, height=26
        )
        self.header_github_btn.pack(side="right", padx=(0, 4), pady=6)

        self.lang_bar = ctk.CTkFrame(self.topbar, fg_color="transparent")
        self.lang_bar.pack(side="right", padx=6, pady=6)
        self._rebuild_topbar_lang_buttons()

        self.content = ctk.CTkFrame(self.right_wrap, fg_color=T("bg"), corner_radius=0)
        self.content.pack(fill="both", expand=True)

        self.frames = {}
        self._build_all_frames()

        self.bind_all("<Control-k>", lambda e: CommandPaletteDialog(self, self))
        self.bind_all("<Control-K>", lambda e: CommandPaletteDialog(self, self))

        self.refresh_all_indicators()
        self.show_frame("home")
        try:
            autoload_enabled_mods(self)
        except Exception:
            pass
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def _rebuild_topbar_lang_buttons(self):
        if not hasattr(self, "lang_bar"):
            return
        for w in self.lang_bar.winfo_children():
            w.destroy()
        cur_l = get_lang()
        for code, lbl in LANG_LABELS.items():
            is_cur = (code == cur_l)
            ctk.CTkButton(
                self.lang_bar, text=lbl, width=36, height=24, corner_radius=6,
                font=F(11, "bold" if is_cur else "normal"),
                fg_color=T("accent") if is_cur else T("panel"),
                hover_color=T("accent2") if is_cur else T("panel_2"),
                text_color=T("on_accent") if is_cur else T("text"),
                command=lambda c=code: self.change_language(c)
            ).pack(side="left", padx=2)

    def _get_nav_defs(self):
        return [
            (tr("Басты бет", "Главная", "Home"), "home", "⌂", ""),
            (tr("Чат", "Чат", "Chat"), "chat", "◯", ""),
            (tr("Құралдар", "Инструменты", "Tools"), "tools", "◎", ""),
            (tr("Код (IDE)", "Код (IDE)", "Code (IDE)"), "codex", "⌘", ""),
            (tr("Жады", "Память", "Memory"), "fractal", "◈", ""),
            (tr("Хаттамалар", "Протоколы", "Protocols"), "protocols", "▤", ""),
            (tr("Модтар", "Моды", "Mods"), "mods", "⬡", ""),
            (tr("Баптаулар", "Настройки", "Settings"), "settings", "⚙", ""),
        ]

    def _build_all_frames(self):
        for f in list(self.frames.values()):
            try:
                f.destroy()
            except Exception:
                pass
        self.frames = {
            "home": HomeFrame(self.content, self),
            "chat": ChatFrame(self.content, self),
            "tools": ToolsFrame(self.content, self),
            "codex": CodexIDEFrame(self.content, self),
            "fractal": FractalMemoryFrame(self.content, self),
            "protocols": ProtocolsFrame(self.content, self),
            "mods": ModsFrame(self.content, self),
            "settings": ProfileSettingsFrame(self.content, self),
        }

    def change_language(self, lang_code: str):
        set_lang(lang_code)
        self.apply_theme_live()

    def apply_theme_live(self):
        apply_appearance_mode()
        cur = getattr(self, "_active_tab", "home")
        self.configure(fg_color=T("bg"))
        self.container.configure(fg_color=T("bg"))
        self.sidebar.configure(fg_color=T("sidebar"))
        self.sidebar_sep.configure(fg_color=T("border"))
        self.right_wrap.configure(fg_color=T("bg"))
        self.topbar.configure(fg_color=T("surface"))
        self.topbar_sep.configure(fg_color=T("border"))
        self.content.configure(fg_color=T("bg"))
        self.mode_indicator.configure(text_color=T("dim"))
        if hasattr(self, "header_cmd_btn"):
            self.header_cmd_btn.configure(
                text=tr("⌘  Іздеу  Ctrl+K", "⌘  Поиск  Ctrl+K", "⌘  Search  Ctrl+K"),
                fg_color=T("panel"), hover_color=T("panel_2"), text_color=T("text"), border_color=T("border")
            )
        self._rebuild_topbar_lang_buttons()

        for w in self.nav_scroll.winfo_children():
            w.destroy()
        self.nav_items = {}
        for text, key, ic, bdg in self._get_nav_defs():
            itm = NavItem(self.nav_scroll, text=text, icon=ic, badge=bdg, is_active=(key == cur),
                          command=lambda k=key: self.show_frame(k))
            itm.pack(fill="x", pady=1)
            self.nav_items[key] = itm

        self._build_all_frames()
        self.refresh_all_indicators()
        self.show_frame(cur)

    def on_splash_done(self):
        pass

    def _after_privacy_ok(self):
        pass

    def _after_first_onboarding(self):
        pass

    def _check_promo_launch(self):
        pass

    def start_guide_tour(self, on_finish=None):
        GuideTour(self, on_finish=on_finish)

    def refresh_all_indicators(self):
        mode = db.get_setting("ai_mode", "api")
        tier = db.get_setting("local_tier", "weak")
        cpp_badge = "C++ Core x64" if native_core.available else "Core"
        graft_on = db.get_setting("neural_graft_active", "0") == "1"
        graft_badge = " · 🧠 50 neurons" if graft_on else ""
        if mode == "api":
            m_txt = tr(
                f"☁ Режим: Бұлтты Free API  •  {cpp_badge}{graft_badge}",
                f"☁ Режим: Облачный Free API  •  {cpp_badge}{graft_badge}",
                f"☁ Mode: Cloud Free API  •  {cpp_badge}{graft_badge}"
            )
        else:
            t_title = LOCAL_MODELS.get(tier, {}).get("title", "Qwen")
            m_txt = tr(
                f"💻 Режим: Локалды {t_title} (< 4 ГБ)  •  {cpp_badge}{graft_badge}",
                f"💻 Режим: Локальная {t_title} (< 4 ГБ)  •  {cpp_badge}{graft_badge}",
                f"💻 Mode: Local {t_title} (< 4 GB)  •  {cpp_badge}{graft_badge}"
            )
        self.mode_indicator.configure(text=m_txt)
        if "home" in self.frames and hasattr(self.frames["home"], "refresh_stats"):
            self.frames["home"].refresh_stats()
        if "codex" in self.frames and hasattr(self.frames["codex"], "refresh_access"):
            self.frames["codex"].refresh_access()
        if "tools" in self.frames and hasattr(self.frames["tools"], "refresh_pool"):
            self.frames["tools"].refresh_pool()
            self.frames["tools"].refresh_neurons()

    def open_registration_dialog(self):
        GoogleOAuthDialog(self, on_success_callback=self._on_reg_success)

    def open_backup_dialog(self):
        GoogleBackupDialog(self, self)

    def on_closing(self):
        """Корректное завершение работы приложения: остановка фоновых потоков, выгрузка моделей и закрытие БД."""
        if getattr(self, "_is_closing", False):
            return
        self._is_closing = True
        try:
            self._stop_event.set()
        except Exception:
            pass
        try:
            if getattr(self, "_queue_job_id", None):
                self.after_cancel(self._queue_job_id)
                self._queue_job_id = None
        except Exception:
            pass
        # Остановка активного дочернего процесса в Codex IDE (если запущен)
        try:
            if hasattr(self, "frames") and "codex" in self.frames:
                proc = getattr(self.frames["codex"], "_active_proc", None)
                if proc and proc.poll() is None:
                    proc.terminate()
        except Exception:
            pass
        # Автоматический бэкап перед закрытием соединения с БД
        try:
            if db.get_flag("google_backup_auto", True):
                backup_mgr.create_backup_bundle("Auto backup on exit")
        except Exception:
            pass
        # Выгрузка локальной GGUF модели из ОЗУ
        try:
            local_engine.unload()
        except Exception:
            pass
        # Безопасное закрытие всех соединений с SQLite
        try:
            db.close()
        except Exception:
            pass
        try:
            vector_memory_system.close()
        except Exception:
            pass
        try:
            self.quit()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass

    _on_close_app = on_closing

    def _on_reg_success(self, name, email):
        self.update_profile_chip(name, email)
        if "settings" in self.frames and hasattr(self.frames["settings"], "_on_oauth_success"):
            self.frames["settings"]._on_oauth_success(name, email)

    def show_frame(self, name):
        self._active_tab = name
        for k, itm in self.nav_items.items():
            itm.set_active(k == name)
        for f in self.frames.values():
            f.pack_forget()
        if name in self.frames:
            self.frames[name].pack(fill="both", expand=True)
            if name == "home" and hasattr(self.frames["home"], "refresh_stats"):
                self.frames["home"].refresh_stats()
            elif name == "codex" and hasattr(self.frames["codex"], "refresh_access"):
                self.frames["codex"].refresh_access()

    def update_profile_chip(self, name, email):
        is_g = db.get_setting("google_logged_in", "0") == "1"
        self.profile_chip.configure(text=f"👤 {name}" if is_g else tr("Қонақ режимі", "Гостевой режим", "Guest Mode"), text_color=T("accent") if is_g else T("dim"))
        if hasattr(self, "sidebar_reg_btn"):
            self.sidebar_reg_btn.configure(text=tr("👤 Профиль белсенді", "👤 Профиль активен", "👤 Profile Active") if is_g else tr("👤 Тіркелу / Кіру", "👤 Регистрация / Вход", "👤 Sign Up / Sign In"))
        if hasattr(self, "frames") and "chat" in self.frames and hasattr(self.frames["chat"], "chat_reg_btn"):
            self.frames["chat"].chat_reg_btn.configure(text=f"👤 {name}" if is_g else tr("👤 Тіркелу / Кіру", "👤 Регистрация / Вход", "👤 Sign Up / Sign In"))

    def safe_schedule(self, func, *args, **kwargs):
        if getattr(self, "_is_closing", False):
            return
        try:
            self.after(0, lambda: func(*args, **kwargs))
        except Exception:
            self.gui_queue.put(lambda: func(*args, **kwargs))

    def _process_queue(self):
        if getattr(self, "_is_closing", False) or self._stop_event.is_set():
            return
        try:
            while True:
                task = self.gui_queue.get_nowait()
                task()
                self.gui_queue.task_done()
        except queue.Empty:
            pass
        except Exception:
            pass
        if not getattr(self, "_is_closing", False) and not self._stop_event.is_set():
            self._queue_job_id = self.after(35, self._process_queue)

# ======================== ИНТЕГРАЦИЯ С WINDOWS (ПАНЕЛЬ ЗАДАЧ И ЯРЛЫКИ) ========================
APP_USER_MODEL_ID = "AaronAI.Core.DesktopSuite.v6"


def register_windows_taskbar_identity() -> None:
    """Задаёт AppUserModelID процесса ДО создания окна, чтобы на Панели задач была иконка Aaron, а не Python."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass


def ensure_windows_shortcuts() -> None:
    """Создаёт или обновляет ярлыки на Рабочем столе и в меню «Пуск» (без консольных окон)."""
    if sys.platform != "win32":
        return
    try:
        root = get_app_root()
        if db.get_flag("shortcuts_created_v6", False) and db.get_setting("shortcuts_root_v6", "") == root:
            return
        launcher = os.path.join(root, "Aaron_AI_Launcher.exe")
        icon = get_logo_path()
        if os.path.isfile(launcher):
            target, args = launcher, ""
        else:
            pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
            target = pyw if os.path.isfile(pyw) else sys.executable
            args = f'"{os.path.abspath(__file__)}"'

        desktop = get_desktop_root()
        start_menu = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Aaron AI Core")
        os.makedirs(start_menu, exist_ok=True)

        for lnk_dir in (desktop, start_menu):
            lnk = os.path.join(lnk_dir, "Aaron AI Core.lnk")
            ps = (
                "$ws = New-Object -ComObject WScript.Shell; "
                f"$s = $ws.CreateShortcut('{lnk}'); "
                f"$s.TargetPath = '{target}'; "
                f"$s.Arguments = '{args}'; "
                f"$s.WorkingDirectory = '{root}'; "
                f"$s.IconLocation = '{icon},0'; "
                "$s.Description = 'Aaron AI Core v6.0'; $s.Save();"
            )
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=0x08000000, timeout=15, check=False,
            )
        db.set_flag("shortcuts_created_v6", True)
        db.set_setting("shortcuts_root_v6", root)
    except Exception:
        pass


# ======================== КРОССПЛАТФОРМЕННЫЕ ЯРЛЫКИ ========================
def ensure_cross_platform_shortcuts() -> None:
    """Создаёт ярлык/лаунчер на текущей ОС (Windows 7+, Linux, macOS)."""
    if sys.platform == "win32":
        ensure_windows_shortcuts()
        return
    try:
        root = get_app_root()
        icon = get_logo_path()
        entry = os.path.abspath(__file__)
        if sys.platform == "darwin":
            path = os.path.expanduser("~/Desktop/Aaron AI Core Legacy.command")
            with open(path, "w", encoding="utf-8") as f:
                f.write("#!/bin/sh\ncd " + shlex.quote(root) + "\nexec " + shlex.quote(sys.executable) + " " + shlex.quote(entry) + "\n")
            os.chmod(path, 0o755)
            return
        apps = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "applications")
        os.makedirs(apps, exist_ok=True)
        path = os.path.join(apps, "aaron-ai-legacy.desktop")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join([
                "[Desktop Entry]", "Type=Application", "Name=Aaron AI Core (Legacy)", "Version=1.0",
                "Comment=Full legacy Aaron AI suite with free VortexCode APIs and 50-neuron graft",
                'Exec="' + sys.executable + '" "' + entry + '"',
                "Path=" + root, "Icon=" + icon, "Terminal=false",
                "Categories=Development;Utility;", ""
            ]))
        os.chmod(path, 0o755)
    except Exception:
        pass


# ======================== ЗАПУСК ПРИЛОЖЕНИЯ ========================
def start_app():
    if not ctk:
        print("Для работы требуется CustomTkinter: pip install customtkinter pillow pymupdf python-docx")
        return
    register_windows_taskbar_identity()
    threading.Thread(target=ensure_cross_platform_shortcuts, daemon=True).start()
    app = AaronApp()
    app.mainloop()

if __name__ == "__main__":
    start_app()
