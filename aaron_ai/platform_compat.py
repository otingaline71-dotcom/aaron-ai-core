# -*- coding: utf-8 -*-
"""Small cross-platform compatibility layer (Windows 7+, Linux, macOS).

Centralises the OS-specific bits that used to live inside the Windows-only
launcher: opening URLs, hiding child console windows, native library names,
terminal commands and safe subprocess helpers.
"""

from __future__ import annotations

import os
import platform
import shlex
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Dict, List, Optional, Sequence

GITHUB_REPO_URL = "https://github.com/otingaline71-dotcom/vortex-code"
GITHUB_ZIP_URL = GITHUB_REPO_URL + "/archive/refs/heads/main.zip"
GITHUB_RELEASES_URL = GITHUB_REPO_URL + "/releases"


def system_key() -> str:
    system = platform.system().lower()
    if system == "windows":
        return "windows"
    if system == "darwin":
        return "macos"
    return "linux"


def is_windows() -> bool:
    return system_key() == "windows"


def is_macos() -> bool:
    return system_key() == "macos"


def is_linux() -> bool:
    return system_key() == "linux"


def native_lib_name() -> str:
    if is_windows():
        return "aaron_native_core.dll"
    if is_macos():
        return "aaron_native_core.dylib"
    return "aaron_native_core.so"


def hidden_creationflags() -> int:
    if is_windows():
        return 0x08000000  # CREATE_NO_WINDOW
    return 0


def hidden_startupinfo():
    if not is_windows():
        return None
    try:
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        return info
    except Exception:
        return None


def open_url(url: str) -> bool:
    """Opens a URL in the default browser on Windows / Linux / macOS."""
    try:
        if is_windows():
            os.startfile(url)  # type: ignore[attr-defined]
            return True
    except Exception:
        pass
    try:
        if is_macos():
            subprocess.Popen(["open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        if is_linux():
            opener = shutil.which("xdg-open") or shutil.which("gio")
            if opener:
                args = [opener, url] if opener.endswith("xdg-open") else [opener, "open", url]
                subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
    except Exception:
        pass
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def shell_name() -> str:
    if is_windows():
        return "powershell" if shutil.which("powershell") else "cmd"
    shell = os.environ.get("SHELL", "")
    return Path(shell).name if shell else "sh"


def run_shell(
    command: str,
    cwd: Optional[Path] = None,
    timeout: int = 900,
    dry_run: bool = False,
) -> Dict[str, object]:
    """Runs a shell command and returns stdout/stderr/returncode."""
    if dry_run:
        return {"command": command, "returncode": 0, "stdout": "[dry-run]", "stderr": ""}
    if is_windows():
        argv = ["cmd", "/c", command]
    else:
        argv = ["/bin/sh", "-lc", command]
    try:
        proc = subprocess.run(
            argv,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=hidden_creationflags(),
            startupinfo=hidden_startupinfo(),
        )
        return {
            "command": command,
            "returncode": int(proc.returncode),
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
        }
    except Exception as exc:
        return {"command": command, "returncode": -1, "stdout": "", "stderr": str(exc)}


def python_executable() -> str:
    """Returns a real Python interpreter (the frozen Aaron binary is not a Python)."""
    if not getattr(sys, "frozen", False):
        return sys.executable
    for name in ("python3.12", "python3.11", "python3.10", "python3.9", "python3.8", "python3", "python", "py"):
        path = shutil.which(name)
        if path:
            return path
    return ""


def run_python(args: Sequence[str], cwd: Optional[Path] = None, timeout: int = 900) -> Dict[str, object]:
    py = python_executable()
    if not py:
        return {
            "command": "python " + " ".join(args),
            "returncode": -1,
            "stdout": "",
            "stderr": "Python не найден. Установите Python 3.8+ для установки VortexCode CLI, либо используйте встроенную Free API консоль.",
        }
    try:
        proc = subprocess.run(
            [py] + list(args),
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=hidden_creationflags(),
            startupinfo=hidden_startupinfo(),
        )
        return {
            "command": " ".join([py] + list(args)),
            "returncode": int(proc.returncode),
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
        }
    except Exception as exc:
        return {"command": " ".join([sys.executable] + list(args)), "returncode": -1, "stdout": "", "stderr": str(exc)}


def terminal_command(cli_args: Sequence[str]) -> Optional[List[str]]:
    """Best-effort external terminal invocation (fallback: embedded console)."""
    if is_windows():
        quoted = subprocess.list2cmdline(list(cli_args))
        if shutil.which("wt"):
            return ["wt", "cmd", "/k", quoted]
        return ["cmd", "/c", "start", "", "cmd", "/k", quoted]
    if is_macos():
        quoted = " ".join(shlex.quote(a) for a in cli_args)
        script = f'tell application "Terminal" to do script "{quoted}"'
        return ["osascript", "-e", script]
    terminals = [
        ("x-terminal-emulator", ["-e"]),
        ("gnome-terminal", ["--"]),
        ("konsole", ["-e"]),
        ("xfce4-terminal", ["-e"]),
        ("terminator", ["-x"]),
        ("alacritty", ["-e"]),
        ("kitty", []),
        ("xterm", ["-e"]),
    ]
    for name, flag in terminals:
        exe = shutil.which(name)
        if exe:
            return [exe] + flag + list(cli_args)
    return None


def python_supported_version() -> str:
    return f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"


def desktop_dir() -> Path:
    """Returns the user's Desktop directory on Windows/Linux/macOS (best effort)."""
    if is_windows():
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf)
            if buf.value and Path(buf.value).is_dir():
                return Path(buf.value)
        except Exception:
            pass
        candidate = Path(os.environ.get("USERPROFILE") or Path.home()) / "Desktop"
        return candidate if candidate.is_dir() else Path.home()
    # Linux: respect XDG user dirs (localized Desktop names).
    if is_linux():
        config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "user-dirs.dirs"
        try:
            if config.is_file():
                for line in config.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if line.strip().startswith("XDG_DESKTOP_DIR="):
                        raw = line.split("=", 1)[1].strip().strip('"')
                        raw = raw.replace("$HOME", str(Path.home()))
                        candidate = Path(raw)
                        if candidate.is_dir():
                            return candidate
        except Exception:
            pass
    for name in ("Desktop", "Рабочий стол", "Жұмыс үстелі"):
        candidate = Path.home() / name
        if candidate.is_dir():
            return candidate
    return Path.home()
