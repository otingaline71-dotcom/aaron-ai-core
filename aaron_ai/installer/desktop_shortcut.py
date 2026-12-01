# -*- coding: utf-8 -*-
"""
Модуль глубокой интеграции с Windows (Taskbar AppUserModelID, Desktop Shortcut, Start Menu Shortcut).

Поддерживает:
1. Явную регистрацию `AppUserModelID` через `ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID`,
   чтобы Windows отображала на нижней панели задач (Taskbar) фирменную иконку `logo.ico`, а не перо Python/Tkinter.
2. Создание ярлыков на Рабочем столе (Desktop), в меню «Пуск» (Start Menu) и регистрацию для Панели задач
   через `winshell` / `win32com.client` (`pywin32`) с резервным механизмом COM WScript.Shell.
"""

from __future__ import annotations

import ctypes
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
from typing import Dict, Optional

APP_USER_MODEL_ID = "AaronAI.Core.DesktopSuite.v6"
APP_DISPLAY_NAME = "Aaron AI Core"
APP_DESCRIPTION = "Aaron AI Core v6.1 — Production Multimodal Desktop AI Suite"

try:
    import winshell  # type: ignore
    WINSHELL_AVAILABLE = True
except ImportError:
    winshell = None  # type: ignore
    WINSHELL_AVAILABLE = False

try:
    import win32com.client  # type: ignore
    WIN32COM_AVAILABLE = True
except ImportError:
    win32com = None  # type: ignore
    WIN32COM_AVAILABLE = False


def set_windows_app_user_model_id(app_id: str = APP_USER_MODEL_ID) -> bool:
    """
    Устанавливает `AppUserModelID` текущего процесса до инициализации главного окна CustomTkinter.
    Гарантирует отображение собственной иконки приложения на нижней Панели задач Windows.
    """
    if platform.system().lower() != "windows":
        return False
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        return True
    except Exception:
        return False


def apply_window_taskbar_icon(window: object, icon_path: Path | str) -> bool:
    """Применяет `.ico` иконку к главному окну CustomTkinter и заголовку окна Windows."""
    ico = Path(icon_path)
    if not ico.is_file():
        return False
    try:
        # Вызываем и сразу, и с отложенным хуком 200 мс (CustomTkinter иногда перезаписывает иконку при старте)
        window.iconbitmap(default=str(ico))  # type: ignore[attr-defined]
        window.wm_iconbitmap(str(ico))       # type: ignore[attr-defined]
        if hasattr(window, "after"):
            window.after(200, lambda: window.iconbitmap(str(ico)))  # type: ignore[attr-defined]
        return True
    except Exception:
        return False


def _create_shortcut_file(
    shortcut_path: Path,
    target_path: str,
    arguments: str,
    working_dir: str,
    icon_path: str,
    description: str = APP_DESCRIPTION,
) -> bool:
    """Создаёт `.lnk` ярлык через `winshell`, `win32com.client` или встроенный COM-интерфейс Windows."""
    shortcut_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. Попытка через winshell
    if WINSHELL_AVAILABLE and winshell is not None:
        try:
            with winshell.shortcut(str(shortcut_path)) as link:
                link.path = target_path
                link.arguments = arguments
                link.working_directory = working_dir
                link.description = description
                if icon_path and os.path.isfile(icon_path):
                    link.icon_location = (icon_path, 0)
            return shortcut_path.is_file()
        except Exception:
            pass

    # 2. Попытка через pywin32 (win32com.client)
    if WIN32COM_AVAILABLE and win32com is not None:
        try:
            shell = win32com.client.Dispatch("WScript.Shell")
            shortcut = shell.CreateShortcut(str(shortcut_path))
            shortcut.TargetPath = target_path
            shortcut.Arguments = arguments
            shortcut.WorkingDirectory = working_dir
            shortcut.Description = description
            if icon_path and os.path.isfile(icon_path):
                shortcut.IconLocation = f"{icon_path},0"
            shortcut.save()
            return shortcut_path.is_file()
        except Exception:
            pass

    # 3. Нативный системный вызов COM WScript.Shell через PowerShell (без внешних зависимостей)
    try:
        ps_cmd = (
            f"$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{shortcut_path}'); "
            f"$s.TargetPath = '{target_path}'; "
            f"$s.Arguments = '{arguments}'; "
            f"$s.WorkingDirectory = '{working_dir}'; "
            f"$s.Description = '{description}'; "
        )
        if icon_path and os.path.isfile(icon_path):
            ps_cmd += f"$s.IconLocation = '{icon_path},0'; "
        ps_cmd += "$s.Save();"

        creation_flags = 0x08000000 if platform.system().lower() == "windows" else 0
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
            timeout=10,
        )
        return shortcut_path.is_file()
    except Exception:
        return False


def register_taskbar_app_id_in_registry(
    executable_path: str,
    icon_path: str,
    app_id: str = APP_USER_MODEL_ID,
) -> bool:
    """
    Прописывает AppUserModelID и иконку в пользовательской ветке реестра `HKCU\\Software\\Classes`,
    чтобы при закреплении на Панели задач Windows отображалось имя 'Aaron AI Core' и фирменная иконка.
    """
    if platform.system().lower() != "windows":
        return False
    try:
        import winreg
        key_path = rf"Software\Classes\AppUserModelId\{app_id}"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_DISPLAY_NAME)
            if icon_path and os.path.isfile(icon_path):
                winreg.SetValueEx(key, "IconUri", 0, winreg.REG_SZ, icon_path)
                winreg.SetValueEx(key, "IconBackgroundColor", 0, winreg.REG_SZ, "000B0F19")
        return True
    except Exception:
        return False


def create_all_windows_shortcuts(
    project_root: Optional[Path] = None,
    launcher_exe: Optional[Path] = None,
    script_path: Optional[Path] = None,
    icon_path: Optional[Path] = None,
) -> Dict[str, str]:
    """
    Создаёт полный комплект ярлыков Windows:
    1) Ярлык на Рабочем столе (`Desktop\\Aaron AI Core.lnk`)
    2) Ярлык в меню «Пуск» (`Start Menu\\Programs\\Aaron AI Core\\Aaron AI Core.lnk`)
    3) Регистрация AppUserModelID для нижней Панели задач (Taskbar)
    """
    if platform.system().lower() != "windows":
        return {"status": "skipped_non_windows"}

    root = project_root or Path(__file__).resolve().parent.parent.parent
    ico = icon_path or (root / "aaron_ai" / "assets" / "logo.ico")
    if not ico.is_file():
        ico = root / "logo.ico"
    if getattr(sys, "frozen", False):
        ico = Path(sys.executable)  # the exe already has the embedded icon

    # Если есть собранный лаунчер, наводим ярлыки на него, иначе на pythonw.exe + main.py
    if getattr(sys, "frozen", False):
        target = sys.executable
        args = ""
        work_dir = str(Path(sys.executable).parent)
        exe_candidate = Path(sys.executable)
    else:
        exe_candidate = launcher_exe or (root / "Aaron_AI_Launcher.exe")
    if exe_candidate.is_file():
        target = str(exe_candidate)
        args = ""
        work_dir = str(exe_candidate.parent)
    else:
        py_dir = Path(sys.executable).parent
        pyw = py_dir / "pythonw.exe"
        target = str(pyw if pyw.is_file() else Path(sys.executable))
        entry_script = script_path or (root / "aaron_ai" / "main.py")
        args = f'"{entry_script}"'
        work_dir = str(entry_script.parent)

    # 1. Рабочий стол (Desktop)
    if WINSHELL_AVAILABLE and winshell is not None:
        try:
            desktop_dir = Path(winshell.desktop())
        except Exception:
            desktop_dir = Path(os.path.expanduser("~/Desktop"))
    else:
        desktop_dir = Path(os.path.expanduser("~/Desktop"))

    desktop_lnk = desktop_dir / f"{APP_DISPLAY_NAME}.lnk"
    ok_desktop = _create_shortcut_file(
        shortcut_path=desktop_lnk,
        target_path=target,
        arguments=args,
        working_dir=work_dir,
        icon_path=str(ico),
    )

    # 2. Меню «Пуск» (Start Menu -> Programs -> Aaron AI Core)
    appdata = os.environ.get("APPDATA") or os.path.expanduser("~/AppData/Roaming")
    start_menu_dir = Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / APP_DISPLAY_NAME
    start_menu_lnk = start_menu_dir / f"{APP_DISPLAY_NAME}.lnk"
    ok_start_menu = _create_shortcut_file(
        shortcut_path=start_menu_lnk,
        target_path=target,
        arguments=args,
        working_dir=work_dir,
        icon_path=str(ico),
    )

    # 3. Панель задач (Taskbar AppUserModelID + Quick Launch)
    register_taskbar_app_id_in_registry(target, str(ico))

    return {
        "desktop_shortcut": str(desktop_lnk) if ok_desktop else "",
        "start_menu_shortcut": str(start_menu_lnk) if ok_start_menu else "",
        "icon_path": str(ico),
        "app_user_model_id": APP_USER_MODEL_ID,
    }


def create_linux_desktop_entry(
    project_root: Optional[Path] = None,
    icon_path: Optional[Path] = None,
    script_path: Optional[Path] = None,
) -> Dict[str, str]:
    """Creates a freedesktop .desktop launcher for Linux desktops."""
    if platform.system().lower() != "linux":
        return {"status": "skipped_non_linux"}
    root = project_root or Path(__file__).resolve().parent.parent.parent
    entry_script = script_path or (root / "aaron_ai" / "main.py")
    icon = icon_path or (root / "aaron_ai" / "assets" / "guide_mascot.png")
    if not Path(icon).is_file():
        icon = root / "aaron_ai" / "assets" / "logo.ico"
    apps_dir = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / "applications"
    apps_dir.mkdir(parents=True, exist_ok=True)
    desktop_file = apps_dir / "aaron-ai.desktop"
    if getattr(sys, "frozen", False):
        exec_cmd = f'"{sys.executable}"'
        working_dir = str(Path(sys.executable).parent)
        icon = "applications-development"
    else:
        exec_cmd = f'"{sys.executable}" "{entry_script}"'
        working_dir = str(root)
    content = "\n".join([
        "[Desktop Entry]",
        "Type=Application",
        "Version=1.0",
        f"Name={APP_DISPLAY_NAME}",
        "Comment=Free multimodal AI desktop suite with the VortexCode free LLM pool",
        f"Exec={exec_cmd}",
        f"Path={working_dir}",
        f"Icon={icon}",
        "Terminal=false",
        "Categories=Development;Utility;Education;",
        "StartupNotify=true",
        "Actions=Tools;GitHub;",
        "",
        "[Desktop Action Tools]",
        "Name=Tools Center",
        f"Exec={exec_cmd} --tools",
        "",
        "[Desktop Action GitHub]",
        "Name=VortexCode on GitHub",
        "Exec=xdg-open " + GITHUB_REPO_URL,
        "",
    ])
    try:
        desktop_file.write_text(content, encoding="utf-8")
        desktop_file.chmod(0o755)
        try:
            subprocess.run(["update-desktop-database", str(apps_dir)], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        except Exception:
            pass
        return {"status": "ok", "desktop_entry": str(desktop_file)}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def create_macos_launcher(
    project_root: Optional[Path] = None,
    icon_path: Optional[Path] = None,
) -> Dict[str, str]:
    """Creates a double-clickable .command launcher on the macOS Desktop."""
    if platform.system().lower() != "darwin":
        return {"status": "skipped_non_macos"}
    root = project_root or Path(__file__).resolve().parent.parent.parent
    script_path = Path(os.path.expanduser("~/Desktop")) / "Aaron AI Core.command"
    try:
        if getattr(sys, "frozen", False):
            body = "#!/bin/sh\nexec " + shlex.quote(sys.executable) + "\n"
        else:
            body = "#!/bin/sh\ncd " + shlex.quote(str(root)) + "\nexec " + shlex.quote(sys.executable) + " -m aaron_ai.main\n"
        script_path.write_text(body, encoding="utf-8")
        script_path.chmod(0o755)
        return {"status": "ok", "launcher": str(script_path)}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def create_all_shortcuts(
    project_root: Optional[Path] = None,
    icon_path: Optional[Path] = None,
    script_path: Optional[Path] = None,
) -> Dict[str, str]:
    """Routes shortcut creation to the current OS (Win7+ / Linux / macOS)."""
    system = platform.system().lower()
    if system == "windows":
        return create_all_windows_shortcuts(project_root=project_root, icon_path=icon_path, script_path=script_path)
    if system == "darwin":
        return create_macos_launcher(project_root=project_root, icon_path=icon_path)
    return create_linux_desktop_entry(project_root=project_root, icon_path=icon_path, script_path=script_path)


def apply_window_icon_cross_platform(window: object, icon_path: Path | str) -> bool:
    """Applies the best icon for the current OS without raising."""
    ico = Path(icon_path)
    if platform.system().lower() == "windows":
        return apply_window_taskbar_icon(window, ico)
    png_candidates = [ico.with_suffix(".png"), ico.parent / "guide_mascot.png"]
    for png in png_candidates:
        if not png.is_file():
            continue
        try:
            import tkinter as tk  # type: ignore
            image = tk.PhotoImage(file=str(png))
            window.iconphoto(True, image)  # type: ignore[attr-defined]
            setattr(window, "_aaron_icon_ref", image)
            return True
        except Exception:
            continue
    return False


# Re-export the GitHub URL for launchers without importing the compat layer.
from aaron_ai.platform_compat import GITHUB_REPO_URL  # noqa: E402


if __name__ == "__main__":
    set_windows_app_user_model_id()
    result = create_all_shortcuts()
    print("Созданы ярлыки:", result)
