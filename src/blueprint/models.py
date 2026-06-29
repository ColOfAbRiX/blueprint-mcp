"""Pydantic models for Blueprint MCP tool I/O schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Element types
# ---------------------------------------------------------------------------

ElementType = Literal[
    # Context level
    "Person",
    "PersonExt",
    "System",
    "SystemExt",
    "SystemDb",
    "SystemDbExt",
    "SystemQueue",
    "SystemQueueExt",
    # Container level
    "Container",
    "ContainerExt",
    "ContainerDb",
    "ContainerDbExt",
    "ContainerQueue",
    "ContainerQueueExt",
    # Component level
    "Component",
    "ComponentExt",
    # Deployment
    "DeploymentNode",
    "ContainerInstance",
]

BoundaryType = Literal[
    "EnterpriseBoundary",
    "SystemBoundary",
    "ContainerBoundary",
]

DiagramType = Literal[
    "context",
    "container",
    "component",
    "deployment",
    "dynamic",
]

OutputFormat = Literal["mermaid", "plantuml"]

Direction = Literal["right", "left", "up", "down"]


# ---------------------------------------------------------------------------
# Input models
# ---------------------------------------------------------------------------


class Element(BaseModel):
    """A C4 model element (person, system, container, component, etc.)."""

    type: ElementType
    alias: str = Field(description="Unique identifier for this element")
    label: str = Field(description="Display name")
    description: str = Field(default="", description="Optional description")
    technology: str = Field(default="", description="Optional technology stack")
    tags: str = Field(default="", description="Optional styling tags")


class Relationship(BaseModel):
    """A relationship between two C4 elements."""

    source: str = Field(description="Alias of the source element")
    target: str = Field(description="Alias of the target element")
    label: str = Field(default="", description="Relationship label")
    technology: str = Field(default="", description="Optional protocol/technology")
    direction: Direction | None = Field(
        default=None, description="Optional layout direction hint"
    )


class Boundary(BaseModel):
    """A grouping boundary (Enterprise, System, or Container)."""

    type: BoundaryType
    alias: str = Field(description="Unique identifier for this boundary")
    label: str = Field(description="Display name")
    element_aliases: list[str] = Field(
        default_factory=list,
        description="Aliases of elements contained within this boundary",
    )


class CreateDiagramInput(BaseModel):
    """Input schema for the create_c4_diagram tool."""

    diagram_type: DiagramType = Field(description="C4 diagram type to generate")
    title: str = Field(description="Diagram title")
    elements: list[Element] = Field(description="C4 model elements")
    relationships: list[Relationship] = Field(
        default_factory=list, description="Relationships between elements"
    )
    boundaries: list[Boundary] = Field(
        default_factory=list, description="Grouping boundaries"
    )
    output_format: OutputFormat = Field(
        default="mermaid", description="Output format: mermaid (default) or plantuml"
    )
    render_image: bool = Field(
        default=False,
        description="If true, render the diagram to an image via Kroki and return it alongside the source code",
    )
    image_format: Literal["svg", "png"] = Field(
        default="svg",
        description="Image output format when render_image is true: svg (default) or png",
    )


class ScanCodebaseInput(BaseModel):
    """Input schema for the scan_codebase tool."""

    project_path: str = Field(description="Path to the project root directory")
    max_depth: int = Field(
        default=3, description="Maximum directory depth to scan (default: 3)"
    )


class GetReferenceInput(BaseModel):
    """Input schema for the get_c4_reference tool."""

    topic: Literal["elements", "diagrams", "relationships", "all"] = Field(
        default="all", description="Reference topic to return"
    )


# ---------------------------------------------------------------------------
# Output models
# ---------------------------------------------------------------------------


class CreateDiagramOutput(BaseModel):
    """Output from the create_c4_diagram tool."""

    diagram_source: str = Field(description="Generated diagram source code")
    output_format: OutputFormat = Field(description="Format of the output")
    diagram_type: DiagramType = Field(description="C4 diagram type")


class ScanCodebaseOutput(BaseModel):
    """Output from the scan_codebase tool."""

    project_name: str
    detected_language: str
    detected_framework: str
    directory_tree: str
    dependencies: dict
    entry_points: list[str]
    config_files: list[str]
    readme_summary: str
