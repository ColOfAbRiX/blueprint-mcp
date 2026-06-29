"""Remote diagram rendering via Kroki (https://kroki.io).

Kroki is a free, open-source service that renders 20+ diagram languages
(Mermaid, PlantUML, Structurizr, etc.) through a unified HTTP API.

The base URL can be overridden via the BLUEPRINT_KROKI_URL environment
variable for self-hosted instances.
"""

from __future__ import annotations

import os

import httpx

# Default Kroki public instance; override with BLUEPRINT_KROKI_URL env var
_DEFAULT_KROKI_URL = "https://kroki.io"

# Map our output_format values to Kroki diagram type slugs
_FORMAT_TO_KROKI_TYPE: dict[str, str] = {
    "mermaid": "mermaid",
    "plantuml": "plantuml",
    "structurizr": "structurizr",
}


class RenderError(Exception):
    """Raised when remote rendering fails."""


def _get_kroki_base_url() -> str:
    """Return the Kroki base URL (no trailing slash)."""
    return os.environ.get("BLUEPRINT_KROKI_URL", _DEFAULT_KROKI_URL).rstrip("/")


def render_diagram_svg(
    source: str,
    output_format: str,
) -> bytes:
    """Render a diagram source string to SVG via Kroki.

    Args:
        source: Diagram source code (Mermaid or PlantUML).
        output_format: The diagram language — ``"mermaid"`` or ``"plantuml"``.

    Returns:
        Raw SVG bytes.

    Raises:
        RenderError: If the Kroki request fails or returns an error status.
    """
    kroki_type = _FORMAT_TO_KROKI_TYPE.get(output_format)
    if kroki_type is None:
        raise RenderError(
            f"Unsupported output format for rendering: {output_format!r}. "
            f"Supported: {', '.join(_FORMAT_TO_KROKI_TYPE)}"
        )

    base_url = _get_kroki_base_url()
    url = f"{base_url}/{kroki_type}/svg"

    try:
        response = httpx.post(
            url,
            content=source.encode("utf-8"),
            headers={"Content-Type": "text/plain"},
            timeout=30.0,
        )
    except httpx.HTTPError as exc:
        raise RenderError(
            f"Failed to connect to Kroki at {base_url}: {exc}"
        ) from exc

    if response.status_code != 200:
        raise RenderError(
            f"Kroki returned HTTP {response.status_code} for {kroki_type}/svg. "
            f"Response: {response.text[:200]}"
        )

    return response.content
