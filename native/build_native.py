#!/usr/bin/env python3
"""Builds the optional C++ accelerator for Aaron AI Core.

Works on Linux (g++/clang++), macOS (clang++) and Windows (MinGW g++ or MSVC cl).
The Python application always has a pure-Python fallback, so a failed build is
never fatal — it just disables the native fast paths.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "native" / "aaron_native_core.cpp"
PKG_DIR = ROOT / "aaron_ai" / "native" / "lib"
BUILD_DIR = ROOT / "native" / "build"

SYSTEM = platform.system().lower()


def lib_name() -> str:
    if SYSTEM == "windows":
        return "aaron_native_core.dll"
    if SYSTEM == "darwin":
        return "aaron_native_core.dylib"
    return "aaron_native_core.so"


def find_compilers() -> list[list[str]]:
    candidates: list[list[str]] = []
    if SYSTEM == "windows":
        for exe in ("g++", "clang++"):
            path = shutil.which(exe)
            if path:
                candidates.append([path, "-O3", "-shared", "-std=c++17", "-o", str(BUILD_DIR / lib_name()), str(SRC)])
        cl = shutil.which("cl")
        if cl:
            candidates.append(
                [cl, "/nologo", "/O2", "/LD", str(SRC), f"/Fe:{BUILD_DIR / lib_name()}"]
            )
    else:
        for exe in ("g++", "clang++", "c++"):
            path = shutil.which(exe)
            if path:
                candidates.append(
                    [path, "-O3", "-std=c++17", "-shared", "-fPIC", "-o", str(BUILD_DIR / lib_name()), str(SRC)]
                )
    return candidates


def build() -> int:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    PKG_DIR.mkdir(parents=True, exist_ok=True)

    if not SRC.is_file():
        print(f"[native] source not found: {SRC}")
        return 1

    errors: list[str] = []
    for cmd in find_compilers():
        print("[native] " + " ".join(cmd))
        try:
            proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
        except Exception as exc:
            errors.append(f"{cmd[0]}: {exc}")
            continue
        if proc.returncode == 0 and (BUILD_DIR / lib_name()).is_file():
            target_pkg = PKG_DIR / lib_name()
            shutil.copy2(BUILD_DIR / lib_name(), target_pkg)
            # Compatibility copy for old Windows launchers / legacy bridge.
            legacy_copy = ROOT / lib_name()
            try:
                shutil.copy2(BUILD_DIR / lib_name(), legacy_copy)
            except Exception:
                pass
            print(f"[native] built: {target_pkg}")
            return 0
        errors.append((proc.stderr or proc.stdout or "").strip()[:800])

    print("[native] compiler not found or build failed; Python fallback will be used.")
    for err in errors[:3]:
        print("[native] " + err)
    return 0


if __name__ == "__main__":
    sys.exit(build())
