"""Blueprint — MCP server entry point.

Registers the three Blueprint tools:
  - create_c4_diagram: Build C4 diagrams from structured JSON
  - scan_codebase: Project structure overview
  - get_c4_reference: C4 model documentation
"""

from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

from blueprint.tools.create import create_c4_diagram
from blueprint.tools.reference import get_c4_reference
from blueprint.tools.scan import scan_codebase

# ---------------------------------------------------------------------------
# Server setup
# ---------------------------------------------------------------------------

server = FastMCP("Blueprint")


# ---------------------------------------------------------------------------
# Tool: create_c4_diagram
# ---------------------------------------------------------------------------


@server.tool()
def create_c4_diagram_tool(
    diagram_type: str,
    title: str,
    elements: list[dict],
    relationships: list[dict] | None = None,
    boundaries: list[dict] | None = None,
    output_format: str = "mermaid",
    render_image: bool = False,
    image_format: str = "svg",
) -> str | list:
    """Create a C4 architecture diagram from structured data.

    Generates diagram source code (Mermaid or PlantUML) from explicitly
    defined elements, relationships, and boundaries.

    Args:
        diagram_type: C4 diagram type: context, container, component, deployment, or dynamic
        title: Diagram title
        elements: List of C4 elements, each with: type, alias, label, description, technology
        relationships: List of relationships, each with: source, target, label, technology, direction
        boundaries: List of grouping boundaries, each with: type, alias, label, element_aliases
        output_format: Output format: mermaid (default) or plantuml
        render_image: If true, render the diagram to an image via Kroki and return it alongside the source code
        image_format: Image output format when render_image is true: svg (default) or png

    Returns:
        Diagram source code in the requested format. When render_image is true,
        returns both the source code and the rendered image.
    """
    result = create_c4_diagram(
        diagram_type=diagram_type,
        title=title,
        elements=elements,
        relationships=relationships or [],
        boundaries=boundaries or [],
        output_format=output_format,
        render_image=render_image,
        image_format=image_format,
    )
    return result


# ---------------------------------------------------------------------------
# Tool: scan_codebase
# ---------------------------------------------------------------------------


@server.tool()
def scan_codebase_tool(
    project_path: str,
    max_depth: int = 3,
) -> str:
    """Scan a project directory and return a structural overview.

    Returns information about the project including: detected language,
    framework, directory tree, dependencies, entry points, and config files.
    Does NOT interpret code — use this as a starting point for analysis,
    then read specific files to understand the architecture.

    Args:
        project_path: Absolute or relative path to the project root directory
        max_depth: Maximum directory depth to scan (default: 3)

    Returns:
        JSON object with project structure information.
    """
    return scan_codebase(project_path=project_path, max_depth=max_depth)


# ---------------------------------------------------------------------------
# Tool: get_c4_reference
# ---------------------------------------------------------------------------


@server.tool()
def get_c4_reference_tool(
    topic: str = "all",
) -> str:
    """Get C4 model reference documentation.

    Returns documentation about C4 element types, diagram types,
    and relationship conventions. Use this to understand what elements
    are available and how to structure create_c4_diagram inputs.

    Args:
        topic: Reference topic: elements, diagrams, relationships, or all

    Returns:
        Markdown documentation for the requested topic.
    """
    return get_c4_reference(topic=topic)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    """Run the Blueprint MCP server over stdio."""
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
