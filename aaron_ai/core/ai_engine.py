# -*- coding: utf-8 -*-
"""Единый оркестратор ИИ: Cloud API (OpenRouter/OpenAI), Local GGUF/Ollama и Offline Fallback."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional
import urllib.parse

import requests

from aaron_ai.config.i18n import I18nService
from aaron_ai.config.logger import get_logger
from aaron_ai.config.settings import ConfigManager
from aaron_ai.core.free_llm_router import get_free_router
from aaron_ai.core.hardware_guard import HardwareGuard
from aaron_ai.core.model_catalog import (
    auto_select_colab,
    auto_select_local,
    catalog_status,
    hardware_snapshot,
)
from aaron_ai.core.models import AIResponse, ChatMessage, LOCAL_MODEL_CATALOG
from aaron_ai.core.neural_graft import get_neural_graft
from aaron_ai.core.vector_memory import VectorMemorySystem
from aaron_ai.platform_compat import GITHUB_REPO_URL
from aaron_ai.services.colab_client import ColabClient, normalize_url

logger = get_logger("core.ai_engine")


class AIEngine:
    """Производственный мультирежимный ИИ-движок с таймаутами и автоматическим оффлайн-резервированием."""

    OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
    OPENAI_URL = "https://api.openai.com/v1/chat/completions"
    OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

    def __init__(
        self,
        config_mgr: ConfigManager,
        vector_memory: VectorMemorySystem,
        i18n: I18nService,
    ) -> None:
        self.config_mgr = config_mgr
        self.vector_memory = vector_memory
        self.i18n = i18n
        self._llama_instance = None
        self._loaded_model_path: Optional[Path] = None
        self.free_router = get_free_router()
        self.neural_graft = get_neural_graft(self.config_mgr.models_dir)
        self._last_local_graft = ""
        self._last_local_error = ""
        self._last_colab_error = ""
        self.colab = ColabClient(self.config_mgr.config.colab_url)
        self.github_url = GITHUB_REPO_URL

    def generate(
        self,
        prompt: str,
        history: Optional[List[ChatMessage]] = None,
        system_prompt: str = "",
        context_block: str = "",
    ) -> AIResponse:
        """Генерирует ответ с автоматической проверкой ОЗУ/сети и плавной деградацией при сбоях."""
        cfg = self.config_mgr.config
        full_system = f"{system_prompt}\n{self.i18n.language_system_instruction()}".strip()
        augmented_prompt = f"{context_block}\n\n{prompt}".strip() if context_block else prompt

        fallback_notice = ""
        if cfg.ai_mode == "colab":
            colab_res = self._try_colab_inference(augmented_prompt, full_system, history or [])
            if colab_res is not None:
                text, model_name = colab_res
                return AIResponse(
                    text=text,
                    model_used=f"Colab · {model_name}",
                    mode_used="colab",
                    fallback_notice="",
                )
            fallback_notice = "🛰 Colab недоступен" + (f": {self._last_colab_error}" if self._last_colab_error else "") + ". "
            # Fall back to a local model if downloaded, otherwise to the free cloud pool.
            spec = LOCAL_MODEL_CATALOG.get(cfg.local_tier, LOCAL_MODEL_CATALOG["weak"])
            requested = "local" if self.config_mgr.models_dir.joinpath(spec.filename).is_file() else "api"
            effective_mode, hw_notice = HardwareGuard.resolve_safe_execution_mode(
                requested_mode=requested,
                local_tier=cfg.local_tier,
                i18n=self.i18n,
            )
            fallback_notice += hw_notice
        else:
            effective_mode, fallback_notice = HardwareGuard.resolve_safe_execution_mode(
                requested_mode=cfg.ai_mode,
                local_tier=cfg.local_tier,
                i18n=self.i18n,
            )

        if effective_mode == "local":
            local_ans = self._try_local_inference(augmented_prompt, full_system, history or [])
            if local_ans is not None:
                local_title = LOCAL_MODEL_CATALOG.get(cfg.local_tier, LOCAL_MODEL_CATALOG["weak"]).title
                if self._last_local_graft:
                    local_title += " + 50 neurons"
                return AIResponse(
                    text=local_ans,
                    model_used=local_title,
                    mode_used="local",
                    fallback_notice=fallback_notice,
                )
            # Colab is the preferred fallback when the local engine/runtime is missing.
            if normalize_url(cfg.colab_url):
                colab_res = self._try_colab_inference(augmented_prompt, full_system, history or [])
                if colab_res is not None:
                    text, model_name = colab_res
                    return AIResponse(
                        text=text,
                        model_used=f"Colab · {model_name}",
                        mode_used="colab",
                        fallback_notice="Локальный движок недоступен → запрос выполнен на Google Colab.",
                    )
            local_reason = self._last_local_error or "локальная модель не запущена"
            if HardwareGuard.check_internet():
                effective_mode = "api"
                fallback_notice = self.i18n.tr(
                    f"ℹ️ {local_reason} — сұраныс бұлтты API арқылы орындалды.",
                    f"ℹ️ {local_reason} — запрос выполнен через облачный Free API. Подключите Colab/Ollama для локальных моделей.",
                    f"ℹ️ {local_reason} — request routed through the free Cloud API. Connect Colab/Ollama for local models.",
                )
            else:
                effective_mode = "offline"

        if effective_mode == "api":
            cloud_res = self._try_cloud_inference(augmented_prompt, full_system, history or [])
            if cloud_res is not None:
                text, model_name = cloud_res
                return AIResponse(
                    text=text,
                    model_used=model_name,
                    mode_used="api",
                    fallback_notice=fallback_notice,
                )
            fallback_notice = self.i18n.tr(
                "📡 Бұлтты серверге қосылу мүмкін болмады — оффлайн білім базасы қолданылды.",
                "📡 Облачный сервис временно недоступен — выполнен переход в автономный оффлайн-режим.",
                "📡 Cloud API unreachable — gracefully switched to offline knowledge base.",
            )

        offline_text, citations = self._offline_rag_response(prompt)
        return AIResponse(
            text=offline_text,
            model_used="Aaron Offline RAG Core",
            mode_used="offline",
            fallback_notice=fallback_notice,
            citations=citations,
        )

    def _build_messages(
        self,
        prompt: str,
        system_prompt: str,
        history: List[ChatMessage],
    ) -> List[Dict[str, str]]:
        messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
        for msg in history[-20:]:
            if msg.role in ("user", "assistant") and msg.content.strip():
                messages.append({"role": msg.role, "content": msg.content})
        messages.append({"role": "user", "content": prompt})
        return messages

    def _try_cloud_inference(
        self,
        prompt: str,
        system_prompt: str,
        history: List[ChatMessage],
    ) -> Optional[tuple[str, str]]:
        timeout = self.config_mgr.config.network_timeout_sec or 30
        messages = self._build_messages(prompt, system_prompt, history)

        # 0. Free VortexCode LLM pool (zero-auth + optional free keys)
        try:
            result = self.free_router.chat_completion(
                messages,
                temperature=0.3,
                max_tokens=min(self.config_mgr.config.max_tokens, 8192),
                stream=False,
            )
            content = str(result.get("content") or "").strip()
            if content:
                provider = str(result.get("provider") or "Free")
                model = str(result.get("model") or "auto")
                return content, f"{provider}/{model} (Free Pool)"
        except Exception as exc:
            logger.warning("Free LLM pool unavailable, trying user keys: %s", exc)

        # 1. OpenAI API (если задан ключ)
        oa_key = self.config_mgr.get_openai_key()
        if oa_key:
            try:
                resp = requests.post(
                    self.OPENAI_URL,
                    headers={"Authorization": f"Bearer {oa_key}", "Content-Type": "application/json"},
                    json={"model": "gpt-4o-mini", "messages": messages, "max_tokens": self.config_mgr.config.max_tokens},
                    timeout=timeout,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"].strip()
                    if content:
                        return content, "OpenAI gpt-4o-mini"
            except requests.RequestException as exc:
                logger.warning("Ошибка запроса к OpenAI API: %s", exc)

        # 2. OpenRouter API
        or_key = self.config_mgr.get_openrouter_key()
        if or_key:
            models_to_try = [
                self.config_mgr.config.openrouter_model,
                "google/gemma-3-27b-it:free",
                "qwen/qwen-2.5-coder-32b-instruct:free",
                "meta-llama/llama-3.3-70b-instruct:free",
            ]
            for model_id in dict.fromkeys(models_to_try):
                try:
                    resp = requests.post(
                        self.OPENROUTER_URL,
                        headers={
                            "Authorization": f"Bearer {or_key}",
                            "Content-Type": "application/json",
                            "HTTP-Referer": "https://aaron-ai.local",
                            "X-Title": "Aaron AI Desktop Suite",
                        },
                        json={"model": model_id, "messages": messages, "max_tokens": self.config_mgr.config.max_tokens},
                        timeout=timeout,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        content = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                        if content:
                            return content, model_id
                except requests.RequestException as exc:
                    logger.warning("Таймаут/ошибка OpenRouter (%s): %s", model_id, exc)

        # 3. Бесплатный резервный облачный провайдер Pollinations Text API (без ключа)
        try:
            resp = requests.post(
                "https://text.pollinations.ai/openai",
                headers={"Content-Type": "application/json"},
                json={"model": "openai", "messages": messages},
                timeout=timeout,
            )
            if resp.status_code == 200:
                data = resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                if content:
                    return content, "Cloud Free (Pollinations OpenAI)"
        except requests.RequestException as exc:
            logger.debug("Pollinations POST недоступен: %s", exc)

        try:
            encoded = urllib.parse.quote(f"{system_prompt}\n\n{prompt}"[:1800])
            resp = requests.get(f"https://text.pollinations.ai/{encoded}", timeout=timeout)
            if resp.status_code == 200 and resp.text.strip():
                return resp.text.strip(), "Cloud Free Direct"
        except requests.RequestException as exc:
            logger.warning("Резервный облачный канал недоступен: %s", exc)

        return None

    def _try_local_inference(
        self,
        prompt: str,
        system_prompt: str,
        history: List[ChatMessage],
    ) -> Optional[str]:
        tier = self.config_mgr.config.local_tier
        spec = LOCAL_MODEL_CATALOG.get(tier, LOCAL_MODEL_CATALOG["weak"])
        self._last_local_graft = ""
        self._last_local_error = ""
        try:
            grafted_system, graft_report = self.neural_graft.enhance(spec.filename, prompt, system_prompt)
            if graft_report:
                self._last_local_graft = graft_report
                system_prompt = grafted_system
        except Exception as exc:
            logger.warning("NeuralGraft enhance failed: %s", exc)
        messages = self._build_messages(prompt, system_prompt, history)

        # Попытка 1: Локальный сервер Ollama
        try:
            resp = requests.post(
                self.OLLAMA_URL,
                json={"model": spec.ollama_tag, "messages": messages, "stream": False},
                timeout=30,
            )
            if resp.status_code == 200:
                msg = resp.json().get("message", {}).get("content", "").strip()
                if msg:
                    try:
                        self.neural_graft.observe(spec.filename, prompt, msg)
                    except Exception:
                        pass
                    return msg
        except requests.RequestException:
            pass

        # Попытка 2: Прямой запуск GGUF через llama-cpp-python
        gguf_path = self.config_mgr.models_dir / spec.filename
        if not gguf_path.is_file():
            return None

        try:
            from llama_cpp import Llama  # type: ignore
        except ImportError:
            self._last_local_error = (
                "llama-cpp-python не установлен. Установите Ollama (ollama.com) "
                "или подключите Google Colab в разделе 🛰 Colab"
            )
            logger.warning(self._last_local_error)
            return None

        try:
            if self._llama_instance is None or self._loaded_model_path != gguf_path:
                self._llama_instance = Llama(
                    model_path=str(gguf_path),
                    n_ctx=4096,
                    n_threads=max(2, (os.cpu_count() or 4) - 1),
                    verbose=False,
                )
                self._loaded_model_path = gguf_path
            out = self._llama_instance.create_chat_completion(messages=messages, max_tokens=2048)
            msg = out["choices"][0]["message"]["content"].strip()
            try:
                self.neural_graft.observe(spec.filename, prompt, msg)
            except Exception:
                pass
            return msg
        except Exception as exc:
            self._last_local_error = f"Ошибка локального GGUF: {exc}"
            logger.warning("Локальный GGUF-инференс (%s): %s", gguf_path.name, exc)
            return None

    def _offline_rag_response(self, query: str) -> tuple[str, List[str]]:
        matches = self.vector_memory.search_relevant(query, top_k=3)
        citations = [node.title for node, _ in matches]
        if matches:
            blocks = [f"• **{node.title}** ({node.category}):\n  {node.content}" for node, _ in matches]
            body = "\n\n".join(blocks)
        else:
            body = self.i18n.tr(
                "Локалды векторлық жадыда дәл сәйкестіктер табылмады. Интернет қосылғанда бұлтты ЖИ автоматты түрде жауап береді.",
                "Точных совпадений в локальной базе знаний не найдено. Как только интернет-соединение восстановится, облачный ИИ-движок продолжит работу автоматически.",
                "No exact matches found in the local vector memory. Cloud AI will resume automatically once internet connectivity is restored.",
            )
        header = self.i18n.tr(
            "**[Оффлайн режим | Локалды білім базасы]**",
            "**[Автономный оффлайн-режим | Локальная база знаний]**",
            "**[Autonomous Offline Mode | Local Knowledge Base]**",
        )
        return f"{header}\n\n{body}", citations

    def free_pool_status(self) -> Dict:
        """Diagnostics for the Tools Center / settings UI."""
        try:
            return self.free_router.get_diagnostics()
        except Exception as exc:
            return {"error": str(exc)}

    def list_free_models(self) -> List[Dict]:
        try:
            return self.free_router.list_nodes_status()
        except Exception:
            return []

    def set_free_api_key(self, provider: str, key: str) -> str:
        return self.free_router.set_api_key(provider, key)

    def set_free_strategy(self, strategy: str) -> str:
        return self.free_router.set_strategy(strategy)

    def refresh_free_catalog(self) -> Dict:
        return self.free_router.refresh_catalog(force=True)

    def graft_status(self) -> Dict:
        try:
            spec = LOCAL_MODEL_CATALOG.get(self.config_mgr.config.local_tier, LOCAL_MODEL_CATALOG["weak"])
            status = self.neural_graft.status(spec.filename)
            if status is None and self.config_mgr.models_dir.joinpath(spec.filename).is_file():
                status = self.neural_graft.activate(spec.filename, spec.title)
            return {
                "summary": self.neural_graft.summary(),
                "current": status.__dict__ if status else None,
                "model": spec.title,
            }
        except Exception as exc:
            return {"error": str(exc)}

    def _try_colab_inference(
        self,
        prompt: str,
        system_prompt: str,
        history: List[ChatMessage],
    ) -> Optional[tuple[str, str]]:
        cfg = self.config_mgr.config
        url = normalize_url(cfg.colab_url)
        if not url:
            self._last_colab_error = "URL туннеля не указан"
            return None
        self.colab.set_url(url)
        messages = self._build_messages(prompt, system_prompt, history)
        model = cfg.colab_model or "auto"
        if cfg.colab_auto or model == "auto":
            tags = self.colab.fetch_tags()
            # The Colab server's own hardware isn't always exposed; T4/15GB default.
            auto_select_colab(tags, vram_gb=15.0)
            model = self.colab._match_model("auto", tags) if tags else "auto"
        content, used, error = self.colab.chat(
            messages,
            model=model,
            temperature=0.35,
            max_tokens=min(int(self.config_mgr.config.max_tokens or 4096), 8192),
        )
        if content:
            self._last_colab_error = ""
            return content, used or model
        self._last_colab_error = error
        return None

    def colab_status(self) -> Dict:
        cfg = self.config_mgr.config
        self.colab.set_url(cfg.colab_url)
        probe = self.colab.probe()
        return {
            "url": probe.url,
            "reachable": probe.reachable,
            "health": probe.health,
            "models": probe.models,
            "hardware": probe.hardware,
            "vram_gb": probe.vram_gb,
            "error": probe.error,
            "saved_model": cfg.colab_model,
        }

    def connect_colab(self, url: str, model: str = "auto", auto: bool = True) -> Dict:
        cfg = self.config_mgr.config
        cfg.colab_url = normalize_url(url)
        cfg.colab_model = (model or "auto").strip() or "auto"
        cfg.colab_auto = bool(auto)
        cfg.ai_mode = "colab"
        self.config_mgr.save()
        self.colab.set_url(cfg.colab_url)
        return self.colab_status()

    def disconnect_colab(self) -> None:
        cfg = self.config_mgr.config
        cfg.colab_url = ""
        cfg.ai_mode = "api"
        self.config_mgr.save()
        self.colab.set_url("")

    def auto_select_colab_model(self) -> Dict:
        cfg = self.config_mgr.config
        self.colab.set_url(cfg.colab_url)
        tags = self.colab.fetch_tags() if cfg.colab_url else []
        entry = auto_select_colab(tags, vram_gb=15.0)
        cfg.colab_model = entry.ollama_tag
        cfg.colab_auto = True
        self.config_mgr.save()
        return {
            "id": entry.id,
            "title": entry.title,
            "model": entry.ollama_tag,
            "available_on_server": bool(ColabClient.matches(tags, entry.status_aliases())) if tags else False,
            "tags": tags,
        }

    def auto_select_local_model(self) -> Dict:
        entry = auto_select_local(hardware_snapshot())
        cfg = self.config_mgr.config
        cfg.local_tier = entry.tier
        self.config_mgr.save()
        return {
            "id": entry.id,
            "title": entry.title,
            "tier": entry.tier,
            "uncensored": entry.uncensored,
            "min_ram_gb": entry.min_ram_gb,
            "downloaded": self.config_mgr.models_dir.joinpath(LOCAL_MODEL_CATALOG[entry.tier].filename).is_file(),
        }

    def model_catalog_status(self) -> List[Dict]:
        cfg = self.config_mgr.config
        remote: List[str] = []
        if normalize_url(cfg.colab_url):
            self.colab.set_url(cfg.colab_url)
            remote = self.colab.fetch_tags() + self.colab.fetch_openai_models()
        return catalog_status(self.config_mgr.models_dir, remote)

    def unload_local_model(self) -> None:
        """Выгружает локальную GGUF-модель из ОЗУ при закрытии приложения."""
        self._llama_instance = None
        self._loaded_model_path = None
