@echo off
chcp 65001 >nul
echo ============================================================
echo   Aaron AI Core v6.0 — Установка Python и всех библиотек
echo ============================================================

where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [1/3] Python 3 не найден в PATH. Проверяем Winget...
    where winget >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        echo Установка Python 3.11 через официальный менеджер пакетов Windows (winget)...
        winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
    ) else (
        echo Скачивание официального установщика Python 3.11 с python.org...
        powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile '$env:TEMP\python_setup.exe'; Start-Process -FilePath '$env:TEMP\python_setup.exe' -ArgumentList 'InstallAllUsers=0 PrependPath=1 Include_pip=1 Include_tcltk=1' -Wait"
    )
) else (
    echo [1/3] Python 3 уже установлен на этом ПК.
)

echo [2/3] Обновление менеджера пакетов pip...
python -m pip install --upgrade pip setuptools wheel

echo [3/3] Установка всех библиотек для Aaron AI Core v6.0...
python -m pip install --upgrade customtkinter pillow requests cryptography python-docx pymupdf reportlab

echo ============================================================
echo   ГОТОВО! Все библиотеки успешно установлены.
echo ============================================================
