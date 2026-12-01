# -*- coding: utf-8 -*-
"""Unified model catalog: local GGUF PCs, uncensored Huihui-ai models and Colab nodes.

The catalog powers the Colab catalog dialog, the model auto-selection and the
status checks ("проверить каждый").
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import platform
import shutil
import subprocess
from typing import Dict, List, Optional, Tuple

from aaron_ai.core.hardware_guard import HardwareGuard
from aaron_ai.core.models import LOCAL_MODEL_CATALOG, LocalModelSpec


@dataclass(frozen=True)
class ModelEntry:
    id: str
    title: str
    kind: str  # "local" | "colab"
    target: str  # "pc" | "colab" | "any"
    uncensored: bool = False
    size_gb: float = 0.0
    min_ram_gb: float = 0.0
    min_vram_gb: float = 0.0
    quant: str = ""
    repo: str = ""
    filename: str = ""
    ollama_tag: str = ""
    aliases: Tuple[str, ...] = ()
    description: str = ""
    tier: str = ""
    pull_tag: str = ""
    priority: int = 0

    def status_aliases(self) -> List[str]:
        values = [self.ollama_tag, self.id, self.pull_tag] + list(self.aliases)
        return [v.strip() for v in values if v and str(v).strip()]


def _local_entry(spec: LocalModelSpec, uncensored: bool = False, priority: int = 0) -> ModelEntry:
    return ModelEntry(
        id=spec.tier,
        title=spec.title,
        kind="local",
        target="pc",
        uncensored=uncensored,
        size_gb=round(spec.size_bytes / (1024 ** 3), 2),
        min_ram_gb=spec.ram_required_gb,
        quant="GGUF",
        repo=spec.repo,
        filename=spec.filename,
        ollama_tag=spec.ollama_tag,
        aliases=(spec.tier, spec.filename),
        description=spec.description,
        tier=spec.tier,
        priority=priority,
    )


LOCAL_ENTRIES: List[ModelEntry] = [
    _local_entry(LOCAL_MODEL_CATALOG["huihui4b"], uncensored=True, priority=10),
    _local_entry(LOCAL_MODEL_CATALOG["huihui_e2b"], uncensored=True, priority=8),
    _local_entry(LOCAL_MODEL_CATALOG["weak"], uncensored=False, priority=1),
    _local_entry(LOCAL_MODEL_CATALOG["medium"], uncensored=False, priority=2),
    _local_entry(LOCAL_MODEL_CATALOG["strong"], uncensored=False, priority=3),
]

COLAB_ENTRIES: List[ModelEntry] = [
    ModelEntry(
        id="huihui-coder",
        title="Huihui Qwen3.8 27B Coder390 abliterated (Q3_K_M)",
        kind="colab",
        target="colab",
        uncensored=True,
        size_gb=13.6,
        min_vram_gb=14.0,
        quant="Q3_K_M",
        repo="huihui-ai/Huihui-Qwen3.8-27B-Coder390-EfficientThink-abliterated",
        filename="Huihui-Qwen3.8-27B-Coder390-EfficientThink-abliterated-Q3_K_M.gguf",
        ollama_tag="huihui-coder",
        pull_tag="hf.co/mradermacher/Huihui-Qwen3.8-27B-Coder390-EfficientThink-abliterated-GGUF:Q3_K_M",
        aliases=("huihui-coder:latest", "huihui-qwen", "huihui-qwen:latest"),
        description="Главная модель для Google Colab T4: код, агентные задачи, без цензуры (aliases huihui-coder / huihui-qwen).",
        priority=10,
    ),
    ModelEntry(
        id="huihui-27b",
        title="Huihui Qwen3.8 27B abliterated (Q3_K)",
        kind="colab",
        target="colab",
        uncensored=True,
        size_gb=13.5,
        min_vram_gb=14.0,
        quant="Q3_K",
        repo="huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF",
        filename="Huihui-Qwen3.8-27B-abliterated-Q3_K.gguf",
        ollama_tag="huihui-27b",
        pull_tag="hf.co/huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF:Q3_K",
        aliases=("huihui-27b:latest", "huihui-qwen3.8-27b", "qwen3.8-27b"),
        description="Универсальная 27B abliterated-модель для Colab T4/L4/A100.",
        priority=8,
    ),
]

DEFAULT_COLAB_FOLDER = Path("/home/ronimakaroni/Документы/гугл колаб")


def all_entries() -> List[ModelEntry]:
    return list(LOCAL_ENTRIES) + list(COLAB_ENTRIES)


def local_entries() -> List[ModelEntry]:
    return list(LOCAL_ENTRIES)


def colab_entries() -> List[ModelEntry]:
    return list(COLAB_ENTRIES)


def find_entry(model_id: str) -> Optional[ModelEntry]:
    needle = (model_id or "").strip().lower()
    for entry in all_entries():
        if entry.id.lower() == needle:
            return entry
        if entry.ollama_tag.lower() == needle:
            return entry
        if needle in [a.lower() for a in entry.aliases]:
            return entry
    return None


def local_downloaded(entry: ModelEntry, models_dir: Path) -> bool:
    spec = LOCAL_MODEL_CATALOG.get(entry.tier)
    if not spec:
        return False
    path = Path(models_dir) / spec.filename
    return path.is_file() and path.stat().st_size > 10_000_000


def _nvidia_vram_gb() -> float:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return 0.0
    try:
        out = subprocess.run(
            [exe, "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        values = [float(x.strip()) for x in (out.stdout or "").splitlines() if x.strip()]
        if values:
            return round(max(values) / 1024.0, 2)
    except Exception:
        pass
    return 0.0


def hardware_snapshot() -> Dict[str, object]:
    total_ram, avail_ram = HardwareGuard.get_ram_stats_gb()
    has_gpu = HardwareGuard.detect_gpu()
    vram = _nvidia_vram_gb() if has_gpu else 0.0
    if has_gpu and vram == 0.0 and platform.system().lower() == "darwin":
        vram = total_ram  # Apple Silicon unified memory
    return {
        "total_ram_gb": total_ram,
        "available_ram_gb": avail_ram,
        "has_gpu": has_gpu,
        "vram_gb": vram,
        "cpu_cores": os.cpu_count() or 2,
        "machine": platform.machine(),
    }


def auto_select_local(profile: Optional[Dict[str, object]] = None) -> ModelEntry:
    """Picks the largest uncensored local model that fits the PC (RAM/VRAM), else Qwen weak."""
    profile = profile or hardware_snapshot()
    avail = float(profile.get("available_ram_gb") or 0)
    total = float(profile.get("total_ram_gb") or 0)
    vram = float(profile.get("vram_gb") or 0)
    # Use the larger of currently-free RAM and a conservative total-RAM budget.
    budget = max(avail, total - 2.5, vram if vram > 0 else 0)
    candidates = [e for e in LOCAL_ENTRIES if e.uncensored]
    candidates.sort(key=lambda e: (e.priority, e.min_ram_gb), reverse=True)
    for entry in candidates:
        if budget >= entry.min_ram_gb:
            return entry
    return _local_entry(LOCAL_MODEL_CATALOG["weak"], uncensored=False)


def auto_select_colab(available_names: Optional[List[str]] = None, vram_gb: float = 15.0) -> ModelEntry:
    """Prefers the coder alias already present on the Colab server, then the 27B model."""
    names = [n.lower() for n in (available_names or [])]
    for entry in COLAB_ENTRIES:
        if entry.min_vram_gb and vram_gb and vram_gb + 0.1 < entry.min_vram_gb:
            continue
        for alias in entry.status_aliases():
            if alias.lower() in names or (alias.lower() + ":latest") in names:
                return entry
    # Colab T4 default: the official script pulls huihui-coder.
    return COLAB_ENTRIES[0] if vram_gb >= 12 else COLAB_ENTRIES[1]


def catalog_status(models_dir: Path, remote_models: Optional[List[str]] = None) -> List[Dict[str, object]]:
    """Checks every catalog entry: local file presence and remote Colab tags."""
    remote = [m.lower() for m in (remote_models or [])]
    result: List[Dict[str, object]] = []
    for entry in all_entries():
        item = {
            "id": entry.id,
            "title": entry.title,
            "kind": entry.kind,
            "target": entry.target,
            "uncensored": entry.uncensored,
            "size_gb": entry.size_gb,
            "min_ram_gb": entry.min_ram_gb,
            "min_vram_gb": entry.min_vram_gb,
            "quant": entry.quant,
            "repo": entry.repo,
            "description": entry.description,
            "available": False,
            "detail": "",
        }
        if entry.kind == "local":
            downloaded = local_downloaded(entry, models_dir)
            item["available"] = downloaded
            item["detail"] = "скачана" if downloaded else "не скачана"
        else:
            matches = [a for a in entry.status_aliases() if a.lower() in remote or (a.lower() + ":latest") in remote]
            item["available"] = bool(matches)
            item["detail"] = ("на сервере: " + ", ".join(matches[:3])) if matches else "нет на сервере"
        result.append(item)
    return result
