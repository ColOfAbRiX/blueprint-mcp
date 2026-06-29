"""Tests for the Kroki-based SVG renderer."""

from unittest.mock import MagicMock, patch

import httpx
import pytest

from blueprint.renderers import (
    RenderError,
    _get_kroki_base_url,
    render_diagram_svg,
)


class TestRenderDiagramSvg:
    """Test render_diagram_svg with mocked HTTP calls."""

    @patch("blueprint.renderers.httpx.post")
    def test_renders_mermaid_svg(self, mock_post: MagicMock):
        """Should POST Mermaid source to Kroki and return SVG bytes."""
        svg_bytes = b'<svg xmlns="http://www.w3.org/2000/svg">...</svg>'
        mock_post.return_value = MagicMock(status_code=200, content=svg_bytes)

        result = render_diagram_svg("graph TD\n  A-->B", "mermaid")

        assert result == svg_bytes
        mock_post.assert_called_once_with(
            "https://kroki.io/mermaid/svg",
            content=b"graph TD\n  A-->B",
            headers={"Content-Type": "text/plain"},
            timeout=30.0,
        )

    @patch("blueprint.renderers.httpx.post")
    def test_renders_plantuml_svg(self, mock_post: MagicMock):
        """Should POST PlantUML source to Kroki and return SVG bytes."""
        svg_bytes = b'<svg xmlns="http://www.w3.org/2000/svg">...</svg>'
        mock_post.return_value = MagicMock(status_code=200, content=svg_bytes)

        result = render_diagram_svg("@startuml\nA -> B\n@enduml", "plantuml")

        assert result == svg_bytes
        mock_post.assert_called_once_with(
            "https://kroki.io/plantuml/svg",
            content=b"@startuml\nA -> B\n@enduml",
            headers={"Content-Type": "text/plain"},
            timeout=30.0,
        )

    @patch("blueprint.renderers.httpx.post")
    def test_uses_custom_kroki_url(self, mock_post: MagicMock, monkeypatch):
        """Should use BLUEPRINT_KROKI_URL env var when set."""
        monkeypatch.setenv("BLUEPRINT_KROKI_URL", "https://my-kroki.example.com")
        svg_bytes = b"<svg/>"
        mock_post.return_value = MagicMock(status_code=200, content=svg_bytes)

        render_diagram_svg("graph TD", "mermaid")

        call_url = mock_post.call_args[0][0]
        assert call_url == "https://my-kroki.example.com/mermaid/svg"

    @patch("blueprint.renderers.httpx.post")
    def test_strips_trailing_slash_from_custom_url(self, mock_post: MagicMock, monkeypatch):
        """Should strip trailing slash from BLUEPRINT_KROKI_URL."""
        monkeypatch.setenv("BLUEPRINT_KROKI_URL", "https://my-kroki.example.com/")
        mock_post.return_value = MagicMock(status_code=200, content=b"<svg/>")

        render_diagram_svg("graph TD", "mermaid")

        call_url = mock_post.call_args[0][0]
        assert call_url == "https://my-kroki.example.com/mermaid/svg"

    def test_unsupported_output_format_raises(self):
        """Should raise RenderError for unsupported output formats."""
        with pytest.raises(RenderError, match="Unsupported output format"):
            render_diagram_svg("source", "unknown_format")

    @patch("blueprint.renderers.httpx.post")
    def test_http_error_raises_render_error(self, mock_post: MagicMock):
        """Should raise RenderError on HTTP connection failure."""
        mock_post.side_effect = httpx.ConnectError("Connection refused")

        with pytest.raises(RenderError, match="Failed to connect to Kroki"):
            render_diagram_svg("source", "mermaid")

    @patch("blueprint.renderers.httpx.post")
    def test_non_200_status_raises_render_error(self, mock_post: MagicMock):
        """Should raise RenderError when Kroki returns non-200 status."""
        mock_post.return_value = MagicMock(
            status_code=400,
            text="Invalid diagram syntax",
        )

        with pytest.raises(RenderError, match="Kroki returned HTTP 400"):
            render_diagram_svg("invalid source", "mermaid")


class TestGetKrokiBaseUrl:
    """Test base URL resolution."""

    def test_default_url(self):
        assert _get_kroki_base_url() == "https://kroki.io"

    def test_custom_url(self, monkeypatch):
        monkeypatch.setenv("BLUEPRINT_KROKI_URL", "https://custom.kroki.io")
        assert _get_kroki_base_url() == "https://custom.kroki.io"

    def test_strips_trailing_slash(self, monkeypatch):
        monkeypatch.setenv("BLUEPRINT_KROKI_URL", "https://custom.kroki.io/")
        assert _get_kroki_base_url() == "https://custom.kroki.io"
