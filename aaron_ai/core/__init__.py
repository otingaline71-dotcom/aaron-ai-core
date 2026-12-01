# -*- coding: utf-8 -*-
"""Пакет ядра Aaron AI: БД, векторная память, аппаратный контроллер и ИИ-оркестратор."""
from __future__ import annotations

from aaron_ai.core.ai_engine import AIEngine
from aaron_ai.core.database import CoreDatabase
from aaron_ai.core.hardware_guard import HardwareGuard
from aaron_ai.core.models import (
    AIResponse,
    ChatMessage,
    ChatSession,
    HardwareProfile,
    LOCAL_MODEL_CATALOG,
    LocalModelSpec,
    MemoryNode,
)
from aaron_ai.core.vector_memory import VectorMemorySystem

__all__ = [
    "AIEngine",
    "AIResponse",
    "ChatMessage",
    "ChatSession",
    "CoreDatabase",
    "HardwareGuard",
    "HardwareProfile",
    "LOCAL_MODEL_CATALOG",
    "LocalModelSpec",
    "MemoryNode",
    "VectorMemorySystem",
]
