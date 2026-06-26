"""Tests for MCP tool registration and basic functionality."""

import json

from blueprint.tools.create import create_c4_diagram
from blueprint.tools.reference import get_c4_reference
from blueprint.tools.scan import scan_codebase


class TestCreateC4DiagramTool:
    """Test the create_c4_diagram tool function."""

    def test_basic_context_diagram(self, context_diagram_data):
        """Tool should return diagram source for valid input."""
        result = create_c4_diagram(**context_diagram_data)
        assert isinstance(result, str)
        assert len(result) > 0
        assert "C4Context" in result

    def test_returns_error_json_for_invalid_input(self):
        """Tool should return error JSON for invalid input."""
        result = create_c4_diagram(
            diagram_type="invalid_type",
            title="Test",
            elements=[],
        )
        parsed = json.loads(result)
        assert "error" in parsed


class TestScanCodebaseTool:
    """Test the scan_codebase tool function."""

    def test_scans_sample_project(self, sample_project):
        """Should detect language and dependencies from sample project."""
        result = scan_codebase(str(sample_project))
        parsed = json.loads(result)

        assert parsed["project_name"] == sample_project.name
        assert parsed["detected_language"] == "python"
        assert parsed["detected_framework"] == "fastapi"
        assert "fastapi" in parsed["dependencies"]["direct"]
        assert len(parsed["entry_points"]) > 0

    def test_returns_readme_summary(self, sample_project):
        """Should include README content."""
        result = scan_codebase(str(sample_project))
        parsed = json.loads(result)
        assert "Sample App" in parsed["readme_summary"]

    def test_returns_directory_tree(self, sample_project):
        """Should include a directory tree."""
        result = scan_codebase(str(sample_project))
        parsed = json.loads(result)
        assert "main.py" in parsed["directory_tree"]
        assert "routes.py" in parsed["directory_tree"]

    def test_invalid_path_returns_error(self):
        """Should return error for non-existent path."""
        result = scan_codebase("/nonexistent/path/12345")
        parsed = json.loads(result)
        assert "error" in parsed


class TestGetC4ReferenceTool:
    """Test the get_c4_reference tool function."""

    def test_returns_all_reference(self):
        """Should return full reference for 'all' topic."""
        result = get_c4_reference("all")
        assert "Person" in result
        assert "Container" in result
        assert "Context" in result

    def test_returns_elements_reference(self):
        """Should return element reference."""
        result = get_c4_reference("elements")
        assert "Person" in result
        assert "Container" in result

    def test_returns_diagrams_reference(self):
        """Should return diagram type reference."""
        result = get_c4_reference("diagrams")
        assert "Context" in result
        assert "Container" in result

    def test_returns_relationships_reference(self):
        """Should return relationship reference."""
        result = get_c4_reference("relationships")
        assert "source" in result
        assert "target" in result

    def test_invalid_topic(self):
        """Should handle unknown topic gracefully."""
        result = get_c4_reference("nonexistent")
        assert "Unknown topic" in result
