@echo off
setlocal
cd /d "%~dp0"

echo ======================================================================
echo   Aaron AI Core v6.1 - Windows EXE builder
echo   Run this file on Windows. PyInstaller cannot cross-compile.
echo ======================================================================

set "PY=python"
where py >nul 2>nul && set "PY=py -3"
if not exist ".build-venv\Scripts\python.exe" (
  %PY% -m venv .build-venv
  if errorlevel 1 (
    echo [!] Python 3.8+ is required: https://www.python.org/downloads/
    pause
    exit /b 1
  )
)

".build-venv\Scripts\python.exe" -m pip install --disable-pip-version-check --upgrade pip
".build-venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
set "PIS=pyinstaller"
for /f "tokens=2 delims= " %%v in ('".build-venv\Scripts\python.exe" -c "import sys; print(sys.version_info.major, sys.version_info.minor)"') do set "PYMINOR=%%v"
if %PYMINOR% LSS 9 set "PIS=pyinstaller<6"
".build-venv\Scripts\python.exe" -m pip install --disable-pip-version-check "%PIS%"
if errorlevel 1 (
  echo [!] PyInstaller install failed.
  pause
  exit /b 1
)

".build-venv\Scripts\python.exe" native\build_native.py
".build-venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --distpath dist --workpath build\pyinstaller aaron_ai\installer\aaron_ai.spec
if errorlevel 1 (
  echo [!] Build failed.
  pause
  exit /b 1
)

echo.
echo ======================================================================
echo   Ready: dist\AaronAICore.exe
echo ======================================================================
pause
endlocal
