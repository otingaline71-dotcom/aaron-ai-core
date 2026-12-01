# -*- coding: utf-8 -*-
"""Доменные модели и структуры данных ядра Aaron AI Core."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class LocalModelSpec:
    """Спецификация локальной GGUF/Ollama модели (с гарантией потребления < 4 ГБ ОЗУ)."""

    tier: str
    title: str
    repo: str
    filename: str
    ollama_tag: str
    size_bytes: int
    ram_required_gb: float
    description: str


LOCAL_MODEL_CATALOG: Dict[str, LocalModelSpec] = {
    "weak": LocalModelSpec(
        tier="weak",
        title="Qwen 2.5 — 0.5B Instruct (Q4_K_M)",
        repo="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        filename="qwen2.5-0.5b-instruct-q4_k_m.gguf",
        ollama_tag="qwen2.5:0.5b",
        size_bytes=491_000_000,
        ram_required_gb=1.2,
        description="Сверхлёгкая модель (~0.48 ГБ на диске, ~1.0 ГБ в ОЗУ)",
    ),
    "medium": LocalModelSpec(
        tier="medium",
        title="Qwen 2.5 — 1.5B Instruct (Q4_K_M)",
        repo="Qwen/Qwen2.5-1.5B-Instruct-GGUF",
        filename="qwen2.5-1.5b-instruct-q4_k_m.gguf",
        ollama_tag="qwen2.5:1.5b",
        size_bytes=1_120_000_000,
        ram_required_gb=2.2,
        description="Оптимальный баланс (~1.05 ГБ на диске, ~1.8 ГБ в ОЗУ)",
    ),
    "strong": LocalModelSpec(
        tier="strong",
        title="Qwen 2.5 — 3B Instruct (Q4_K_M)",
        repo="Qwen/Qwen2.5-3B-Instruct-GGUF",
        filename="qwen2.5-3b-instruct-q4_k_m.gguf",
        ollama_tag="qwen2.5:3b",
        size_bytes=2_100_000_000,
        ram_required_gb=3.5,
        description="Максимальное качество до 4 ГБ (~1.95 ГБ на диске, ~3.1 ГБ в ОЗУ)",
    ),
    # Uncensored / abliterated Huihui-ai models for the local PC (≤ 4 GB file limit).
    "huihui4b": LocalModelSpec(
        tier="huihui4b",
        title="Huihui NeoHorse 1 — 4B abliterated (Q4_K)",
        repo="huihui-ai/Huihui-NeoHorse-1-4B-abliterated-GGUF",
        filename="Huihui-NeoHorse-1-4B-abliterated-Q4_K.gguf",
        ollama_tag="hf.co/huihui-ai/Huihui-NeoHorse-1-4B-abliterated-GGUF:Q4_K",
        size_bytes=2_783_446_464,
        ram_required_gb=3.8,
        description="Нецензурированная (abliterated) 4B-модель для кода и агентных задач (~2.6 ГБ на диске, ~3.5 ГБ ОЗУ)",
    ),
    "huihui_e2b": LocalModelSpec(
        tier="huihui_e2b",
        title="Huihui Gemma 4 E2B abliterated (Q4_K)",
        repo="huihui-ai/Huihui-gemma-4-E2B-it-qat-q4_0-unquantized-abliterated-GGUF",
        filename="Huihui-gemma-4-E2B-it-qat-q4_0-unquantized-abliterated-Q4_K.gguf",
        ollama_tag="hf.co/huihui-ai/Huihui-gemma-4-E2B-it-qat-q4_0-unquantized-abliterated-GGUF:Q4_K",
        size_bytes=3_416_118_240,
        ram_required_gb=4.2,
        description="Нецензурированная Gemma-4 E2B (abliterated) для чата и мультимодальных задач (~3.2 ГБ на диске)",
    ),
}


@dataclass
class HardwareProfile:
    """Снимок аппаратных ресурсов и сетевого статуса рабочей станции."""

    total_ram_gb: float
    available_ram_gb: float
    cpu_cores: int
    has_gpu: bool
    is_online: bool
    recommended_mode: str  # 'api' | 'local' | 'offline'


@dataclass
class ChatMessage:
    """Сообщение в истории диалога."""

    role: str
    content: str
    timestamp: str = ""
    has_attachment: bool = False
    attachment_meta: str = ""


@dataclass
class ChatSession:
    """Метаданные сессии чата."""

    session_id: str
    title: str
    updated_at: str


@dataclass
class MemoryNode:
    """Узел векторной базы знаний."""

    id: int
    title: str
    content: str
    category: str
    tags: str = ""


@dataclass
class AIResponse:
    """Структурированный ответ ИИ-движка с метаданными режима и уведомлениями о переключении."""

    text: str
    model_used: str
    mode_used: str  # 'api' | 'local' | 'colab' | 'offline'
    fallback_notice: str = ""
    citations: List[str] = field(default_factory=list)
