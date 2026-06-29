# Proposal: Add Image Rendering to Blueprint

## Problem

Currently, `create_c4_diagram` returns diagram **source code** (Mermaid or PlantUML text). The LLM or client must render it themselves. Users expect a visualizable diagram, not raw source.

## Solution

Add an optional `render_image` parameter to `create_c4_diagram`. When enabled, the server fetches a rendered SVG/PNG from **[Kroki](https://kroki.io)** — a free, open-source diagram rendering service — and returns it alongside the source code via MCP's `ImageContent` type.

## Why Kroki?

[Kroki](https://kroki.io) is a unified API that renders 20+ diagram languages (Mermaid, PlantUML, Structurizr, GraphViz, etc.) through a single endpoint. It is:

- **Free and open source** (MIT license) — can also be [self-hosted](https://docs.kroki.io/kroki/setup/install)
- **Single API** for all our output formats (Mermaid and PlantUML)
- **Simple HTTP** — supports both GET (encoded URL) and POST (plain text body)
- **Fast** — modern architecture with good performance

## Architecture

```mermaid
flowchart LR
    LLM["LLM Client"] -->|"create_c4_diagram render_image=true"| MCP["Blueprint MCP Server"]
    MCP --> Builder["diagram.py"]
    Builder -->|"source code"| MCP
    MCP --> Renderer["renderers.py - Kroki client"]
    Renderer -->|"POST diagram source"| Kroki["kroki.io"]
    Kroki -->|"SVG or PNG bytes"| Renderer
    Renderer -->|"image bytes"| MCP
    MCP -->|"TextContent + ImageContent"| LLM
```

## API Details

Kroki POST endpoint — no encoding needed:

```http
POST https://kroki.io/{diagram_type}/{output_format}
Content-Type: text/plain

<diagram source code>
```

For our use cases:
- Mermaid: `POST https://kroki.io/mermaid/svg` with Mermaid source as body
- PlantUML: `POST https://kroki.io/plantuml/svg` with PlantUML source as body

## MCP Return Type

When `render_image=True`, the tool returns a **list** of content blocks:
- `TextContent` — the diagram source code (so the LLM still has it for reference)
- `ImageContent` — the rendered image (base64-encoded, with MIME type)

When `render_image=False` (default), returns the source string as today — **fully backward compatible**.

## Tool Signature Change

```python
# Before
def create_c4_diagram_tool(
    diagram_type, title, elements, relationships, boundaries,
    output_format="mermaid",
) -> str:

# After
def create_c4_diagram_tool(
    diagram_type, title, elements, relationships, boundaries,
    output_format="mermaid",
    render_image=False,       # NEW
    image_format="svg",       # NEW: "svg" or "png"
) -> str | list:
```

## File Changes

### 1. New: `src/blueprint/renderers.py`

Kroki rendering module:

- `render_diagram_kroki(source: str, diagram_type: str, output_format: str) -> bytes` — POST to kroki.io
- Maps our `output_format` values to Kroki diagram type names:
  - `"mermaid"` → `"mermaid"`
  - `"plantuml"` → `"plantuml"`
- Uses `httpx` for async-capable HTTP calls (sync in practice since FastMCP tools are sync)
- Configurable Kroki base URL via env var `BLUEPRINT_KROKI_URL` (defaults to `https://kroki.io`) for self-hosted instances
- Clear error messages on network failures or non-200 responses

### 2. Modified: `src/blueprint/models.py`

- Add `render_image: bool = False` to `CreateDiagramInput`
- Add `image_format: Literal["svg", "png"] = "svg"` to `CreateDiagramInput`

### 3. Modified: `src/blueprint/tools/create.py`

- `create_c4_diagram()` accepts new `render_image` and `image_format` params
- When `render_image=True`:
  1. Generate source code as normal
  2. Call `render_diagram_kroki()` to get image bytes
  3. Return `list[TextContent, ImageContent]` via MCP content types
- When `render_image=False`: returns source string (no change)
- On rendering failure: still return source code + error message (never lose work)

### 4. Modified: `src/blueprint/server.py`

- Update `create_c4_diagram_tool` signature with `render_image: bool = False` and `image_format: str = "svg"`
- Update return type to `str | list`
- Import `Image` from `mcp.server.fastmcp` for image content

### 5. Modified: `pyproject.toml`

- Add `httpx>=0.27` to dependencies

### 6. New: `tests/test_renderers.py`

- Test Kroki URL construction for Mermaid and PlantUML
- Test SVG and PNG format mapping
- Mock HTTP calls to verify request/response handling
- Test error scenarios (network error, non-200 response)
- Test custom `BLUEPRINT_KROKI_URL` env var

### 7. Modified: `README.md`

- Document `render_image` and `image_format` parameters
- Show example with image output
- Mention `BLUEPRINT_KROKI_URL` for self-hosted Kroki

## Error Handling

| Scenario | Behavior |
|----------|----------|
| Kroki unreachable (network error) | Return source code + error message in TextContent |
| Kroki returns non-200 | Return source code + error message in TextContent |
| Invalid diagram source (400 from Kroki) | Return source code + error message in TextContent |

The source code is **always** returned, even if rendering fails. The tool never loses work.

## Trade-offs

| | Pros | Cons |
|-|------|------|
| Kroki remote | Single unified API, zero local deps, supports 20+ formats, self-hostable | Requires internet (unless self-hosted) |
| Local CLI rendering | Offline | Heavy deps (Node.js for Mermaid, Java for PlantUML) |

## Future Enhancements (Out of Scope)

- Support self-hosted Kroki via config (already partially covered by `BLUEPRINT_KROKI_URL`)
- Support local Mermaid CLI (`mmdc`) or PlantUML jar as fallback
- Save rendered image to file path on disk
- Return PDF output format
