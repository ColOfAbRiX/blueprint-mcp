"""get_c4_reference MCP tool — returns C4 model documentation."""

from __future__ import annotations

REFERENCE = {
    "elements": """# C4 Model Element Types

## Context Level
| Type | Alias | Label | Description | Technology |
|------|-------|-------|-------------|------------|
| `Person` | unique_id | Display name | Who they are | — |
| `PersonExt` | unique_id | Display name | External person description | — |
| `System` | unique_id | Display name | What it does | — |
| `SystemExt` | unique_id | Display name | External system description | — |
| `SystemDb` | unique_id | Display name | Database description | — |
| `SystemDbExt` | unique_id | Display name | External database description | — |
| `SystemQueue` | unique_id | Display name | Queue description | — |

## Container Level
| Type | Alias | Label | Technology | Description |
|------|-------|-------|------------|-------------|
| `Container` | unique_id | Display name | Tech stack | What it does |
| `ContainerExt` | unique_id | Display name | Tech stack | External container |
| `ContainerDb` | unique_id | Display name | Database tech | What it stores |
| `ContainerDbExt` | unique_id | Display name | Database tech | External database |
| `ContainerQueue` | unique_id | Display name | Queue tech | What it handles |

## Component Level
| Type | Alias | Label | Technology | Description |
|------|-------|-------|------------|-------------|
| `Component` | unique_id | Display name | Tech stack | What it does |
| `ComponentExt` | unique_id | Display name | Tech stack | External component |

## Boundaries
| Type | Alias | Label | Contains |
|------|-------|-------|----------|
| `EnterpriseBoundary` | unique_id | Org name | Systems belonging to the enterprise |
| `SystemBoundary` | unique_id | System name | Containers within a system |
| `ContainerBoundary` | unique_id | Container name | Components within a container |

## Example Element JSON
```json
{
  "type": "Container",
  "alias": "webapp",
  "label": "Web Application",
  "description": "Serves the customer-facing website",
  "technology": "Java, Spring Boot"
}
```
""",

    "diagrams": """# C4 Diagram Types

## Context (Level 1)
The highest level — shows your software system and its interactions with users and other systems.
- Use for: System overview, stakeholder communication
- Elements: Person, System, and their relationships

## Container (Level 2)
Zooms into a system — shows the high-level technical building blocks.
- Use for: Developer onboarding, deployment planning
- Elements: Container, ContainerDb, ContainerQueue, and external systems

## Component (Level 3)
Zooms into a container — shows the major structural building blocks.
- Use for: Detailed design discussion
- Elements: Component, and external containers/systems

## Deployment
Shows how software is deployed to infrastructure.
- Use for: Operations, infrastructure planning
- Elements: DeploymentNode, ContainerInstance

## Dynamic
Shows interactions between elements at runtime.
- Use for: Sequence of operations, data flow
- Elements: Same as Container level, with numbered relationships

## Example
```json
{
  "diagram_type": "container",
  "title": "Internet Banking System",
  "elements": [...],
  "relationships": [...]
}
```
""",

    "relationships": """# C4 Relationships

## Basic Relationship
```json
{
  "source": "element_alias_1",
  "target": "element_alias_2",
  "label": "Uses",
  "technology": "HTTPS"
}
```

## Direction Hints
Control layout direction with the `direction` field:
- `"right"` — flow goes left to right
- `"left"` — flow goes right to left
- `"down"` — flow goes top to bottom (default in most renderers)
- `"up"` — flow goes bottom to top

```json
{
  "source": "user",
  "target": "api",
  "label": "Calls",
  "technology": "REST/JSON",
  "direction": "right"
}
```

## Best Practices
- Keep relationship labels short and action-oriented ("Uses", "Reads from", "Sends events to")
- Include technology/protocol in the technology field, not the label
- Use direction hints to avoid overlapping lines
- Bidirectional relationships need two separate relationship entries
""",

    "all": "",  # Will be computed below
}

# "all" is the concatenation of all other topics
REFERENCE["all"] = "\n\n---\n\n".join(
    REFERENCE[k] for k in ("elements", "diagrams", "relationships")
)


def get_c4_reference(topic: str = "all") -> str:
    """Return C4 model reference documentation for the given topic.

    Topics: elements, diagrams, relationships, all
    """
    content = REFERENCE.get(topic)
    if content is None:
        return f"Unknown topic: {topic}. Available: {', '.join(REFERENCE.keys())}"
    return content
