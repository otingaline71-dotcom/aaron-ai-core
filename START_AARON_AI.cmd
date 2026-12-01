@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  set "PY=python"
  where python >nul 2>nul || set "PY=py"
  %PY% install.py
  if errorlevel 1 (
    echo.
    echo [!] Installation failed. Install Python 3.8+ from python.org and retry.
    pause
    exit /b 1
  )
)
".venv\Scripts\python.exe" -m aaron_ai.main %*
endlocal
