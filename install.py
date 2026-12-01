#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cross-platform installer for Aaron AI Core (Windows 7+, Linux 5.x+, macOS).

The installer asks which OS/version you have, prepares an isolated environment,
installs dependencies, builds the optional C++ accelerator and can install the
VortexCode CLI with commands tailored to the selected system.
"""

from __future__ import annotations

import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from typing import Optional

ROOT = Path(__file__).resolve().parent
GITHUB_REPO = "https://github.com/otingaline71-dotcom/vortex-code"
VENV = ROOT / ".venv"


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def venv_python() -> Path:
    return VENV / "Scripts" / "python.exe" if is_windows() else VENV / "bin" / "python"


def run(cmd, cwd: Optional[Path] = None, check: bool = False) -> int:
    print("\n$ " + " ".join(str(c) for c in cmd), flush=True)
    try:
        proc = subprocess.run([str(c) for c in cmd], cwd=str(cwd or ROOT))
        if check and proc.returncode != 0:
            raise SystemExit(proc.returncode)
        return proc.returncode
    except FileNotFoundError:
        print(f"[!] Команда не найдена: {cmd[0]}")
        return 127


def ask(prompt: str, default: str = "") -> str:
    try:
        value = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        return default
    return value or default


def yes(prompt: str, default: bool = True) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    value = ask(f"{prompt} {suffix}: ").lower()
    if not value:
        return default
    return value in ("y", "yes", "д", "да", "1")


def choose_profile():
    try:
        from aaron_ai.services.system_probe import detect_system, profile_from_choice
    except Exception as exc:
        print(f"[!] Диагностика недоступна: {exc}")
        return None

    real = detect_system()
    print("\n== Определение системы ==")
    print("  " + real.pretty())
    print(f"  GitHub: {GITHUB_REPO}")
    if real.notes:
        for note in real.notes:
            print("  ! " + note)

    choice = ask("\nОС [auto/windows/linux/macos] (Enter = автоопределение): ", "auto").lower()
    auto_mode = choice in ("", "auto", "авто")
    family = real.os_family if auto_mode else choice

    label = ""
    default_ver = ""
    if family == "windows":
        default_win = "11" if real.windows_build >= 22000 else ("10" if real.windows_build >= 10240 else ("8.1" if real.windows_build == 9600 else "7"))
        default_ver = default_win
        ver = ask(f"Версия Windows [7/8/8.1/10/11] (Enter = {default_win}): ", default_win)
        label = "Windows " + ver
    elif family == "linux":
        default_ver = str(real.linux_kernel_major or 5)
        ver = ask(f"Версия ядра Linux (major, Enter = {default_ver}): ", default_ver)
        label = "Linux " + ver
    elif family == "macos":
        default_ver = real.macos_version or "14"
        ver = ask(f"Версия macOS (Enter = {default_ver}): ", default_ver)
        label = ver

    try:
        if auto_mode and ver == default_ver:
            profile = real
        else:
            profile = profile_from_choice(family, label)
    except Exception:
        profile = real
    print("\nБудет использоваться:")
    print("  " + profile.pretty())
    if profile.notes:
        for note in profile.notes:
            print("  ! " + note)
    return profile


def ensure_environment() -> bool:
    use_venv = True
    if not venv_python().is_file():
        print("\n== Создание изолированного окружения .venv ==")
        code = run([sys.executable, "-m", "venv", str(VENV)])
        if code != 0 or not venv_python().is_file():
            use_venv = False
            print("[!] venv недоступен. Установка продолжится через --user.")
            if platform.system().lower() == "linux":
                print("    Подсказка: sudo apt install python3-venv   (Debian/Ubuntu)")
    py = venv_python() if use_venv else Path(sys.executable)

    run([py, "-m", "pip", "install", "--disable-pip-version-check", "--upgrade", "pip"])
    req = ROOT / "requirements.txt"
    code = run([py, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(req)])
    if code != 0:
        print("[!] Не все зависимости установились. Приложение может работать в ограниченном режиме.")
        if profile_is_win7():
            print("    Windows 7: используйте Python 3.8 и установите Pillow/cryptography вручную.")
    run([py, "-m", "pip", "install", "--disable-pip-version-check", "--no-build-isolation", "--no-deps", "-e", str(ROOT)])

    print("\n== Сборка C++ ускорителя (необязательно) ==")
    run([sys.executable, str(ROOT / "native" / "build_native.py")])
    return use_venv


_PROFILE_JSON = {"family": "", "label": ""}


def profile_is_win7() -> bool:
    return _PROFILE_JSON.get("label", "").lower().startswith("windows 7")


def install_vortex_cli(use_venv: bool, profile) -> None:
    if profile is None:
        return
    print("\n== VortexCode CLI ==")
    if not yes("Установить VortexCode CLI (бесплатный харнес + API) сейчас?", True):
        print("Можно позже: Tools Center → «Скачать / установить Vortex CLI».")
        return
    py = venv_python() if use_venv else Path(sys.executable)
    if not py.is_file():
        py = Path(sys.executable)
    tmp = Path(tempfile.mkstemp(prefix="aaron_profile_", suffix=".json")[1])
    try:
        tmp.write_text(json.dumps(profile.to_dict(), ensure_ascii=False), encoding="utf-8")
        code = (
            "import json,sys\n"
            "from aaron_ai.services.system_probe import SystemProfile\n"
            "from aaron_ai.services.installer import quick_install\n"
            f"data=json.load(open({str(tmp)!r}, encoding='utf-8'))\n"
            "profile=SystemProfile(**data)\n"
            "res=quick_install(profile=profile, use_ai=True)\n"
            "print(res.text())\n"
            "sys.exit(0 if res.success else 1)\n"
        )
        run([py, "-c", code])
    finally:
        try:
            tmp.unlink()
        except Exception:
            pass


def main() -> int:
    print("=" * 78)
    print("  Aaron AI Core v6.1 — FREE installer / cross-platform bootstrap")
    print("  Windows 7+ · Linux 5.x+ · macOS · no subscriptions · no embedded keys")
    print("  GitHub: " + GITHUB_REPO)
    print("=" * 78)

    profile = choose_profile()
    if profile is not None:
        _PROFILE_JSON["family"] = profile.os_family
        _PROFILE_JSON["label"] = profile.release
    use_venv = ensure_environment()
    install_vortex_cli(use_venv, profile)

    print("\n" + "=" * 78)
    print("  Готово. Запуск:")
    if use_venv:
        print(f"    {venv_python()} -m aaron_ai.main")
    else:
        print(f"    {sys.executable} -m aaron_ai.main")
    print("  Или используйте START_AARON_AI.sh / START_AARON_AI.cmd / start.command")
    print("  Legacy full suite: python aaron_ai_core.py")
    print("  GitHub: " + GITHUB_REPO)
    print("=" * 78)

    if yes("Запустить Aaron AI сейчас?", False):
        py = venv_python() if use_venv else Path(sys.executable)
        return run([py, "-m", "aaron_ai.main"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
