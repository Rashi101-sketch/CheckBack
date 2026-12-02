@echo off
setlocal
cd /d "%~dp0backend"
set "CHECKBACK_PYTHON=%~dp0backend\.venv\Scripts\python.exe"
if not exist "%CHECKBACK_PYTHON%" set "CHECKBACK_PYTHON=python"
set "TELSTRA_MODE=mock"
set "CHECKBACK_FLEET="
set "CHECKBACK_DB=%TEMP%\checkback-8000.db"
echo CheckBack local demo
echo.
"%CHECKBACK_PYTHON%" "%~dp0backend\scripts\run_local.py" --port 8000
if errorlevel 1 (
  echo.
  echo CheckBack could not start. The error and log path are shown above.
)
echo.
pause
endlocal
