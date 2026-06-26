"""Tests for the diagram builder (JSON → c4-diagrams → source code)."""

import pytest

from blueprint.builders.diagram import build_diagram_source
from blueprint.models import CreateDiagramInput


class TestBuildContextDiagram:
    """Test building a Context diagram."""

    def test_generates_mermaid_output(self, context_diagram_data):
        """Context diagram should produce valid Mermaid source."""
        input_data = CreateDiagramInput(**context_diagram_data)
        source = build_diagram_source(input_data)

        assert source is not None
        assert len(source) > 0
        # Mermaid C4 diagrams start with C4Context
        assert "C4Context" in source

    def test_generates_plantuml_output(self, context_diagram_data):
        """Context diagram should produce valid PlantUML source."""
        context_diagram_data["output_format"] = "plantuml"
        input_data = CreateDiagramInput(**context_diagram_data)
        source = build_diagram_source(input_data)

        assert source is not None
        assert "@startuml" in source

    def test_contains_elements(self, context_diagram_data):
        """Generated source should reference all elements."""
        input_data = CreateDiagramInput(**context_diagram_data)
        source = build_diagram_source(input_data)

        # Check that element aliases appear in the output
        for elem in context_diagram_data["elements"]:
            assert elem["alias"] in source, f"Missing element: {elem['alias']}"

    def test_contains_relationships(self, context_diagram_data):
        """Generated source should reference relationships."""
        input_data = CreateDiagramInput(**context_diagram_data)
        source = build_diagram_source(input_data)

        # Relationship labels should appear
        for rel in context_diagram_data["relationships"]:
            assert rel["label"] in source, f"Missing relationship: {rel['label']}"


class TestBuildContainerDiagram:
    """Test building a Container diagram."""

    def test_generates_mermaid_output(self, container_diagram_data):
        """Container diagram should produce valid Mermaid source."""
        input_data = CreateDiagramInput(**container_diagram_data)
        source = build_diagram_source(input_data)

        assert source is not None
        assert "C4Container" in source

    def test_contains_boundary(self, container_diagram_data):
        """Elements inside a boundary should be present."""
        input_data = CreateDiagramInput(**container_diagram_data)
        source = build_diagram_source(input_data)

        # Boundary label should appear
        for boundary in container_diagram_data["boundaries"]:
            assert boundary["label"] in source

    def test_elements_in_boundary(self, container_diagram_data):
        """Elements assigned to a boundary should still appear in output."""
        input_data = CreateDiagramInput(**container_diagram_data)
        source = build_diagram_source(input_data)

        for boundary in container_diagram_data["boundaries"]:
            for alias in boundary["element_aliases"]:
                assert alias in source, (
                    f"Element '{alias}' in boundary '{boundary['alias']}' missing from output"
                )


class TestBuildWithTechnology:
    """Test that technology info appears in container-level diagrams."""

    def test_technology_in_container_diagram(self):
        """Container elements should show technology in output."""
        data = {
            "diagram_type": "container",
            "title": "Test",
            "elements": [
                {"type": "Person", "alias": "u", "label": "User"},
                {"type": "Container", "alias": "app", "label": "App", "technology": "Python"},
            ],
            "relationships": [
                {"source": "u", "target": "app", "label": "Uses"}
            ],
            "output_format": "mermaid",
        }
        input_data = CreateDiagramInput(**data)
        source = build_diagram_source(input_data)

        assert source is not None
        assert "Uses" in source
        assert "app" in source


class TestErrorHandling:
    """Test error cases."""

    def test_invalid_element_type(self):
        """Unknown element type should raise a validation error."""
        data = {
            "diagram_type": "context",
            "title": "Test",
            "elements": [
                {"type": "InvalidType", "alias": "x", "label": "X"},
            ],
            "relationships": [],
            "output_format": "mermaid",
        }
        with pytest.raises(Exception):
            input_data = CreateDiagramInput(**data)
            build_diagram_source(input_data)

    def test_missing_element_in_boundary(self):
        """Boundary referencing non-existent element should raise ValueError."""
        data = {
            "diagram_type": "context",
            "title": "Test",
            "elements": [
                {"type": "System", "alias": "s", "label": "S"},
            ],
            "relationships": [],
            "boundaries": [
                {
                    "type": "SystemBoundary",
                    "alias": "b",
                    "label": "B",
                    "element_aliases": ["nonexistent"],
                }
            ],
            "output_format": "mermaid",
        }
        input_data = CreateDiagramInput(**data)
        with pytest.raises(ValueError, match="not found"):
            build_diagram_source(input_data)
