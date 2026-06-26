"""Shared test fixtures for Blueprint tests."""

import json
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def context_diagram_data() -> dict:
    """Load the context diagram fixture."""
    return json.loads((FIXTURES_DIR / "context_diagram.json").read_text())


@pytest.fixture
def container_diagram_data() -> dict:
    """Load the container diagram fixture."""
    return json.loads((FIXTURES_DIR / "container_diagram.json").read_text())


@pytest.fixture
def sample_project(tmp_path: Path) -> Path:
    """Create a minimal sample Python project for scan tests."""
    # pyproject.toml
    (tmp_path / "pyproject.toml").write_text(
        """
[project]
name = "sample-app"
dependencies = ["fastapi", "sqlalchemy", "pydantic"]
""",
        encoding="utf-8",
    )

    # src structure
    src = tmp_path / "src"
    src.mkdir()
    (src / "__init__.py").write_text("")
    (src / "main.py").write_text(
        'if __name__ == "__main__":\n    print("hello")\n',
        encoding="utf-8",
    )
    api = src / "api"
    api.mkdir()
    (api / "__init__.py").write_text("")
    (api / "routes.py").write_text(
        "from fastapi import APIRouter\n\nrouter = APIRouter()\n",
        encoding="utf-8",
    )

    # README
    (tmp_path / "README.md").write_text(
        "# Sample App\n\nA sample FastAPI application.\n",
        encoding="utf-8",
    )

    return tmp_path
