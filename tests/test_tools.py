"""Tests for MCP tool registration and basic functionality."""

import json

from blueprint.tools.create import create_c4_diagram, _translate_error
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


class TestErrorTranslation:
    """Test the error translation helper."""

    def test_translates_extra_field_error(self):
        """Should translate 'Extra inputs are not permitted' into clear message."""
        raw_error = (
            "JSON diagram schema validation failed\n"
            "root->SystemContextDiagram->elements[0]->PersonSchema->technology: "
            "Extra inputs are not permitted"
        )
        elements = [{"type": "Person", "alias": "customer", "label": "Customer", "technology": "Browser"}]
        result = _translate_error(raw_error, elements)

        assert "customer" in result
        assert "Person" in result
        assert "technology" in result
        assert "does not accept" in result

    def test_translates_missing_element_error(self):
        """Should translate missing element reference into clear message."""
        raw_error = "Element 'api' was not found"
        elements = [
            {"type": "Person", "alias": "user", "label": "User"},
            {"type": "System", "alias": "app", "label": "App"},
        ]
        result = _translate_error(raw_error, elements)

        assert "api" in result
        assert "not found" in result

    def test_returns_original_when_no_pattern_matches(self):
        """Should return cleaned-up original error when no pattern matches."""
        raw_error = "Some unexpected error format"
        result = _translate_error(raw_error, [])
        assert "Diagram generation failed" in result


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
        """Should return element reference with field rules."""
        result = get_c4_reference("elements")
        assert "Person" in result
        assert "Container" in result
        assert "technology" in result  # field rules mention technology
        assert "do NOT accept" in result  # field rules for context-level elements

    def test_returns_diagrams_reference(self):
        """Should return diagram type reference."""
        result = get_c4_reference("diagrams")
        assert "Context" in result
        assert "Container" in result
        assert "diagram_type value" in result

    def test_returns_relationships_reference(self):
        """Should return relationship reference."""
        result = get_c4_reference("relationships")
        assert "source" in result
        assert "target" in result
        assert "type" in result

    def test_returns_examples_reference(self):
        """Should return example diagrams for each level."""
        result = get_c4_reference("examples")
        assert "Internet Banking System" in result
        assert "context" in result.lower()
        assert "container" in result.lower()
        assert "component" in result.lower()
        # Should contain valid JSON
        assert '"diagram_type"' in result

    def test_returns_specific_example(self):
        """Should include specific example details."""
        result = get_c4_reference("examples")
        assert "customer" in result
        assert "SPA" in result or "Single-Page App" in result
        assert "SystemBoundary" in result

    def test_invalid_topic(self):
        """Should handle unknown topic gracefully."""
        result = get_c4_reference("nonexistent")
        assert "Unknown topic" in result
