"""create_c4_diagram MCP tool — builds C4 diagrams from structured JSON input."""

from __future__ import annotations

import json
import re

from mcp.server.fastmcp import Image as McpImage

from blueprint.builders.diagram import build_diagram_source
from blueprint.builders.structurizr import build_structurizr_source
from blueprint.models import CreateDiagramInput
from blueprint.renderers import RenderError, render_diagram_svg

# Field rules per element type — used for clear error messages
ELEMENT_FIELD_RULES: dict[str, dict] = {
    # Context level — NO technology field
    "Person":     {"required": ["alias", "label"], "optional": ["description"]},
    "PersonExt":  {"required": ["alias", "label"], "optional": ["description"]},
    "System":     {"required": ["alias", "label"], "optional": ["description"]},
    "SystemExt":  {"required": ["alias", "label"], "optional": ["description"]},
    "SystemDb":   {"required": ["alias", "label"], "optional": ["description"]},
    "SystemDbExt":{"required": ["alias", "label"], "optional": ["description"]},
    "SystemQueue":{"required": ["alias", "label"], "optional": ["description"]},
    # Container level — HAS technology field
    "Container":      {"required": ["alias", "label"], "optional": ["technology", "description"]},
    "ContainerExt":   {"required": ["alias", "label"], "optional": ["technology", "description"]},
    "ContainerDb":    {"required": ["alias", "label"], "optional": ["technology", "description"]},
    "ContainerDbExt": {"required": ["alias", "label"], "optional": ["technology", "description"]},
    "ContainerQueue": {"required": ["alias", "label"], "optional": ["technology", "description"]},
    # Component level — HAS technology field
    "Component":    {"required": ["alias", "label"], "optional": ["technology", "description"]},
    "ComponentExt": {"required": ["alias", "label"], "optional": ["technology", "description"]},
}

# Suggest alternatives when a field is not accepted
FIELD_SUGGESTIONS: dict[str, str] = {
    "technology": "Use 'System', 'Container', or 'Component' if you need to specify technology.",
    "tags": "Tags are not supported in the JSON schema. Use boundaries for grouping instead.",
}


def _translate_error(error_msg: str, elements: list[dict]) -> str:
    """Translate raw c4-diagrams validation errors into clear, actionable messages."""
    messages: list[str] = []

    # Parse "Extra inputs are not permitted" errors
    extra_field_match = re.search(
        r"elements\[(\d+)\]->(\w+Schema)->(\w+): Extra inputs are not permitted",
        error_msg,
    )
    if extra_field_match:
        idx = int(extra_field_match.group(1))
        field = extra_field_match.group(3)
        if idx < len(elements):
            elem = elements[idx]
            elem_type = elem.get("type", "Unknown")
            alias = elem.get("alias", f"index {idx}")
            rules = ELEMENT_FIELD_RULES.get(elem_type, {})
            accepted = rules.get("required", []) + rules.get("optional", [])
            suggestion = FIELD_SUGGESTIONS.get(field, "")

            msg = (
                f"Element '{alias}' (type: {elem_type}) does not accept the '{field}' field. "
                f"{elem_type} only accepts: {', '.join(accepted)}."
            )
            if suggestion:
                msg += f" {suggestion}"
            messages.append(msg)

    # Parse "Input should be" type mismatch errors (discriminator failures)
    type_mismatch = re.findall(
        r"elements\[(\d+)\]->(\w+Schema)->type: Input should be '(\w+)'",
        error_msg,
    )
    # These are usually secondary errors from the union validation — skip if we already have messages

    # Parse "Field required" errors
    required_match = re.search(
        r"elements\[(\d+)\]->(\w+): Field required",
        error_msg,
    )
    if required_match:
        idx = int(required_match.group(1))
        if idx < len(elements):
            elem = elements[idx]
            messages.append(
                f"Element at index {idx} is missing a required field. "
                f"Ensure each element has 'type', 'alias', and 'label'."
            )

    # Parse unknown element type errors
    type_error = re.search(
        r"elements\[(\d+)\]->type: Input should be",
        error_msg,
    )
    if type_error and not messages:
        idx = int(type_error.group(1))
        if idx < len(elements):
            elem = elements[idx]
            elem_type = elem.get("type", "Unknown")
            valid_types = list(ELEMENT_FIELD_RULES.keys())
            messages.append(
                f"Element at index {idx} has invalid type '{elem_type}'. "
                f"Valid types: {', '.join(valid_types)}"
            )

    # Parse relationship errors
    rel_error = re.search(r"'(\w+)' (?:was not found|not found)", error_msg)
    if rel_error and not messages:
        alias = rel_error.group(1)
        elem_aliases = [e.get("alias", "") for e in elements]
        close = [a for a in elem_aliases if alias.lower() in a.lower() or a.lower() in alias.lower()]
        hint = f" Did you mean '{close[0]}'?" if close else ""
        messages.append(
            f"Referenced element '{alias}' not found.{hint} "
            f"Available aliases: {', '.join(a for a in elem_aliases if a)}"
        )

    if messages:
        return " | ".join(messages)

    # Fallback: return cleaned-up original error
    return f"Diagram generation failed: {error_msg}"


def create_c4_diagram(**kwargs) -> str | list:
    """Create a C4 diagram from structured element and relationship data.

    Accepts a JSON object with diagram_type, title, elements, relationships,
    and boundaries. Returns the generated diagram source code (Mermaid or PlantUML).

    When ``render_image`` is True, also renders the diagram to an image via
    Kroki and returns both the source code and the image.

    This tool does NOT interpret natural language — the calling LLM is expected
    to extract C4 elements from conversation and pass them as structured data.
    """
    elements = kwargs.get("elements", [])

    try:
        input_data = CreateDiagramInput(**kwargs)
    except Exception as e:
        return json.dumps({"error": f"Invalid input: {e}"})

    try:
        source = build_diagram_source(input_data)
    except Exception as e:
        clear_error = _translate_error(str(e), elements)
        return json.dumps({"error": clear_error})

    # If image rendering was not requested, return source only
    if not input_data.render_image:
        return source

    # Render the diagram to SVG via Kroki using Structurizr DSL
    # (Structurizr produces the best C4 layouts)
    try:
        structurizr_source = build_structurizr_source(input_data)
        svg_bytes = render_diagram_svg(
            source=structurizr_source,
            output_format="structurizr",
        )
    except RenderError as e:
        # Return source code + error — never lose work
        return [
            source,
            f"[Rendering failed: {e}]",
        ]

    return [
        source,
        McpImage(data=svg_bytes, format="svg"),
    ]
