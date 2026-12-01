#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds a standalone single-file binary for the current OS.

Linux  -> dist/AaronAICore          (ELF)
Windows-> dist/AaronAICore.exe      (run this script on Windows)
macOS  -> dist/Aaron AI Core.app    (run this script on macOS)

PyInstaller cannot cross-compile: build the Windows .exe on Windows and the
macOS .app on macOS. Everything else (free APIs, 50 neurons, Tools Center,
Vortex CLI installer) is bundled into the single executable.
"""

from __future__ import annotations

import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BUILD_VENV = ROOT / ".build-venv"
SPEC = ROOT / "aaron_ai" / "installer" / "aaron_ai.spec"
DIST = ROOT / "dist"


def maybe_reexec_modern_python() -> None:
    """Use a Python version supported by PyInstaller when the current one is too new."""
    if os.name == "nt" or sys.version_info < (3, 14):
        return
    for exe in ("python3.12", "python3.11", "python3.10"):
        path = shutil.which(exe)
        if path:
            os.execv(path, [path, str(Path(__file__).resolve())] + sys.argv[1:])


def run(cmd, cwd: Path = ROOT, check: bool = True) -> int:
    print("\n$ " + " ".join(str(c) for c in cmd), flush=True)
    proc = subprocess.run([str(c) for c in cmd], cwd=str(cwd))
    if check and proc.returncode != 0:
        raise SystemExit(proc.returncode)
    return proc.returncode


def venv_python() -> Path:
    return BUILD_VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def main() -> int:
    maybe_reexec_modern_python()
    print("=" * 74)
    print("  Aaron AI Core v6.1 — standalone binary builder")
    print(f"  Host: {platform.system()} {platform.release()} | Python {platform.python_version()}")
    print(f"  GitHub: https://github.com/otingaline71-dotcom/vortex-code")
    print("=" * 74)

    if not BUILD_VENV.exists():
        run([sys.executable, "-m", "venv", str(BUILD_VENV)])
    py = venv_python()
    if not py.is_file():
        print(f"[!] build venv python not found: {py}")
        return 1

    run([py, "-m", "pip", "install", "--disable-pip-version-check", "--upgrade", "pip"])

    pyinstaller_spec = "pyinstaller"
    if sys.version_info < (3, 9):
        pyinstaller_spec = "pyinstaller<6"  # last line that comfortably supports Win7/Python 3.8
    run([py, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")])
    run([py, "-m", "pip", "install", "--disable-pip-version-check", pyinstaller_spec])

    print("\n== C++ accelerator (optional) ==")
    run([py, str(ROOT / "native" / "build_native.py")], check=False)

    print("\n== PyInstaller one-file build ==")
    run(
        [
            py,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--distpath",
            str(DIST),
            "--workpath",
            str(ROOT / "build" / "pyinstaller"),
            str(SPEC),
        ]
    )

    print("\n" + "=" * 74)
    print("  Готово:")
    if os.name == "nt":
        print(f"    {DIST / 'AaronAICore.exe'}")
    elif platform.system().lower() == "darwin":
        print(f"    {DIST / 'Aaron AI Core.app'}")
        print(f"    {DIST / 'AaronAICore'}")
    else:
        print(f"    {DIST / 'AaronAICore'}")
    print("  Это самодостаточный файл: Python и зависимости уже внутри.")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
