# -*- mode: python ; coding: utf-8 -*-
"""
Спецификация PyInstaller для сборки десктопного продукта Aaron AI Core v6.1.
Режим `--noconsole` (windowed), автоматическое включение `assets/`, `customtkinter` и иконки `.ico`.
"""

from pathlib import Path
import platform
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None
PROJECT_ROOT = Path(SPECPATH).resolve()
if PROJECT_ROOT.name == "installer":
    PROJECT_ROOT = PROJECT_ROOT.parent.parent

datas = []
datas += collect_data_files("customtkinter")

for asset_rel in (
    "logo.ico",
    "guide_mascot.png",
    "aaron_ai/assets/logo.ico",
    "aaron_ai/assets/guide_mascot.png",
    "aaron_ai/assets/styles.json",
):
    asset_path = PROJECT_ROOT / asset_rel
    if asset_path.exists():
        target_dir = "." if "/" not in asset_rel else str(Path(asset_rel).parent)
        datas.append((str(asset_path), target_dir))

native_lib_dir = PROJECT_ROOT / "aaron_ai" / "native" / "lib"
if native_lib_dir.is_dir():
    datas.append((str(native_lib_dir), "aaron_ai/native/lib"))

colab_dir = PROJECT_ROOT / "colab"
if colab_dir.is_dir():
    datas.append((str(colab_dir), "colab"))

hiddenimports = [
    "customtkinter",
    "PIL",
    "PIL._tkinter_finder",
    "cryptography",
    "cryptography.fernet",
    "google_auth_oauthlib",
    "google_auth_oauthlib.flow",
    "requests",
    "sqlite3",
    "docx",
    "openpyxl",
    "xlrd",
    "fitz",
    "reportlab",
]
hiddenimports += collect_submodules("aaron_ai")

icon_file = PROJECT_ROOT / "logo.ico"
icon_arg = str(icon_file) if icon_file.exists() and platform.system().lower() == "windows" else None

a = Analysis(
    [str(PROJECT_ROOT / "aaron_ai" / "main.py")],
    pathex=[str(PROJECT_ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "scipy", "pytest"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="AaronAICore",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Без консольного окна (--noconsole)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_arg,
)

if platform.system().lower() == "darwin":
    app = BUNDLE(
        exe,
        name="Aaron AI Core.app",
        icon=None,
        bundle_identifier="ai.aaron.core.free",
        info_plist={
            "CFBundleDisplayName": "Aaron AI Core",
            "CFBundleShortVersionString": "6.1.0",
            "NSHighResolutionCapable": True,
        },
    )
