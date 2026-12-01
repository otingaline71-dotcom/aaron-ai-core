# -*- coding: utf-8 -*-
"""Client for a Google Colab Ollama/OpenAI-compatible GPU tunnel.

The Colab notebook in `/home/ronimakaroni/Документы/гугл колаб` starts Ollama and
a Cloudflare tunnel. This client probes that tunnel, checks every catalog model
(`/api/tags` + `/v1/models`), reports hardware when the server exposes it and
performs chat completions with the chosen uncensored Huihui-ai model.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any, Dict, List, Optional, Tuple

import requests

DEFAULT_TIMEOUT = (6, 90)
_PROBE_TIMEOUT = (4, 8)


@dataclass
class ColabProbe:
    url: str
    reachable: bool = False
    health: str = ""
    models: List[str] = None  # type: ignore[assignment]
    hardware: Dict[str, Any] = None  # type: ignore[assignment]
    error: str = ""

    def __post_init__(self) -> None:
        if self.models is None:
            self.models = []
        if self.hardware is None:
            self.hardware = {}

    @property
    def vram_gb(self) -> float:
        for key in ("vram_gb", "gpu_memory_gb", "total_vram_gb"):
            try:
                if key in self.hardware:
                    return float(self.hardware[key])
            except Exception:
                pass
        # Unknown tunnel: assume the Colab script default (Tesla T4, 15 GB).
        return 15.0


def normalize_url(url: str) -> str:
    raw = (url or "").strip()
    if not raw or raw.lower() in ("auto", "local", "off"):
        return ""
    if not re.match(r"^https?://", raw, re.IGNORECASE):
        raw = "https://" + raw
    return raw.rstrip("/")


class ColabClient:
    def __init__(self, base_url: str = "") -> None:
        self.base_url = normalize_url(base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "AaronAI-Colab/6.1"})

    def set_url(self, url: str) -> str:
        self.base_url = normalize_url(url)
        return self.base_url

    # ------------------------------------------------------------------ probes

    def _get_json(self, path: str, timeout=DEFAULT_TIMEOUT) -> Optional[Any]:
        if not self.base_url:
            return None
        try:
            r = self.session.get(
                self.base_url + path,
                timeout=timeout,
                headers={"ngrok-skip-browser-warning": "true"},
            )
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        return None

    def fetch_health(self) -> str:
        for path in ("/health", "/", "/api/version"):
            data = self._get_json(path, timeout=_PROBE_TIMEOUT)
            if data is not None:
                if isinstance(data, dict):
                    return str(data.get("status") or data.get("version") or "online")
                return "online"
        return ""

    def fetch_tags(self) -> List[str]:
        data = self._get_json("/api/tags", timeout=_PROBE_TIMEOUT)
        names: List[str] = []
        if isinstance(data, dict):
            for item in data.get("models") or []:
                name = str(item.get("name") or item.get("model") or "").strip()
                if name and name not in names:
                    names.append(name)
        return names

    def fetch_openai_models(self) -> List[str]:
        data = self._get_json("/v1/models", timeout=_PROBE_TIMEOUT)
        names: List[str] = []
        if isinstance(data, dict):
            for item in data.get("data") or []:
                name = str(item.get("id") or "").strip()
                if name and name not in names:
                    names.append(name)
        return names

    def fetch_hardware(self) -> Dict[str, Any]:
        data = self._get_json("/hardware", timeout=_PROBE_TIMEOUT)
        if isinstance(data, dict):
            return data
        data = self._get_json("/api/ps", timeout=_PROBE_TIMEOUT)
        if isinstance(data, dict):
            return {"loaded_models": data.get("models") or []}
        return {}

    def probe(self) -> ColabProbe:
        result = ColabProbe(url=self.base_url)
        if not self.base_url:
            result.error = "URL туннеля не указан"
            return result
        try:
            tags = self.fetch_tags()
            openai_models = self.fetch_openai_models()
            health = self.fetch_health()
            hardware = self.fetch_hardware()
            models = list(dict.fromkeys(tags + openai_models))
            result.reachable = bool(models or health)
            result.health = health or ("online" if result.reachable else "")
            result.models = models
            result.hardware = hardware or {}
            if not result.reachable:
                result.error = "Туннель не отвечает (Ollama/Cloudflared не запущены?)"
        except Exception as exc:
            result.error = str(exc)
        return result

    # ------------------------------------------------------------------ chat

    @staticmethod
    def _match_model(requested: str, available: List[str]) -> str:
        if requested and requested.lower() not in ("auto", ""):
            return requested
        if not available:
            return "huihui-coder:latest"
        lowered = {m.lower(): m for m in available}
        for candidate in (
            "huihui-coder:latest",
            "huihui-coder",
            "huihui-qwen:latest",
            "huihui-qwen",
            "huihui-27b:latest",
            "huihui-27b",
        ):
            if candidate in lowered:
                return lowered[candidate]
        # Prefer uncensored names if present, else the first available model.
        for name in available:
            if "huihui" in name.lower():
                return name
        return available[0]

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: str = "auto",
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> Tuple[Optional[str], str, str]:
        """Returns (content, used_model, error)."""
        if not self.base_url:
            return None, "", "Colab URL не указан"
        tags = self.fetch_tags()
        used = self._match_model(model, tags)
        payload = {
            "model": used,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        try:
            r = self.session.post(
                self.base_url + "/v1/chat/completions",
                json=payload,
                timeout=DEFAULT_TIMEOUT,
                headers={"ngrok-skip-browser-warning": "true"},
            )
            if r.status_code == 200:
                data = r.json()
                choices = data.get("choices") or []
                if choices:
                    content = (choices[0].get("message") or {}).get("content") or ""
                    if content.strip():
                        return content.strip(), used, ""
            # Fallback to native Ollama API.
            r2 = self.session.post(
                self.base_url + "/api/chat",
                json={"model": used, "messages": messages, "stream": False},
                timeout=DEFAULT_TIMEOUT,
            )
            if r2.status_code == 200:
                data = r2.json()
                content = (data.get("message") or {}).get("content") or ""
                if content.strip():
                    return content.strip(), used, ""
            return None, used, f"HTTP {r.status_code}: {(r.text or '')[:200]}"
        except Exception as exc:
            return None, used, str(exc)

    def pull(self, name: str, progress_cb=None) -> Tuple[bool, str]:
        """Asks the Colab Ollama server to pull a model (streaming progress)."""
        if not self.base_url:
            return False, "Colab URL не указан"
        if not name:
            return False, "Не указано имя модели"
        try:
            with self.session.post(
                self.base_url + "/api/pull",
                json={"name": name, "stream": True},
                stream=True,
                timeout=(10, 3600),
                headers={"ngrok-skip-browser-warning": "true"},
            ) as resp:
                if resp.status_code != 200:
                    return False, f"HTTP {resp.status_code}: {(resp.text or '')[:200]}"
                for raw in resp.iter_lines(decode_unicode=False):
                    if not raw:
                        continue
                    line = raw.decode("utf-8", errors="replace") if isinstance(raw, (bytes, bytearray)) else str(raw)
                    try:
                        data = json.loads(line)
                    except Exception:
                        continue
                    if data.get("error"):
                        return False, str(data["error"])
                    total = int(data.get("total") or 0)
                    completed = int(data.get("completed") or 0)
                    status = str(data.get("status") or "")
                    if progress_cb:
                        try:
                            progress_cb((completed / total) if total else 0.0, status, completed, total)
                        except Exception:
                            pass
                return True, "готово"
        except Exception as exc:
            return False, str(exc)

    @staticmethod
    def matches(available: List[str], aliases: List[str]) -> List[str]:
        names = {a.lower() for a in available}
        found = []
        for alias in aliases:
            low = alias.lower()
            if low in names or (low + ":latest") in names or low.replace(":latest", "") in names:
                found.append(alias)
        return found
