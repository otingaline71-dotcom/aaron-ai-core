@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
title Aaron AI Core v6.0 - Multimodal Desktop Suite
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 goto :no_python

python -c "import customtkinter, PIL, requests, cryptography, fitz, docx, reportlab" >nul 2>nul
if errorlevel 1 goto :install_deps
goto :run_app

:install_deps
echo Installing dependencies...
python -m pip install -r requirements.txt

:run_app
echo Starting Aaron AI Core v6.0...
python aaron_ai_core.py
if errorlevel 1 goto :app_error
goto :eof

:no_python
echo [ERROR] Python 3 not found in PATH.
pause
goto :eof

:app_error
echo.
echo [ERROR] Application exited with an error.
pause
