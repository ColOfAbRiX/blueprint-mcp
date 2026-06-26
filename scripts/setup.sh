#!/usr/bin/env bash
# Create and initialize the Python virtual environment for Blueprint.
# Usage: ./scripts/setup.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_DIR/.venv"

cd "$PROJECT_DIR"

echo "==> Creating virtual environment in $VENV_DIR ..."
python -m venv "$VENV_DIR"

echo "==> Activating virtual environment ..."
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "==> Upgrading pip ..."
pip install --upgrade pip

echo "==> Installing project in editable mode with dev dependencies ..."
pip install -e ".[dev]"

echo ""
echo "==> Setup complete!"
echo "    Activate with:  source .venv/bin/activate"
echo "    Run tests:      pytest"
echo "    Start server:   python -m blueprint.server"
