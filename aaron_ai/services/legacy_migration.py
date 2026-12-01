# -*- coding: utf-8 -*-
"""Imports the old Aaron AI memory (Desktop/modsi) into the modern AppData store.

The legacy app stored chats and vector memory in `<Desktop>/modsi` (on this PC
it is `~/Desktop/modsi`). The modern app uses AppData, so without migration the
old long-term memory looked "lost". This module restores it safely:

* vector memory nodes (deduplicated by title+content);
* chat sessions and messages (messages are re-encrypted by CoreDatabase);
* never copies credentials, tokens, API keys or settings.
"""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import sqlite3
from typing import Dict, List, Optional

from aaron_ai.config.logger import get_logger
from aaron_ai.platform_compat import desktop_dir

logger = get_logger("services.legacy_migration")

MARKER_NAME = ".legacy_memory_migrated.json"


def legacy_candidates() -> List[Path]:
    home = Path.home()
    result: List[Path] = []
    for base in (
        home / "Desktop",
        desktop_dir(),
        home / "Рабочий стол",
        home / "Рабочий стол",
        home,
    ):
        candidate = Path(base) / "modsi"
        if candidate.is_dir() and candidate not in result:
            result.append(candidate)
    return result


def _old_conn(path: Path) -> Optional[sqlite3.Connection]:
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as exc:
        logger.warning("Не удалось открыть старую БД %s: %s", path, exc)
        return None


def _migrate_vectors(old_db: Path, vector_memory) -> int:
    if not old_db.is_file():
        return 0
    conn = _old_conn(old_db)
    if conn is None:
        return 0
    added = 0
    try:
        existing = {(n.title, n.content) for n in vector_memory.list_nodes()}
        rows = conn.execute("SELECT title, content, category, tags FROM vector_memory;").fetchall()
        for row in rows:
            title = (row["title"] or "").strip()
            content = (row["content"] or "").strip()
            if not title or not content:
                continue
            if (title, content) in existing:
                continue
            vector_memory.add_memory(
                title=title,
                content=content,
                category=(row["category"] or "legacy").strip() or "legacy",
                tags=(row["tags"] or "").strip(),
            )
            existing.add((title, content))
            added += 1
    except Exception as exc:
        logger.warning("Импорт векторной памяти: %s", exc)
    finally:
        conn.close()
    return added


def _migrate_chats(old_db: Path, db) -> Dict[str, int]:
    stats = {"sessions": 0, "messages": 0}
    if not old_db.is_file():
        return stats
    conn = _old_conn(old_db)
    if conn is None:
        return stats
    try:
        existing_sessions = {s.session_id for s in db.list_sessions()}
        for row in conn.execute("SELECT session_id, title FROM chat_sessions;").fetchall():
            sid = (row["session_id"] or "").strip()
            if not sid:
                continue
            if sid not in existing_sessions:
                db.create_session(sid, (row["title"] or "Импортированный диалог").strip() or "Импортированный диалог")
                existing_sessions.add(sid)
                stats["sessions"] += 1
            already = len(db.get_history(sid, limit=1))
            if already:
                continue
            try:
                messages = conn.execute(
                    "SELECT role, content, has_attachment, attachment_meta FROM chat_messages "
                    "WHERE session_id = ? ORDER BY id;",
                    (sid,),
                ).fetchall()
            except Exception:
                messages = []
            for msg in messages:
                role = (msg["role"] or "user").strip()
                content = (msg["content"] or "").strip()
                if not content:
                    continue
                db.log_message(
                    sid,
                    role,
                    content,
                    has_attachment=int(msg["has_attachment"] or 0),
                    attachment_meta=(msg["attachment_meta"] or ""),
                )
                stats["messages"] += 1
    except Exception as exc:
        logger.warning("Импорт истории чатов: %s", exc)
    finally:
        conn.close()
    return stats


def migrate(app_dir: Path, db, vector_memory, force: bool = False) -> Dict[str, object]:
    """Migrates old memory once (or again when force=True) and returns a report."""
    marker = Path(app_dir) / MARKER_NAME
    if marker.is_file() and not force:
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            if data.get("completed"):
                return {"status": "already_migrated", **data}
        except Exception:
            pass

    report: Dict[str, object] = {
        "status": "ok",
        "vector_added": 0,
        "chat_sessions_added": 0,
        "chat_messages_added": 0,
        "sources": [],
        "completed": True,
        "migrated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    for base in legacy_candidates():
        vector_db = base / "vector_memory.db"
        chats_db = base / "chats.db"
        if not vector_db.is_file() and not chats_db.is_file():
            continue
        report["sources"].append(str(base))
        report["vector_added"] = int(report["vector_added"]) + _migrate_vectors(vector_db, vector_memory)
        chat_stats = _migrate_chats(chats_db, db)
        report["chat_sessions_added"] = int(report["chat_sessions_added"]) + chat_stats["sessions"]
        report["chat_messages_added"] = int(report["chat_messages_added"]) + chat_stats["messages"]

    if not report["sources"]:
        report["status"] = "no_legacy_data"
        report["completed"] = False
    try:
        marker.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    logger.info(
        "Legacy migration: vectors=%s sessions=%s messages=%s",
        report["vector_added"],
        report["chat_sessions_added"],
        report["chat_messages_added"],
    )
    return report
