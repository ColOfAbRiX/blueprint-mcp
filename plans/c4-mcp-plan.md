# Blueprint — Architecture Plan

## Overview

**Blueprint** is an MCP server that enables LLMs to generate and visualize C4 software architecture diagrams. The server provides three tools:

1. **`create_c4_diagram`** — Core tool: structured C4 data → diagram source code
2. **`scan_codebase`** — Convenience tool: returns project structure overview (language, deps, entry points)
3. **`get_c4_reference`** — Documentation helper for C4 element types and diagram types

**Key design principle**: The MCP server is a code generator, not a code analyzer. The LLM handles language understanding and maps code to C4 concepts. The server just converts structured C4 data into diagram source code.

**Default output format**: Mermaid (renders inline in VS Code markdown preview, GitHub, etc.). PlantUML available as option for full C4-PlantUML macro support.

**MVP scope**: Generate C4 diagram source code (text). Image rendering (SVG/PNG) is planned as a future enhancement.

## Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Language | Python 3.10+ | Core implementation |
| Diagram DSL | [c4-diagrams](https://github.com/sidorov-as/c4-diagrams) | Pure Python C4 model DSL, outputs PlantUML/Mermaid |
| MCP Server | [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) v2 (`MCPServer` + `@mcp.tool()`) | MCP protocol implementation |
| Testing | `pytest` + `pytest-asyncio` | Unit and integration tests |
| Packaging | `pyproject.toml` + `venv` | Python project management |

## Project Structure

```
blueprint/
├── plans/
│   └── blueprint-plan.md            # This file
├── src/
│   └── blueprint/
│       ├── __init__.py
│       ├── server.py                # MCP server entry point & tool registration
│       ├── models.py                # Pydantic models for tool I/O schemas
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── create.py            # create_c4_diagram tool
│       │   ├── scan.py              # scan_codebase tool
│       │   └── reference.py         # get_c4_reference tool
│       └── builders/
│           ├── __init__.py
│           └── diagram.py           # JSON → c4-diagrams model builder
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Shared fixtures
│   ├── test_builder.py              # Unit: JSON → diagram → source
│   ├── test_tools.py                # MCP tool registration
│   └── fixtures/
│       ├── context_diagram.json
│       └── container_diagram.json
├── pyproject.toml
└── README.md
```

## MCP Tools

### Tool 1: `create_c4_diagram`

**Purpose**: Create a C4 diagram from structured element/relationship data.

**Workflow**:
1. User describes architecture to LLM (or LLM analyzes code using its own tools)
2. LLM extracts C4 elements and relationships
3. LLM calls `create_c4_diagram` with structured JSON
4. Tool uses `c4-diagrams` to build the model
5. Returns Mermaid (default) or PlantUML source code

**Input Schema**:
```json
{
  "diagram_type": "context | container | component | deployment | dynamic",
  "title": "Diagram title",
  "elements": [
    {
      "type": "Person | PersonExt | System | SystemExt | SystemDb | SystemDbExt | SystemQueue | Container | ContainerExt | ContainerDb | ContainerDbExt | ContainerQueue | Component | ComponentExt",
      "alias": "unique_id",
      "label": "Display Name",
      "description": "Optional description",
      "technology": "Optional technology stack"
    }
  ],
  "relationships": [
    {
      "source": "element_alias",
      "target": "element_alias",
      "label": "Relationship label",
      "technology": "Optional protocol/technology",
      "direction": "Optional: right | left | up | down"
    }
  ],
  "boundaries": [
    {
      "type": "EnterpriseBoundary | SystemBoundary | ContainerBoundary",
      "alias": "unique_id",
      "label": "Display Name",
      "element_aliases": ["alias1", "alias2"]
    }
  ],
  "output_format": "mermaid (default) | plantuml"
}
```

**Available C4 Element Types**:

| Level | Element Types |
|-------|--------------|
| Context | `Person`, `PersonExt`, `System`, `SystemExt`, `SystemDb`, `SystemDbExt`, `SystemQueue` |
| Container | `Container`, `ContainerExt`, `ContainerDb`, `ContainerDbExt`, `ContainerQueue` |
| Component | `Component`, `ComponentExt` |
| Deployment | `DeploymentNode`, `ContainerInstance` |
| Boundaries | `EnterpriseBoundary`, `SystemBoundary`, `ContainerBoundary` |

---

### Tool 2: `scan_codebase`

**Purpose**: Quickly scan a project directory and return a structural overview. Does NOT interpret code or map to C4 — that's the LLM's job.

**Input Schema**:
```json
{
  "project_path": "/path/to/project",
  "max_depth": 3
}
```

**Output Schema**:
```json
{
  "project_name": "my-app",
  "detected_language": "python",
  "detected_framework": "fastapi",
  "directory_tree": "src/\n  api/\n    routes.py\n  models/\n    user.py\n  main.py",
  "dependencies": {
    "direct": ["fastapi", "sqlalchemy", "pydantic"],
    "source": "pyproject.toml"
  },
  "entry_points": ["src/main.py"],
  "config_files": ["pyproject.toml", "docker-compose.yml", "Dockerfile"],
  "readme_summary": "First 500 chars of README.md if present"
}
```

---

### Tool 3: `get_c4_reference`

**Purpose**: Return C4 model reference documentation.

**Input Schema**:
```json
{
  "topic": "elements | diagrams | relationships | all"
}
```

**Output**: Markdown documentation about C4 element types, their parameters, diagram types, and usage examples.

---

## Key Design Principle

```mermaid
flowchart TD
    subgraph LLM responsibilities
        A[Understands code in any language] --> B[Maps code concepts to C4 elements]
        C[Reads user architecture description] --> B
        B --> D[Constructs structured JSON for create_c4_diagram]
    end

    subgraph MCP Server responsibilities
        E[create_c4_diagram: JSON to diagram source]
        F[scan_codebase: project structure overview]
        G[get_c4_reference: C4 documentation]
    end

    D --> E
    F -.->|Optional starting point| A
```

## Workflows

### Workflow A: Create diagram from discussed architecture

```mermaid
flowchart LR
    A[User describes architecture] --> B[LLM extracts C4 elements]
    B --> C[LLM calls create_c4_diagram]
    C --> D[Returns Mermaid source]
    D --> E[LLM shows to user - renders inline]
```

### Workflow B: Create diagram from existing code

```mermaid
flowchart LR
    A[User: analyze my project] --> B[LLM calls scan_codebase]
    B --> C[Returns project overview]
    C --> D[LLM reads code files]
    D --> E[LLM maps code to C4]
    E --> F[LLM calls create_c4_diagram]
    F --> G[Returns Mermaid source]
```

## Testing Strategy

### Unit Tests (pytest)
- Test diagram builder: each element type maps correctly to `c4-diagrams` class
- Test boundary nesting: elements inside boundaries are properly nested
- Test relationship directions: `right`, `left`, `up`, `down` produce correct output
- Test output format: both Mermaid and PlantUML output work
- Test error handling: invalid element type, missing alias, broken relationship

### MCP Tool Tests
- Test tool registration: all tools appear with correct names and schemas
- Test input validation: invalid inputs return clear error messages

### Integration Tests
- Full end-to-end: start server → connect client → call tool → verify output

### Manual Testing
- Configure server in Roo/VS Code MCP settings
- Have conversation with LLM: *"Create a C4 Context diagram for a blog platform"*
- Verify Mermaid output renders inline

## Dependencies

```
mcp[cli]>=1.12.0          # MCP Python SDK
c4-diagrams>=0.1.0        # C4 Python DSL
pytest>=8.0               # Testing
pytest-asyncio>=0.23      # Async test support
```

## Setup & Usage

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install in editable mode with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run the MCP server
python -m blueprint.server
```

### MCP Client Configuration

```json
{
  "mcpServers": {
    "blueprint": {
      "command": "python",
      "args": ["-m", "blueprint.server"],
      "cwd": "/path/to/blueprint"
    }
  }
}
```

## Future Enhancements

- **Image rendering**: Add `render_diagram` tool using Kroki.io API or local PlantUML/Mermaid CLI
- Support for Structurizr DSL as alternative output format
- Interactive diagram editing tools
- Export to Structurizr Cloud workspace
