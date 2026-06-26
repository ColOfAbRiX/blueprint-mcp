"""create_c4_diagram MCP tool — builds C4 diagrams from structured JSON input."""

from __future__ import annotations

import json

from blueprint.builders.diagram import build_diagram_source
from blueprint.models import CreateDiagramInput


def create_c4_diagram(**kwargs) -> str:
    """Create a C4 diagram from structured element and relationship data.

    Accepts a JSON object with diagram_type, title, elements, relationships,
    and boundaries. Returns the generated diagram source code (Mermaid or PlantUML).

    This tool does NOT interpret natural language — the calling LLM is expected
    to extract C4 elements from conversation and pass them as structured data.
    """
    try:
        input_data = CreateDiagramInput(**kwargs)
    except Exception as e:
        return json.dumps({"error": f"Invalid input: {e}"})

    try:
        source = build_diagram_source(input_data)
        return source
    except Exception as e:
        return json.dumps({"error": f"Failed to build diagram: {e}"})
