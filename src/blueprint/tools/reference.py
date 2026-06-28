"""get_c4_reference MCP tool — returns C4 model documentation."""

from __future__ import annotations

import json

REFERENCE = {
    "elements": """# C4 Model Element Types

## Context Level Elements
These elements are used in Context and System Landscape diagrams.
They do NOT accept `technology` or `tags` fields.

| Type | Alias | Label | Description | Technology | Valid? |
|------|-------|-------|-------------|------------|--------|
| `Person` | ✅ required | ✅ required | ✅ optional | ❌ not accepted | Context |
| `PersonExt` | ✅ required | ✅ required | ✅ optional | ❌ not accepted | Context |
| `System` | ✅ required | ✅ required | ✅ optional | ❌ not accepted | Context |
| `SystemExt` | ✅ required | ✅ required | ✅ optional | ❌ not accepted | Context |
| `SystemDb` | ✅ required | ✅ required | ✅ optional | ❌ not accepted | Context |
| `SystemDbExt` | ✅ required | ✅ required | ✅ optional | ❌ not accepted | Context |
| `SystemQueue` | ✅ required | ✅ required | ✅ optional | ❌ not accepted | Context |

## Container Level Elements
These elements are used in Container diagrams (in addition to Context elements).
They DO accept `technology` field.

| Type | Alias | Label | Technology | Description | Valid? |
|------|-------|-------|------------|-------------|--------|
| `Container` | ✅ required | ✅ required | ✅ optional | ✅ optional | Container+ |
| `ContainerExt` | ✅ required | ✅ required | ✅ optional | ✅ optional | Container+ |
| `ContainerDb` | ✅ required | ✅ required | ✅ optional | ✅ optional | Container+ |
| `ContainerDbExt` | ✅ required | ✅ required | ✅ optional | ✅ optional | Container+ |
| `ContainerQueue` | ✅ required | ✅ required | ✅ optional | ✅ optional | Container+ |

## Component Level Elements
These elements are used in Component diagrams (in addition to Container elements).
They DO accept `technology` field.

| Type | Alias | Label | Technology | Description | Valid? |
|------|-------|-------|------------|-------------|--------|
| `Component` | ✅ required | ✅ required | ✅ optional | ✅ optional | Component |
| `ComponentExt` | ✅ required | ✅ required | ✅ optional | ✅ optional | Component |

## Boundaries
Used to group elements visually. Elements inside a boundary are NESTED inside the boundary JSON object.

| Type | Alias | Label | Contains |
|------|-------|-------|----------|
| `EnterpriseBoundary` | ✅ required | ✅ required | Systems belonging to the enterprise |
| `SystemBoundary` | ✅ required | ✅ required | Containers within a system |
| `ContainerBoundary` | ✅ required | ✅ required | Components within a container |

## Common Mistakes
- ❌ Using `technology` on `Person` or `System` → Use `Container` or `Component` instead
- ❌ Using `tags` field → Not supported in JSON schema, use boundaries for grouping
- ❌ Putting boundary elements at the top level → Nest them inside the boundary object
""",

    "diagrams": """# C4 Diagram Types

## Context (Level 1)
The highest level — shows your software system and its interactions with users and other systems.
- **Use for**: System overview, stakeholder communication
- **Valid elements**: Person, PersonExt, System, SystemExt, SystemDb, SystemDbExt, SystemQueue
- **diagram_type value**: `context`

## Container (Level 2)
Zooms into a system — shows the high-level technical building blocks.
- **Use for**: Developer onboarding, deployment planning
- **Valid elements**: All Context elements + Container, ContainerDb, ContainerQueue, and their Ext variants
- **diagram_type value**: `container`

## Component (Level 3)
Zooms into a container — shows the major structural building blocks.
- **Use for**: Detailed design discussion
- **Valid elements**: All Container elements + Component, ComponentExt
- **diagram_type value**: `component`

## Deployment
Shows how software is deployed to infrastructure.
- **Use for**: Operations, infrastructure planning
- **Valid elements**: DeploymentNode, ContainerInstance + Container elements
- **diagram_type value**: `deployment`

## Dynamic
Shows interactions between elements at runtime.
- **Use for**: Sequence of operations, data flow
- **Valid elements**: Same as Container level
- **diagram_type value**: `dynamic`
""",

    "relationships": """# C4 Relationships

## Relationship Schema
```json
{
  "type": "REL",
  "source": "element_alias_1",
  "target": "element_alias_2",
  "label": "Uses",
  "technology": "HTTPS"
}
```

## Fields
| Field | Required | Description |
|-------|----------|-------------|
| `type` | ✅ always `"REL"` | Relationship type |
| `source` | ✅ | Alias of the source element |
| `target` | ✅ | Alias of the target element |
| `label` | optional | Short action verb ("Uses", "Reads from", "Sends events to") |
| `technology` | optional | Protocol or technology ("HTTPS", "JDBC", "SMTP") |

## Best Practices
- Keep labels short and action-oriented
- Put protocol/technology in the `technology` field, not the label
- Source and target must match an element's `alias` exactly
- Bidirectional relationships need two separate entries

## Note on Direction
The `direction` field (right/left/up/down) is accepted in the input schema but may not
affect rendering in all output formats. Mermaid auto-layouts handle positioning.
""",

    "examples": "",  # Will be computed below
}

# ---------------------------------------------------------------------------
# Example diagrams — one per level, using the banking system theme
# ---------------------------------------------------------------------------

EXAMPLES: dict[str, dict] = {
    "context": {
        "diagram_type": "context",
        "title": "Internet Banking System",
        "elements": [
            {
                "type": "Person",
                "alias": "customer",
                "label": "Customer",
                "description": "A customer of the bank with personal bank accounts",
            },
            {
                "type": "System",
                "alias": "ibs",
                "label": "Internet Banking System",
                "description": "Allows customers to view account info and make payments",
            },
            {
                "type": "SystemExt",
                "alias": "email",
                "label": "E-Mail System",
                "description": "Sends transactional emails to customers",
            },
            {
                "type": "SystemExt",
                "alias": "mainframe",
                "label": "Mainframe Banking System",
                "description": "Stores core banking information about customers and accounts",
            },
        ],
        "relationships": [
            {"source": "customer", "target": "ibs", "label": "Uses", "technology": "HTTPS"},
            {"source": "ibs", "target": "mainframe", "label": "Uses", "technology": "XML/HTTPS"},
            {"source": "ibs", "target": "email", "label": "Sends emails via", "technology": "SMTP"},
        ],
        "boundaries": [],
        "output_format": "mermaid",
    },
    "container": {
        "diagram_type": "container",
        "title": "Internet Banking System - Containers",
        "elements": [
            {
                "type": "Person",
                "alias": "customer",
                "label": "Customer",
                "description": "A customer of the bank",
            },
            {
                "type": "Container",
                "alias": "spa",
                "label": "Single-Page App",
                "technology": "JavaScript, Angular",
                "description": "Provides internet banking functionality via web browser",
            },
            {
                "type": "Container",
                "alias": "api",
                "label": "API Application",
                "technology": "Java, Spring Boot",
                "description": "Provides banking functionality via JSON/HTTPS API",
            },
            {
                "type": "ContainerDb",
                "alias": "db",
                "label": "Database",
                "technology": "Oracle 12c",
                "description": "Stores user credentials, access logs, etc.",
            },
            {
                "type": "SystemExt",
                "alias": "mainframe",
                "label": "Mainframe Banking System",
                "description": "Core banking system",
            },
        ],
        "relationships": [
            {"source": "customer", "target": "spa", "label": "Uses", "technology": "HTTPS"},
            {"source": "spa", "target": "api", "label": "Makes API calls to", "technology": "JSON/HTTPS"},
            {"source": "api", "target": "db", "label": "Reads from and writes to", "technology": "JDBC"},
            {"source": "api", "target": "mainframe", "label": "Uses", "technology": "XML/HTTPS"},
        ],
        "boundaries": [
            {
                "type": "SystemBoundary",
                "alias": "ibs",
                "label": "Internet Banking System",
                "element_aliases": ["spa", "api", "db"],
            }
        ],
        "output_format": "mermaid",
    },
    "component": {
        "diagram_type": "component",
        "title": "API Application - Components",
        "elements": [
            {
                "type": "Container",
                "alias": "spa",
                "label": "Single-Page App",
                "technology": "JavaScript, Angular",
            },
            {
                "type": "ContainerDb",
                "alias": "db",
                "label": "Database",
                "technology": "Oracle 12c",
            },
            {
                "type": "Component",
                "alias": "signin",
                "label": "Sign In Controller",
                "technology": "Spring MVC Controller",
                "description": "Handles user authentication",
            },
            {
                "type": "Component",
                "alias": "accounts",
                "label": "Accounts Controller",
                "technology": "Spring MVC Controller",
                "description": "Provides account summaries",
            },
            {
                "type": "Component",
                "alias": "security",
                "label": "Security Component",
                "technology": "Spring Bean",
                "description": "Authentication and authorization logic",
            },
        ],
        "relationships": [
            {"source": "spa", "target": "signin", "label": "Authenticates via", "technology": "JSON/HTTPS"},
            {"source": "spa", "target": "accounts", "label": "Gets accounts from", "technology": "JSON/HTTPS"},
            {"source": "signin", "target": "security", "label": "Uses"},
            {"source": "accounts", "target": "db", "label": "Reads from", "technology": "JDBC"},
            {"source": "security", "target": "db", "label": "Reads from", "technology": "JDBC"},
        ],
        "boundaries": [
            {
                "type": "ContainerBoundary",
                "alias": "api_app",
                "label": "API Application",
                "element_aliases": ["signin", "accounts", "security"],
            }
        ],
        "output_format": "mermaid",
    },
    "deployment": {
        "diagram_type": "deployment",
        "title": "Internet Banking System - Deployment",
        "elements": [
            {
                "type": "Container",
                "alias": "api",
                "label": "API Application",
                "technology": "Java, Spring Boot",
            },
            {
                "type": "ContainerDb",
                "alias": "db",
                "label": "Database",
                "technology": "Oracle 12c",
            },
        ],
        "relationships": [
            {"source": "api", "target": "db", "label": "Reads/writes", "technology": "JDBC"},
        ],
        "boundaries": [],
        "output_format": "mermaid",
    },
    "dynamic": {
        "diagram_type": "dynamic",
        "title": "Customer Login Flow",
        "elements": [
            {
                "type": "Person",
                "alias": "customer",
                "label": "Customer",
                "description": "A bank customer",
            },
            {
                "type": "Container",
                "alias": "spa",
                "label": "Single-Page App",
                "technology": "JavaScript, Angular",
            },
            {
                "type": "Container",
                "alias": "api",
                "label": "API Application",
                "technology": "Java, Spring Boot",
            },
            {
                "type": "ContainerDb",
                "alias": "db",
                "label": "Database",
                "technology": "Oracle 12c",
            },
        ],
        "relationships": [
            {"source": "customer", "target": "spa", "label": "Enters credentials"},
            {"source": "spa", "target": "api", "label": "POST /login", "technology": "JSON/HTTPS"},
            {"source": "api", "target": "db", "label": "Validates credentials", "technology": "JDBC"},
        ],
        "boundaries": [],
        "output_format": "mermaid",
    },
}

# Build the "examples" reference content
EXAMPLE_LINES = ["# C4 Example Diagrams", ""]
for level, example in EXAMPLES.items():
    EXAMPLE_LINES.append(f"## {level.title()} Diagram Example")
    EXAMPLE_LINES.append(f"```json\n{json.dumps(example, indent=2)}\n```")
    EXAMPLE_LINES.append("")

REFERENCE["examples"] = "\n".join(EXAMPLE_LINES)

# "all" is the concatenation of all topics
REFERENCE["all"] = "\n\n---\n\n".join(
    REFERENCE[k] for k in ("elements", "diagrams", "relationships", "examples")
)


def get_c4_reference(topic: str = "all") -> str:
    """Return C4 model reference documentation for the given topic.

    Topics:
    - elements: Element types with field rules (which fields each type accepts)
    - diagrams: Diagram types and their valid element sets
    - relationships: Relationship schema and best practices
    - examples: Complete working example JSON for each C4 level
    - all: Everything combined
    """
    content = REFERENCE.get(topic)
    if content is None:
        return f"Unknown topic: {topic}. Available: {', '.join(REFERENCE.keys())}"
    return content
