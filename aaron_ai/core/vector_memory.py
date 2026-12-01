# -*- coding: utf-8 -*-
"""Потокобезопасная векторная память (TF-IDF + косинусное сходство) поверх SQLite."""
from __future__ import annotations

from collections import Counter
import contextlib
import math
from pathlib import Path
import re
import sqlite3
import threading
from typing import Dict, Iterator, List, Optional, Tuple

from aaron_ai.config.logger import get_logger
from aaron_ai.core.models import MemoryNode
from aaron_ai.core.native_bridge import native_core

logger = get_logger("core.vector_memory")


class VectorMemorySystem:
    """Локальная база знаний и семантического поиска для RAG и оффлайн-режима."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.lock = threading.Lock()
        self._rlock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None
        self._init_schema()

    def _get_connection(self) -> sqlite3.Connection:
        if self._conn is None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False,
                timeout=30.0,
            )
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
        return self._conn

    @contextlib.contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._rlock:
            with self.lock:
                conn = self._get_connection()
                try:
                    yield conn
                    conn.commit()
                except Exception as exc:
                    conn.rollback()
                    logger.error("Ошибка транзакции VectorMemory: %s", exc)
                    raise

    def _init_schema(self) -> None:
        with self.transaction() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vector_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    tags TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM vector_memory;").fetchone()[0]
            if count == 0:
                seeds = [
                    (
                        "Архитектура Aaron AI Core v6.1",
                        "Модульное десктопное приложение с поддержкой облачного API, локальных моделей Qwen ≤ 4 ГБ и генерации документов Word/PDF/Excel.",
                        "architecture",
                        "core,aaron,architecture",
                    ),
                    (
                        "Оффлайн-режим и автовосстановление",
                        "При потере соединения с интернетом приложение автоматически переключается на локальную модель или векторную память без зависания интерфейса.",
                        "resilience",
                        "offline,fallback,network",
                    ),
                ]
                conn.executemany(
                    "INSERT INTO vector_memory (title, content, category, tags) VALUES (?, ?, ?, ?);",
                    seeds,
                )

    def add_memory(self, title: str, content: str, category: str = "general", tags: str = "") -> int:
        with self.transaction() as conn:
            cursor = conn.execute(
                "INSERT INTO vector_memory (title, content, category, tags) VALUES (?, ?, ?, ?);",
                (title, content, category, tags),
            )
            return int(cursor.lastrowid or 0)

    def delete_node(self, node_id: int) -> bool:
        with self.transaction() as conn:
            cur = conn.execute("DELETE FROM vector_memory WHERE id = ?;", (int(node_id),))
            return cur.rowcount > 0

    def count(self) -> int:
        with self.transaction() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM vector_memory;").fetchone()[0])

    def list_nodes(self) -> List[MemoryNode]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT id, title, content, category, tags FROM vector_memory ORDER BY id DESC;"
            ).fetchall()
            return [
                MemoryNode(
                    id=int(r["id"]),
                    title=r["title"],
                    content=r["content"],
                    category=r["category"] or "general",
                    tags=r["tags"] or "",
                )
                for r in rows
            ]

    @staticmethod
    def _tokenize(text: str) -> Counter:
        words = re.findall(r"[a-zA-Zа-яА-ЯёЁәіңғүұқөһӘІҢҒҮҰҚӨҺ0-9]{2,}", text.lower())
        return Counter(words)

    @classmethod
    def _cosine_similarity(cls, a: Counter, b: Counter) -> float:
        if not a or not b:
            return 0.0
        common = set(a.keys()) & set(b.keys())
        numerator = sum(a[w] * b[w] for w in common)
        norm_a = math.sqrt(sum(v * v for v in a.values()))
        norm_b = math.sqrt(sum(v * v for v in b.values()))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return numerator / (norm_a * norm_b)

    def search_relevant(self, query: str, top_k: int = 3) -> List[Tuple[MemoryNode, float]]:
        """Семантический поиск релевантных узлов знаний (C++ rank, Python fallback)."""
        nodes = self.list_nodes()
        if not nodes:
            return []
        texts = [f"{n.title} {n.content} {n.tags}" for n in nodes]
        if native_core.available:
            scores = native_core.rank_texts(query, texts, dim=128)
        else:
            q_vec = self._tokenize(query)
            scores = [self._cosine_similarity(q_vec, self._tokenize(t)) for t in texts]
        scored = [(node, float(score)) for node, score in zip(nodes, scores) if score > 0.0]
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]

    def build_graph(self) -> Dict[str, List[Dict]]:
        nodes = self.list_nodes()
        vectors = {n.id: self._tokenize(f"{n.title} {n.content}") for n in nodes}
        edges: List[Dict] = []
        for i, n1 in enumerate(nodes):
            for n2 in nodes[i + 1 :]:
                if native_core.available:
                    sim = native_core.text_cosine(
                        f"{n1.title} {n1.content}", f"{n2.title} {n2.content}", dim=128
                    )
                else:
                    sim = self._cosine_similarity(vectors[n1.id], vectors[n2.id])
                if sim > 0.12 or n1.category == n2.category:
                    edges.append({"source": n1.id, "target": n2.id, "weight": round(max(sim, 0.2), 2)})
        return {
            "nodes": [{"id": n.id, "label": n.title, "content": n.content, "category": n.category} for n in nodes],
            "edges": edges,
        }

    def close(self) -> None:
        with self._rlock:
            with self.lock:
                if self._conn is not None:
                    try:
                        self._conn.commit()
                        self._conn.close()
                        logger.info("Соединение VectorMemory закрыто.")
                    except Exception as exc:
                        logger.error("Ошибка закрытия VectorMemory: %s", exc)
                    finally:
                        self._conn = None
