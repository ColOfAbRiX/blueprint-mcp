"""Generate all 4 C4 diagram types for Blueprint as PNG images.

Run: python scripts/test_all_diagrams.py
Outputs PNG files to diagrams/ directory.
"""

import base64
import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from blueprint.tools.create import create_c4_diagram

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "diagrams"
OUTPUT_DIR.mkdir(exist_ok=True)


def generate(name, title, elements, relationships, boundaries=None):
    """Generate a diagram, save source and PNG, print result."""
    print(f"Generating {name}...")
    result = create_c4_diagram(
        diagram_type=name if name != "dynamic" else "dynamic",
        title=title,
        elements=elements,
        relationships=relationships,
        boundaries=boundaries or [],
        output_format="mermaid",
        render_image=True,
        image_format="png",
    )
    if isinstance(result, list) and len(result) == 2:
        source = result[0]
        image = result[1]
        (OUTPUT_DIR / f"{name}.mmd").write_text(source, encoding="utf-8")
        img_bytes = base64.b64decode(image.data) if isinstance(image.data, str) else image.data
        (OUTPUT_DIR / f"{name}.png").write_bytes(img_bytes)
        print(f"  [OK] {name}.png ({len(img_bytes)} bytes)")
    else:
        print(f"  [FAIL] {str(result)[:200]}")


# 1. CONTEXT
generate(
    "context",
    "Blueprint - System Context",
    [
        {"type": "Person", "alias": "developer", "label": "Developer", "description": "Uses an AI assistant to create architecture diagrams"},
        {"type": "Person", "alias": "architect", "label": "Architect", "description": "Reviews and maintains architecture documentation"},
        {"type": "System", "alias": "blueprint", "label": "Blueprint", "description": "MCP server that generates C4 architecture diagrams"},
        {"type": "SystemExt", "alias": "mcp_client", "label": "MCP Client", "description": "AI assistant that communicates via MCP protocol"},
        {"type": "SystemExt", "alias": "kroki", "label": "Kroki", "description": "Free diagram rendering service"},
    ],
    [
        {"source": "developer", "target": "mcp_client", "label": "Describes architecture"},
        {"source": "mcp_client", "target": "blueprint", "label": "Calls tools via MCP", "technology": "stdio/SSE"},
        {"source": "architect", "target": "mcp_client", "label": "Reviews diagrams"},
        {"source": "blueprint", "target": "kroki", "label": "Renders images", "technology": "HTTPS"},
    ],
)

# 2. CONTAINER
generate(
    "container",
    "Blueprint - Containers",
    [
        {"type": "Person", "alias": "developer", "label": "Developer"},
        {"type": "SystemExt", "alias": "mcp_client", "label": "MCP Client"},
        {"type": "System", "alias": "blueprint", "label": "Blueprint"},
        {"type": "Container", "alias": "server", "label": "MCP Server", "technology": "Python, FastMCP"},
        {"type": "Container", "alias": "tools", "label": "Tools Layer", "technology": "Python"},
        {"type": "Container", "alias": "builders", "label": "Builders", "technology": "Python, c4-diagrams"},
        {"type": "Container", "alias": "renderer", "label": "Renderer", "technology": "Python, httpx"},
        {"type": "ContainerDb", "alias": "models", "label": "Data Models", "technology": "Pydantic"},
        {"type": "SystemExt", "alias": "kroki", "label": "Kroki"},
    ],
    [
        {"source": "developer", "target": "mcp_client", "label": "Describes architecture"},
        {"source": "mcp_client", "target": "server", "label": "MCP protocol", "technology": "stdio/SSE"},
        {"source": "server", "target": "tools", "label": "Delegates to"},
        {"source": "tools", "target": "builders", "label": "Generates source code"},
        {"source": "tools", "target": "renderer", "label": "Renders images"},
        {"source": "tools", "target": "models", "label": "Validates I/O"},
        {"source": "builders", "target": "models", "label": "Reads schemas"},
        {"source": "renderer", "target": "kroki", "label": "POST diagram source", "technology": "HTTPS"},
    ],
    [
        {
            "type": "SystemBoundary",
            "alias": "blueprint_boundary",
            "label": "Blueprint",
            "element_aliases": ["server", "tools", "builders", "renderer", "models"],
        }
    ],
)

# 3. COMPONENT
generate(
    "component",
    "Blueprint - Components",
    [
        {"type": "Container", "alias": "server", "label": "MCP Server", "technology": "FastMCP"},
        {"type": "Component", "alias": "create_tool", "label": "create_c4_diagram", "technology": "Python"},
        {"type": "Component", "alias": "scan_tool", "label": "scan_codebase", "technology": "Python"},
        {"type": "Component", "alias": "ref_tool", "label": "get_c4_reference", "technology": "Python"},
        {"type": "Component", "alias": "diagram_builder", "label": "diagram.py", "technology": "c4-diagrams"},
        {"type": "Component", "alias": "renderer_comp", "label": "renderers.py", "technology": "httpx"},
        {"type": "Component", "alias": "error_tx", "label": "Error Translator", "technology": "Python"},
        {"type": "Component", "alias": "models_comp", "label": "models.py", "technology": "Pydantic"},
        {"type": "ContainerExt", "alias": "c4_lib", "label": "c4-diagrams"},
        {"type": "ContainerExt", "alias": "kroki", "label": "Kroki"},
    ],
    [
        {"source": "server", "target": "create_tool", "label": "Registers"},
        {"source": "server", "target": "scan_tool", "label": "Registers"},
        {"source": "server", "target": "ref_tool", "label": "Registers"},
        {"source": "create_tool", "target": "diagram_builder", "label": "Generates source"},
        {"source": "create_tool", "target": "renderer_comp", "label": "Renders image"},
        {"source": "create_tool", "target": "error_tx", "label": "On error"},
        {"source": "create_tool", "target": "models_comp", "label": "Validates input"},
        {"source": "diagram_builder", "target": "c4_lib", "label": "Uses"},
        {"source": "diagram_builder", "target": "models_comp", "label": "Reads schemas"},
        {"source": "renderer_comp", "target": "kroki", "label": "POST source", "technology": "HTTPS"},
    ],
    [
        {
            "type": "ContainerBoundary",
            "alias": "server_boundary",
            "label": "MCP Server",
            "element_aliases": ["create_tool", "scan_tool", "ref_tool", "diagram_builder", "renderer_comp", "error_tx", "models_comp"],
        }
    ],
)

# 4. DYNAMIC
generate(
    "dynamic",
    "Blueprint - Rendering Flow",
    [
        {"type": "Person", "alias": "developer", "label": "Developer", "description": "Describes architecture to AI assistant"},
        {"type": "Container", "alias": "mcp_client", "label": "MCP Client", "description": "AI assistant", "technology": "MCP SDK"},
        {"type": "Container", "alias": "server", "label": "Blueprint Server", "description": "MCP server", "technology": "Python, FastMCP"},
        {"type": "Container", "alias": "builder", "label": "Diagram Builder", "description": "Generates source code", "technology": "c4-diagrams"},
        {"type": "Container", "alias": "renderer", "label": "Kroki Renderer", "description": "Renders to PNG", "technology": "httpx"},
        {"type": "SystemExt", "alias": "kroki", "label": "Kroki", "description": "Remote rendering service"},
    ],
    [
        {"source": "developer", "target": "mcp_client", "label": "1. Describe system"},
        {"source": "mcp_client", "target": "server", "label": "2. Call create_c4_diagram", "technology": "MCP/stdio"},
        {"source": "server", "target": "builder", "label": "3. Generate Mermaid source"},
        {"source": "server", "target": "renderer", "label": "4. Request image render"},
        {"source": "renderer", "target": "kroki", "label": "5. POST source code", "technology": "HTTPS"},
        {"source": "kroki", "target": "renderer", "label": "6. Return PNG bytes"},
        {"source": "renderer", "target": "server", "label": "7. Return image"},
        {"source": "server", "target": "mcp_client", "label": "8. Return source + image", "technology": "MCP/stdio"},
    ],
)

print(f"\nDone! Files saved to {OUTPUT_DIR}")
