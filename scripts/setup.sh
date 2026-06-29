#!/usr/bin/env bash
# Setup script for Blueprint — installs uv if needed, then syncs dependencies.
# Usage: ./scripts/setup.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

if ! command -v uv &>/dev/null; then
    echo "==> Installing uv ..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

echo "==> Syncing dependencies ..."
uv sync --all-extras

echo ""
echo "==> Setup complete!"
echo "    Run tests:      uv run --extra dev pytest"
echo "    Start server:   uv run blueprint"
