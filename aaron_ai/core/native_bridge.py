# -*- coding: utf-8 -*-
"""Cross-platform ctypes bridge to the optional Aaron C++ accelerator.

The library is built by ``python native/build_native.py``. If it is missing,
every call transparently falls back to pure Python (the application never
depends on a compiler being installed).
"""

from __future__ import annotations

import ctypes
import math
import os
import platform
from pathlib import Path
import re
import threading
from typing import List, Optional, Sequence


def _lib_filename() -> str:
    system = platform.system().lower()
    if system == "windows":
        return "aaron_native_core.dll"
    if system == "darwin":
        return "aaron_native_core.dylib"
    return "aaron_native_core.so"


def _candidate_paths() -> List[Path]:
    here = Path(__file__).resolve()
    repo_root = here.parent.parent.parent
    names = [_lib_filename(), "aaron_native_core.dll", "aaron_native_core.so", "aaron_native_core.dylib"]
    candidates: List[Path] = []
    env_path = os.environ.get("AARON_NATIVE_LIB", "").strip()
    if env_path:
        candidates.append(Path(env_path))
    for base in (
        here.parent.parent / "native" / "lib",
        here.parent.parent / "native",
        repo_root,
        repo_root / "native" / "build",
        repo_root / "legacy",
    ):
        for name in names:
            candidates.append(base / name)
    seen = set()
    result: List[Path] = []
    for item in candidates:
        key = str(item)
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


class NativeCore:
    """Thin, crash-safe wrapper around the optional shared library."""

    def __init__(self) -> None:
        self._lib = None
        self._lock = threading.Lock()
        self.path: Optional[Path] = None
        self._load()

    def _load(self) -> None:
        for path in _candidate_paths():
            if not path.is_file():
                continue
            try:
                lib = ctypes.CDLL(str(path))
                lib.aaron_core_version.restype = ctypes.c_int
                lib.aaron_fnv1a_hash.argtypes = [ctypes.c_char_p, ctypes.c_int]
                lib.aaron_fnv1a_hash.restype = ctypes.c_uint64
                lib.aaron_cosine_similarity.argtypes = [
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.c_int,
                ]
                lib.aaron_cosine_similarity.restype = ctypes.c_double
                lib.aaron_text_vector.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_double), ctypes.c_int]
                lib.aaron_text_vector.restype = None
                lib.aaron_text_cosine.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
                lib.aaron_text_cosine.restype = ctypes.c_double
                lib.aaron_rank_texts.argtypes = [
                    ctypes.c_char_p,
                    ctypes.POINTER(ctypes.c_char_p),
                    ctypes.c_int,
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.c_int,
                ]
                lib.aaron_rank_texts.restype = ctypes.c_int
                lib.aaron_hebbian_update.argtypes = [
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.c_int,
                    ctypes.c_double,
                ]
                lib.aaron_hebbian_update.restype = None
                self._lib = lib
                self.path = path
                return
            except Exception:
                continue

    @property
    def available(self) -> bool:
        return self._lib is not None

    def version(self) -> int:
        if not self._lib:
            return 0
        try:
            return int(self._lib.aaron_core_version())
        except Exception:
            return 0

    def hash_text(self, text: str) -> int:
        if not self._lib:
            return _py_fnv1a(text)
        raw = text.encode("utf-8", errors="ignore")
        return int(self._lib.aaron_fnv1a_hash(raw, len(raw)))

    def text_vector(self, text: str, dim: int = 64) -> List[float]:
        dim = max(8, int(dim))
        if not self._lib:
            return _py_text_vector(text, dim)
        buf = (ctypes.c_double * dim)()
        try:
            self._lib.aaron_text_vector(text.encode("utf-8", errors="ignore"), buf, dim)
            return [float(buf[i]) for i in range(dim)]
        except Exception:
            return _py_text_vector(text, dim)

    def cosine(self, a: Sequence[float], b: Sequence[float]) -> float:
        if not a or not b:
            return 0.0
        n = min(len(a), len(b))
        if not self._lib:
            return _py_cosine(a[:n], b[:n])
        va = (ctypes.c_double * n)(*[float(x) for x in a[:n]])
        vb = (ctypes.c_double * n)(*[float(x) for x in b[:n]])
        try:
            return float(self._lib.aaron_cosine_similarity(va, vb, n))
        except Exception:
            return _py_cosine(a[:n], b[:n])

    def text_cosine(self, a: str, b: str, dim: int = 64) -> float:
        if not self._lib:
            return _py_cosine(_py_text_vector(a, dim), _py_text_vector(b, dim))
        try:
            return float(self._lib.aaron_text_cosine(a.encode("utf-8", errors="ignore"), b.encode("utf-8", errors="ignore"), int(dim)))
        except Exception:
            return _py_cosine(_py_text_vector(a, dim), _py_text_vector(b, dim))

    def rank_texts(self, query: str, docs: Sequence[str], dim: int = 64) -> List[float]:
        docs = [d or "" for d in docs]
        if not docs:
            return []
        if not self._lib:
            qv = _py_text_vector(query, dim)
            return [_py_cosine(qv, _py_text_vector(d, dim)) for d in docs]
        n = len(docs)
        arr = (ctypes.c_char_p * n)(*[d.encode("utf-8", errors="ignore") for d in docs])
        out = (ctypes.c_double * n)()
        try:
            self._lib.aaron_rank_texts(query.encode("utf-8", errors="ignore"), arr, n, out, int(dim))
            return [float(out[i]) for i in range(n)]
        except Exception:
            qv = _py_text_vector(query, dim)
            return [_py_cosine(qv, _py_text_vector(d, dim)) for d in docs]

    def hebbian_update(self, weights: List[float], signal: Sequence[float], rate: float = 0.05) -> List[float]:
        n = min(len(weights), len(signal))
        if n <= 0:
            return weights
        if not self._lib:
            return _py_hebbian(weights, signal, rate)
        wa = (ctypes.c_double * n)(*[float(w) for w in weights[:n]])
        sa = (ctypes.c_double * n)(*[float(s) for s in signal[:n]])
        try:
            self._lib.aaron_hebbian_update(wa, sa, n, float(rate))
            return [float(wa[i]) for i in range(n)]
        except Exception:
            return _py_hebbian(weights, signal, rate)


# ---------------------------------------------------------------- pure Python fallbacks

_WORD_RE = re.compile(r"[0-9A-Za-zА-Яа-яЁёӘәІіҢңҒғҮүҰұҚқӨөҺһ\u0080-\uffff]{2,}")


def _py_fnv1a(text: str) -> int:
    h = 0xCBF29CE484222325
    for byte in text.encode("utf-8", errors="ignore"):
        h ^= byte
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def _py_text_vector(text: str, dim: int = 64) -> List[float]:
    vec = [0.0] * dim
    for word in _WORD_RE.findall((text or "").lower()):
        h = _py_fnv1a(word)
        idx = h % dim
        sign = -1.0 if (h & (1 << 63)) else 1.0
        vec[idx] += sign * (1.0 + math.log(1.0 + len(word)) * 0.15)
    norm = math.sqrt(sum(v * v for v in vec))
    if norm:
        vec = [v / norm for v in vec]
    return vec


def _py_cosine(a: Sequence[float], b: Sequence[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _py_hebbian(weights: List[float], signal: Sequence[float], rate: float) -> List[float]:
    out = list(weights)
    for i in range(min(len(out), len(signal))):
        out[i] = max(-4.0, min(4.0, out[i] + rate * float(signal[i])))
    return out


native_core = NativeCore()
