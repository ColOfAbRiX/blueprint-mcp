@echo off
REM Setup script for Blueprint — installs uv if needed, then syncs dependencies.
REM Usage: scripts\setup.bat

setlocal

set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..

cd /d "%PROJECT_DIR%"

where uv >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ==> Installing uv ...
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
)

echo ==> Syncing dependencies ...
uv sync --all-extras

echo.
echo ==> Setup complete!
echo     Run tests:      uv run --extra dev pytest
echo     Start server:   uv run blueprint

endlocal
