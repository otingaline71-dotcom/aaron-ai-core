# -*- coding: utf-8 -*-
"""Cross-platform OS/kernel detection used by the adaptive installer.

Supports the full list requested for home PCs:
- Windows 7, 8, 8.1, 10, 11 (and Server builds where detectable)
- Linux with kernel 5.x and newer (older kernels are reported as legacy)
- macOS 10.13+ (older versions are reported as best-effort)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import importlib.util
import os
import platform
import shutil
import sys
from typing import Dict, List


def _has_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def _which(name: str) -> str:
    try:
        return shutil.which(name) or ""
    except Exception:
        return ""


@dataclass
class SystemProfile:
    os_name: str
    os_family: str  # windows | linux | macos
    release: str
    version: str
    arch: str
    machine: str
    is_64bit: bool
    python_version: str
    python_tuple: List[int]
    shell: str
    package_manager: str
    has_git: bool
    has_curl: bool
    has_pip: bool
    has_venv: bool
    has_tar: bool
    terminal: str
    supported: bool
    notes: List[str] = field(default_factory=list)
    windows_build: int = 0
    windows_major: int = 0
    windows_minor: int = 0
    linux_kernel_major: int = 0
    linux_kernel_minor: int = 0
    macos_version: str = ""
    distro: str = ""

    def to_dict(self) -> Dict:
        return asdict(self)

    def pretty(self) -> str:
        if self.distro:
            base = self.distro
            if self.release and self.release.lower() not in self.distro.lower():
                base = f"{self.distro} ({self.release})"
        else:
            release = (self.release or "").strip()
            if release.lower().startswith((self.os_name or "").lower()):
                release = release[len(self.os_name):].strip()
            base = f"{self.os_name} {release}".strip()
        parts = [
            base,
            f"arch={self.machine}",
            f"Python {self.python_version}",
            f"shell={self.shell}",
        ]
        if self.package_manager:
            parts.append(f"pkg={self.package_manager}")
        if self.notes:
            parts.append("; ".join(self.notes))
        return " | ".join(parts)


def _detect_windows() -> Dict[str, object]:
    release = platform.release() or "Windows"
    version = platform.version() or ""
    build = 0
    major = 0
    minor = 0
    try:
        wv = sys.getwindowsversion()  # type: ignore[attr-defined]
        major, minor, build = int(wv.major), int(wv.minor), int(wv.build)
    except Exception:
        pass
    if build >= 22000:
        friendly = "Windows 11"
    elif build >= 10240:
        friendly = "Windows 10"
    elif build == 9600:
        friendly = "Windows 8.1"
    elif build in (9200,):
        friendly = "Windows 8"
    elif build in (7600, 7601):
        friendly = "Windows 7"
    else:
        friendly = release or "Windows"
    notes: List[str] = []
    supported = build == 0 or build >= 7600
    if friendly == "Windows 7":
        notes.append("Windows 7: используется Python 3.8 и portable/ZIP-установка без git")
    if build and build < 7600:
        notes.append("Версия старше Windows 7 не поддерживается")
    return {
        "friendly": friendly,
        "version": version,
        "build": build,
        "major": major,
        "minor": minor,
        "notes": notes,
        "supported": supported,
        "windows_release": build if build else release,
    }


def _detect_linux() -> Dict[str, object]:
    release = platform.release() or ""
    major = minor = 0
    try:
        parts = release.split("-")[0].split(".")
        major = int(parts[0]) if parts else 0
        minor = int(parts[1]) if len(parts) > 1 else 0
    except Exception:
        pass
    notes: List[str] = []
    supported = major == 0 or major >= 5
    if major and major < 5:
        notes.append("Ядро старше 5.x: включаем совместимый режим сборки без новых syscall")
    distro = ""
    try:
        if hasattr(platform, "freedesktop_os_release"):
            distro = platform.freedesktop_os_release().get("PRETTY_NAME", "")  # type: ignore[attr-defined]
    except Exception:
        distro = ""
    return {
        "friendly": distro or "Linux",
        "version": release,
        "kernel_major": major,
        "kernel_minor": minor,
        "notes": notes,
        "supported": supported,
    }


def _detect_macos() -> Dict[str, object]:
    mac_ver = ""
    try:
        mac_ver = platform.mac_ver()[0] or ""
    except Exception:
        pass
    release = platform.release() or ""
    major = 0
    try:
        major = int(mac_ver.split(".")[0]) if mac_ver else 0
    except Exception:
        pass
    notes: List[str] = []
    supported = major == 0 or major >= 10
    if major == 10:
        try:
            supported = int(mac_ver.split(".")[-1]) >= 13
        except Exception:
            supported = True
    if not supported:
        notes.append("macOS старше 10.13: возможен только облачный режим API")
    return {
        "friendly": f"macOS {mac_ver}".strip(),
        "version": mac_ver or release,
        "macos_version": mac_ver,
        "notes": notes,
        "supported": supported,
    }


def detect_package_manager(family: str) -> str:
    if family == "linux":
        for name in ("apt-get", "dnf", "pacman", "zypper", "apk"):
            if _which(name):
                return name
        return ""
    if family == "macos":
        for name in ("brew", "port"):
            if _which(name):
                return name
        return ""
    if family == "windows":
        for name in ("winget", "choco", "scoop"):
            if _which(name):
                return name
        return ""
    return ""


def detect_shell(family: str) -> str:
    if family == "windows":
        return "powershell" if _which("powershell") or _which("pwsh") else "cmd"
    if family == "macos":
        return os.environ.get("SHELL", "/bin/zsh").split("/")[-1] or "zsh"
    return os.environ.get("SHELL", "/bin/bash").split("/")[-1] or "bash"


def detect_system() -> SystemProfile:
    family = "linux"
    system = platform.system().lower()
    if system == "windows":
        family = "windows"
    elif system == "darwin":
        family = "macos"

    os_name = "Linux"
    release = platform.release()
    version = platform.version()
    windows_build = 0
    windows_major = 0
    windows_minor = 0
    kernel_major = 0
    kernel_minor = 0
    macos_version = ""
    distro = ""
    notes: List[str] = []
    supported = True

    if family == "windows":
        info = _detect_windows()
        os_name = "Windows"
        release = str(info["friendly"])
        version = str(info["version"])
        windows_build = int(info["build"])  # type: ignore[arg-type]
        windows_major = int(info["major"])  # type: ignore[arg-type]
        windows_minor = int(info["minor"])  # type: ignore[arg-type]
        notes = list(info["notes"])  # type: ignore[arg-type]
        supported = bool(info["supported"])
    elif family == "macos":
        info = _detect_macos()
        os_name = "macOS"
        release = str(info["friendly"]).replace("macOS ", "") or platform.release()
        version = str(info["version"])
        macos_version = str(info.get("macos_version", ""))
        notes = list(info["notes"])  # type: ignore[arg-type]
        supported = bool(info["supported"])
    else:
        info = _detect_linux()
        os_name = "Linux"
        release = platform.release()
        version = str(info["version"])
        kernel_major = int(info["kernel_major"])  # type: ignore[arg-type]
        kernel_minor = int(info["kernel_minor"])  # type: ignore[arg-type]
        distro = str(info.get("friendly") or "")
        notes = list(info["notes"])  # type: ignore[arg-type]
        supported = bool(info["supported"])

    terminal = ""
    if family == "windows":
        for name in ("wt", "cmd", "powershell"):
            if _which(name):
                terminal = name
                break
    else:
        for name in ("x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "xterm", "Terminal"):
            if _which(name):
                terminal = name
                break
        if not terminal and family == "macos":
            terminal = "Terminal"

    pyver = list(sys.version_info[:3])
    return SystemProfile(
        os_name=os_name,
        os_family=family,
        release=release,
        version=version,
        arch=platform.architecture()[0] if hasattr(platform, "architecture") else "",
        machine=platform.machine() or "",
        is_64bit=sys.maxsize > 2**32,
        python_version=platform.python_version(),
        python_tuple=pyver,
        shell=detect_shell(family),
        package_manager=detect_package_manager(family),
        has_git=bool(_which("git")),
        has_curl=bool(_which("curl")),
        has_pip=_has_module("pip"),
        has_venv=_has_module("venv"),
        has_tar=bool(_which("tar")),
        terminal=terminal,
        supported=supported,
        notes=notes,
        windows_build=windows_build,
        windows_major=windows_major,
        windows_minor=windows_minor,
        linux_kernel_major=kernel_major,
        linux_kernel_minor=kernel_minor,
        macos_version=macos_version,
        distro=distro,
    )


def profile_from_choice(family: str, version_label: str = "") -> SystemProfile:
    """Builds a profile when a user manually overrides the detected OS in the UI."""
    real = detect_system()
    family = (family or real.os_family).lower()
    label = (version_label or "").lower()
    if family == real.os_family and (not version_label or version_label.lower() == real.release.lower()):
        return real

    notes: List[str] = []
    release = version_label or ""
    macos_version = ""
    kernel_major = kernel_minor = 0
    windows_build = windows_major = windows_minor = 0
    supported = True
    if family == "windows":
        os_name = "Windows"
        mapping = {"windows 7": 7601, "windows 8": 9200, "windows 8.1": 9600, "windows 10": 10240, "windows 11": 22000}
        windows_build = mapping.get(label, 10240)
        release = version_label or "Windows"
        if windows_build < 7600:
            supported = False
            notes.append("Версия Windows старше 7 не поддерживается")
        elif windows_build < 10240:
            notes.append("Win7/8: portable ZIP-режим, Python 3.8")
    elif family == "macos":
        os_name = "macOS"
        macos_version = version_label
        release = version_label or "macOS"
    else:
        os_name = "Linux"
        release = version_label or "Linux"
        try:
            kernel_major = int(label.replace("linux", "").replace("kernel", "").strip().split(".")[0])
        except Exception:
            kernel_major = 5
        if kernel_major and kernel_major < 5:
            notes.append("Ядро < 5.x: совместимый режим")

    label = version_label
    if label.lower().startswith(os_name.lower()):
        label = label[len(os_name):].strip()
    notes.insert(0, f"Ручной выбор ОС: {os_name} {label}".strip())
    return SystemProfile(
        os_name=os_name,
        os_family=family,
        release=release,
        version=version_label,
        arch=real.arch,
        machine=real.machine,
        is_64bit=real.is_64bit,
        python_version=real.python_version,
        python_tuple=real.python_tuple,
        shell=detect_shell(family),
        package_manager=detect_package_manager(family),
        has_git=real.has_git,
        has_curl=real.has_curl,
        has_pip=real.has_pip,
        has_venv=real.has_venv,
        has_tar=real.has_tar,
        terminal=real.terminal,
        supported=supported,
        notes=notes,
        windows_build=windows_build,
        windows_major=windows_major,
        windows_minor=windows_minor,
        linux_kernel_major=kernel_major,
        linux_kernel_minor=kernel_minor,
        macos_version=macos_version,
    )
