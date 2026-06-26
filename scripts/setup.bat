@echo off
REM Create and initialize the Python virtual environment for Blueprint.
REM Usage: scripts\setup.bat

setlocal

set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..
set VENV_DIR=%PROJECT_DIR%\.venv

cd /d "%PROJECT_DIR%"

echo ==> Creating virtual environment in %VENV_DIR% ...
python -m venv "%VENV_DIR%"

echo ==> Activating virtual environment ...
call "%VENV_DIR%\Scripts\activate.bat"

echo ==> Upgrading pip ...
python -m pip install --upgrade pip

echo ==> Installing project in editable mode with dev dependencies ...
pip install -e ".[dev]"

echo.
echo ==> Setup complete!
echo     Activate with:  .venv\Scripts\activate
echo     Run tests:      pytest
echo     Start server:   python -m blueprint.server

endlocal
