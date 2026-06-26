"""Convert JSON element/relationship data into c4-diagrams models and generate source code.

Uses the c4-diagrams built-in JSON converter for robust diagram generation.
"""

from __future__ import annotations

import json
from typing import Any

from c4.converters.json.converter import diagram_from_json

from blueprint.models import CreateDiagramInput

# Map our diagram_type values to c4-diagrams JSON schema type names
DIAGRAM_TYPE_MAP: dict[str, str] = {
    "context": "SystemContextDiagram",
    "container": "ContainerDiagram",
    "component": "ComponentDiagram",
    "deployment": "DeploymentDiagram",
    "dynamic": "DynamicDiagram",
}

# Context-level elements do NOT accept technology or tags in the JSON schema
CONTEXT_LEVEL_TYPES = {
    "Person", "PersonExt",
    "System", "SystemExt",
    "SystemDb", "SystemDbExt",
    "SystemQueue", "SystemQueueExt",
}


def _clean_element_for_schema(elem: dict[str, Any]) -> dict[str, Any]:
    """Remove fields that the c4-diagrams JSON schema doesn't accept for certain element types."""
    result = {
        "type": elem["type"],
        "alias": elem["alias"],
        "label": elem["label"],
    }

    # Description is accepted by all types
    if elem.get("description"):
        result["description"] = elem["description"]

    # Technology is only accepted by Container/Component-level elements
    if elem["type"] not in CONTEXT_LEVEL_TYPES and elem.get("technology"):
        result["technology"] = elem["technology"]

    return result


def _transform_to_c4_json(input_data: CreateDiagramInput) -> dict[str, Any]:
    """Transform our simplified input format to c4-diagrams JSON schema format.

    Our format uses flat element lists with boundary references.
    The library expects nested boundaries with elements inside them.
    """
    # Build element lookup for boundary nesting
    elements_by_alias: dict[str, dict[str, Any]] = {
        e.alias: _clean_element_for_schema(e.model_dump())
        for e in input_data.elements
    }

    # Determine which elements are inside boundaries
    boundary_member_aliases: set[str] = set()
    for boundary in input_data.boundaries:
        boundary_member_aliases.update(boundary.element_aliases)

    # Build the c4-diagrams JSON structure
    diagram_type = DIAGRAM_TYPE_MAP.get(input_data.diagram_type)
    if diagram_type is None:
        raise ValueError(f"Unknown diagram type: {input_data.diagram_type}")

    result: dict[str, Any] = {
        "type": diagram_type,
        "title": input_data.title,
    }

    # Free-standing elements (not in any boundary)
    free_elements = [
        elements_by_alias[e.alias]
        for e in input_data.elements
        if e.alias not in boundary_member_aliases
    ]
    if free_elements:
        result["elements"] = free_elements

    # Build boundaries with their nested elements
    if input_data.boundaries:
        c4_boundaries = []
        for boundary in input_data.boundaries:
            c4_boundary: dict[str, Any] = {
                "type": boundary.type,
                "alias": boundary.alias,
                "label": boundary.label,
            }

            # Nest elements inside the boundary
            nested_elements = []
            for alias in boundary.element_aliases:
                elem_data = elements_by_alias.get(alias)
                if elem_data is None:
                    raise ValueError(
                        f"Element '{alias}' referenced in boundary "
                        f"'{boundary.alias}' not found"
                    )
                nested_elements.append(elem_data)
            if nested_elements:
                c4_boundary["elements"] = nested_elements

            c4_boundaries.append(c4_boundary)

        result["boundaries"] = c4_boundaries

    # Transform relationships
    if input_data.relationships:
        c4_relationships = []
        for rel in input_data.relationships:
            c4_rel: dict[str, Any] = {
                "type": "REL",
                "from": rel.source,
                "to": rel.target,
                "label": rel.label,
            }
            if rel.technology:
                c4_rel["technology"] = rel.technology
            c4_relationships.append(c4_rel)

        result["relationships"] = c4_relationships

    return result


def build_diagram_source(input_data: CreateDiagramInput) -> str:
    """Build a C4 diagram from structured input and return source code.

    Transforms our simplified JSON format to the c4-diagrams JSON schema,
    then uses the library's built-in converter to generate the diagram.
    Returns Mermaid (default) or PlantUML source code.
    """
    c4_json = _transform_to_c4_json(input_data)

    # Use the library's JSON converter
    diagram, backend = diagram_from_json(json.dumps(c4_json))

    # Render in the requested format
    if input_data.output_format == "plantuml":
        return diagram.as_plantuml()
    else:
        return diagram.as_mermaid()
