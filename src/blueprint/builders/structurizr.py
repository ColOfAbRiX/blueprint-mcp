"""Convert CreateDiagramInput into Structurizr DSL source code.

Structurizr DSL is the native format for C4 model diagrams, created by
Simon Brown (the C4 model author). It produces the cleanest layouts and
is rendered via Kroki for SVG output.
"""

from __future__ import annotations

from blueprint.models import CreateDiagramInput, Element, Relationship, Boundary


# ---------------------------------------------------------------------------
# Element type → Structurizr DSL keyword
# ---------------------------------------------------------------------------

_PERSON_TYPES = {"Person", "PersonExt"}
_SYSTEM_TYPES = {"System", "SystemExt", "SystemDb", "SystemDbExt", "SystemQueue", "SystemQueueExt"}
_CONTAINER_TYPES = {"Container", "ContainerExt", "ContainerDb", "ContainerDbExt", "ContainerQueue", "ContainerQueueExt"}
_COMPONENT_TYPES = {"Component", "ComponentExt"}

_EXTERNAL_SUFFIXES = {"PersonExt", "SystemExt", "SystemDbExt", "SystemQueueExt",
                       "ContainerExt", "ContainerDbExt", "ContainerQueueExt",
                       "ComponentExt"}

_DATABASE_TYPES = {"SystemDb", "SystemDbExt", "ContainerDb", "ContainerDbExt"}
_QUEUE_TYPES = {"SystemQueue", "SystemQueueExt", "ContainerQueue", "ContainerQueueExt"}


def _escape(s: str) -> str:
    """Escape a string for Structurizr DSL (double quotes)."""
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _element_to_dsl(elem: Element, indent: str = "        ") -> str:
    """Convert a single Element to a Structurizr DSL declaration."""
    alias = elem.alias
    label = _escape(elem.label)
    desc = _escape(elem.description)
    tech = _escape(elem.technology)
    is_ext = elem.type in _EXTERNAL_SUFFIXES
    is_db = elem.type in _DATABASE_TYPES
    is_queue = elem.type in _QUEUE_TYPES
    ext_tag = " external" if is_ext else ""
    tag = "Database" if is_db else ("Queue" if is_queue else "")

    if elem.type in _PERSON_TYPES:
        if desc:
            return f'{indent}{alias} = person "{label}" "{desc}"{ext_tag}'
        return f'{indent}{alias} = person "{label}"{ext_tag}'

    if elem.type in _SYSTEM_TYPES:
        parts = [f'"{label}"']
        if desc:
            parts.append(f'"{desc}"')
        if tag and not is_ext:
            parts.append(f'"{tag}"')
        return f'{indent}{alias} = softwareSystem {" ".join(parts)}{ext_tag}'

    if elem.type in _CONTAINER_TYPES:
        parts = [f'"{label}"']
        if desc:
            parts.append(f'"{desc}"')
        if tech and not is_ext:
            parts.append(f'"{tech}"')
        elif tag and not is_ext:
            parts.append(f'""')
        if tag and not is_ext:
            parts.append(f'"{tag}"')
        return f'{indent}{alias} = container {" ".join(parts)}{ext_tag}'

    if elem.type in _COMPONENT_TYPES:
        parts = [f'"{label}"']
        if desc:
            parts.append(f'"{desc}"')
        if tech and not is_ext:
            parts.append(f'"{tech}"')
        return f'{indent}{alias} = component {" ".join(parts)}{ext_tag}'

    if elem.type == "DeploymentNode":
        if tech:
            return f'{indent}{alias} = deploymentNode "{label}" "{desc}" "{tech}"'
        return f'{indent}{alias} = deploymentNode "{label}" "{desc}"'

    if elem.type == "ContainerInstance":
        return f'{indent}containerInstance {alias}'

    return f'{indent}{alias} = softwareSystem "{label}" "{desc}"'


def _relationship_to_dsl(rel: Relationship, indent: str = "        ") -> str:
    """Convert a Relationship to a Structurizr DSL declaration."""
    parts = [f'"{_escape(rel.label)}"'] if rel.label else []
    if rel.technology:
        parts.append(f'"{_escape(rel.technology)}"')
    args = " ".join(parts)
    if args:
        return f"{indent}{rel.source} -> {rel.target} {args}"
    return f"{indent}{rel.source} -> {rel.target}"


def _find_scope_element(elements: list[Element], diagram_type: str) -> str | None:
    """Find the element that should be the view scope."""
    if diagram_type in ("context", "container", "dynamic", "deployment"):
        for e in elements:
            if e.type in _SYSTEM_TYPES and e.type not in _EXTERNAL_SUFFIXES:
                return e.alias
    if diagram_type == "component" or diagram_type in ("container", "dynamic", "deployment"):
        for e in elements:
            if e.type in _CONTAINER_TYPES and e.type not in _EXTERNAL_SUFFIXES:
                return e.alias
    if elements:
        return elements[0].alias
    return None


def _build_model_block(
    elements: list[Element],
    relationships: list[Relationship],
    boundaries: list[Boundary],
) -> tuple[str, str | None]:
    """Build the ``model { ... }`` block.

    In Structurizr DSL, elements must be nested:
    - ``person`` and ``softwareSystem`` are top-level in ``model``
    - ``container`` must be inside a ``softwareSystem { ... }`` block
    - ``component`` must be inside a ``container { ... }`` block
    """
    lines: list[str] = ["    model {"]

    by_alias: dict[str, Element] = {e.alias: e for e in elements}

    # Build boundary membership maps
    boundary_member_aliases: set[str] = set()
    alias_to_boundary: dict[str, Boundary] = {}
    for b in boundaries:
        for alias in b.element_aliases:
            boundary_member_aliases.add(alias)
            alias_to_boundary[alias] = b

    # Categorize elements
    persons_and_systems: list[Element] = []
    containers: list[Element] = []
    components: list[Element] = []
    deployment_elems: list[Element] = []

    for elem in elements:
        if elem.type in _PERSON_TYPES or elem.type in _SYSTEM_TYPES:
            persons_and_systems.append(elem)
        elif elem.type in _CONTAINER_TYPES:
            containers.append(elem)
        elif elem.type in _COMPONENT_TYPES:
            components.append(elem)
        else:
            deployment_elems.append(elem)

    # Find parent system for containers (first non-external system, only if containers exist)
    parent_system = next(
        (e for e in elements if e.type in _SYSTEM_TYPES and e.type not in _EXTERNAL_SUFFIXES),
        None,
    ) if containers else None

    # Find parent container for components (first non-external container, only if components exist)
    parent_container = next(
        (e for e in elements if e.type in _CONTAINER_TYPES and e.type not in _EXTERNAL_SUFFIXES),
        None,
    ) if components else None

    # Auto-create a synthetic system if containers exist but no system was provided
    # (Structurizr requires containers to be inside a softwareSystem block)
    synthetic_system: Element | None = None
    if (containers or components) and not parent_system:
        synthetic_system = Element(
            type="System",
            alias="system",
            label="System",
            description="",
        )
        parent_system = synthetic_system

    # Auto-create a synthetic container if components exist but no container was provided
    synthetic_container: Element | None = None
    if components and not parent_container:
        # Use the synthetic system's alias as parent, or create a container
        synthetic_container = Element(
            type="Container",
            alias="application",
            label="Application",
            description="",
            technology="",
        )
        parent_container = synthetic_container

    # --- Top-level: persons and systems (excluding parent system) ---
    for elem in persons_and_systems:
        if parent_system is None or elem.alias != parent_system.alias:
            lines.append(_element_to_dsl(elem))

    # --- Parent system with nested containers ---
    if containers and parent_system:
        # Separate external containers (top-level) from internal ones (nested in system)
        internal_containers: list[Element] = []
        external_containers: list[Element] = []
        for c in containers:
            if c.type in _EXTERNAL_SUFFIXES:
                external_containers.append(c)
            else:
                internal_containers.append(c)

        # Render external containers as softwareSystem external at top level
        # (in Structurizr, container can only exist inside a softwareSystem block)
        for c in external_containers:
            label = _escape(c.label)
            desc = _escape(c.description)
            parts = [f'"{label}"']
            if desc:
                parts.append(f'"{desc}"')
            lines.append(f'        {c.alias} = softwareSystem {" ".join(parts)} external')

        # Collect internal containers by boundary membership
        boundary_containers: dict[str, list[Element]] = {}
        free_containers: list[Element] = []

        for c in internal_containers:
            if c.alias in boundary_member_aliases:
                b = alias_to_boundary[c.alias]
                boundary_containers.setdefault(b.alias, []).append(c)
            else:
                free_containers.append(c)

        # Open parent system block
        lines.append(_element_to_dsl(parent_system).rstrip() + " {")

        c_indent = "            "

        # Render boundary groups containing containers
        rendered_boundary_aliases: set[str] = set()
        for b in boundaries:
            if b.alias in boundary_containers and b.alias not in rendered_boundary_aliases:
                rendered_boundary_aliases.add(b.alias)
                label = _escape(b.label)
                lines.append(f'{c_indent}group "{label}" {{')
                for c in boundary_containers[b.alias]:
                    lines.append(_element_to_dsl(c, indent=c_indent + "    "))
                lines.append(f"{c_indent}}}")

        # Render free-standing internal containers
        for c in free_containers:
            lines.append(_element_to_dsl(c, indent=c_indent))

        # Close parent system block
        lines.append("        }")

    # --- Components: nest inside parent container ---
    if components and parent_container:
        # Find the parent container's line and insert components after it.
        # Must use insert (not append) to place them before the system's closing `}`.
        target_alias = parent_container.alias
        for i, line in enumerate(lines):
            if f'{target_alias} = container' in line:
                lines[i] = line.rstrip() + " {"
                comp_indent = "                "
                close_indent = comp_indent.rstrip("    ")
                # Build the insertion: components + closing brace
                insert_lines = []
                for comp in components:
                    insert_lines.append(_element_to_dsl(comp, indent=comp_indent))
                insert_lines.append(f"{close_indent}}}")
                # Insert right after the container line
                for j, ins in enumerate(insert_lines):
                    lines.insert(i + 1 + j, ins)
                break

    # --- Deployment elements ---
    for elem in deployment_elems:
        lines.append(_element_to_dsl(elem))

    # --- Relationships ---
    # In Structurizr DSL, relationships between parents and children are invalid.
    # A container implicitly belongs to its parent system, a component to its container.
    # Build a set of (child, parent) alias pairs to skip.
    parent_child_pairs: set[tuple[str, str]] = set()
    if parent_system:
        for c in containers:
            parent_child_pairs.add((c.alias, parent_system.alias))
            parent_child_pairs.add((parent_system.alias, c.alias))
    if parent_container:
        for comp in components:
            parent_child_pairs.add((comp.alias, parent_container.alias))
            parent_child_pairs.add((parent_container.alias, comp.alias))

    lines.append("")
    for rel in relationships:
        if (rel.source, rel.target) not in parent_child_pairs:
            lines.append(_relationship_to_dsl(rel))

    lines.append("    }")
    return "\n".join(lines), synthetic_system.alias if synthetic_system else None


def _build_views_block(
    input_data: CreateDiagramInput,
    synthetic_system_alias: str | None = None,
) -> str:
    """Build the ``views { ... }`` block."""
    lines: list[str] = ["    views {"]
    # For dynamic views, prefer the synthetic system as scope to avoid
    # "already the scope" errors when a container is the scope
    if input_data.diagram_type == "dynamic" and synthetic_system_alias:
        scope = synthetic_system_alias
    else:
        scope = _find_scope_element(input_data.elements, input_data.diagram_type)
    title = _escape(input_data.title)
    key = _escape(input_data.title.replace(" ", "").replace("-", "").replace('"', ''))

    if input_data.diagram_type == "context" and scope:
        lines.append(f'        systemContext {scope} "{key}" "{title}" {{')
        lines.append("            include *")
        lines.append("            autoLayout")
        lines.append("        }")

    elif input_data.diagram_type == "container" and scope:
        lines.append(f'        container {scope} "{key}" "{title}" {{')
        lines.append("            include *")
        lines.append("            autoLayout")
        lines.append("        }")

    elif input_data.diagram_type == "component" and scope:
        lines.append(f'        component {scope} "{key}" "{title}" {{')
        lines.append("            include *")
        lines.append("            autoLayout")
        lines.append("        }")

    elif input_data.diagram_type == "dynamic" and scope:
        lines.append(f'        dynamic {scope} "{key}" "{title}" {{')
        for rel in input_data.relationships:
            label = _escape(rel.label) if rel.label else ""
            tech = _escape(rel.technology) if rel.technology else ""
            parts = [f'"{label}"'] if label else []
            if tech:
                parts.append(f'"{tech}"')
            args = " ".join(parts)
            if args:
                lines.append(f"            {rel.source} -> {rel.target} {args}")
            else:
                lines.append(f"            {rel.source} -> {rel.target}")
        lines.append("            autoLayout")
        lines.append("        }")

    elif input_data.diagram_type == "deployment":
        lines.append('        deploymentEnvironment "Production" {')
        for elem in input_data.elements:
            if elem.type in ("DeploymentNode", "ContainerInstance"):
                lines.append(_element_to_dsl(elem, indent="            "))
        lines.append("")
        for rel in input_data.relationships:
            lines.append(_relationship_to_dsl(rel, indent="            "))
        lines.append("        }")

    # Styles
    lines.append("")
    lines.append("        styles {")
    lines.append('            element "Database" {')
    lines.append("                shape cylinder")
    lines.append("            }")
    lines.append('            element "Queue" {')
    lines.append("                shape pipe")
    lines.append("            }")
    lines.append("        }")

    lines.append("    }")
    return "\n".join(lines)


def build_structurizr_source(input_data: CreateDiagramInput) -> str:
    """Build a complete Structurizr DSL workspace from diagram input.

    Returns a string containing the full ``workspace { ... }`` DSL.
    """
    model_block, synth_alias = _build_model_block(
        input_data.elements,
        input_data.relationships,
        input_data.boundaries,
    )
    views_block = _build_views_block(input_data, synthetic_system_alias=synth_alias)

    title = input_data.title.replace('"', '\\"')
    return f'workspace "{title}" "" {{\n{model_block}\n{views_block}\n}}\n'
