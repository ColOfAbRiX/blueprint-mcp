"""Tests for the Structurizr DSL builder."""

from blueprint.builders.structurizr import build_structurizr_source
from blueprint.models import CreateDiagramInput


class TestBuildContextDiagram:
    """Test Structurizr DSL generation for context diagrams."""

    def test_basic_context_diagram(self):
        """Should generate valid Structurizr DSL for a context diagram."""
        input_data = CreateDiagramInput(
            diagram_type="context",
            title="Test System",
            elements=[
                {"type": "Person", "alias": "user", "label": "User", "description": "A user"},
                {"type": "System", "alias": "app", "label": "My App", "description": "The app"},
            ],
            relationships=[
                {"source": "user", "target": "app", "label": "Uses"},
            ],
        )
        dsl = build_structurizr_source(input_data)

        assert "workspace" in dsl
        assert 'person "User" "A user"' in dsl
        assert 'softwareSystem "My App" "The app"' in dsl
        assert "user -> app" in dsl
        assert "systemContext app" in dsl
        assert "include *" in dsl
        assert "autoLayout" in dsl

    def test_external_system(self):
        """Should mark external systems with 'external' keyword."""
        input_data = CreateDiagramInput(
            diagram_type="context",
            title="Test",
            elements=[
                {"type": "System", "alias": "app", "label": "App"},
                {"type": "SystemExt", "alias": "ext", "label": "External Service"},
            ],
            relationships=[],
        )
        dsl = build_structurizr_source(input_data)

        assert "external" in dsl
        assert 'ext = softwareSystem "External Service"' in dsl

    def test_external_person(self):
        """Should mark external persons."""
        input_data = CreateDiagramInput(
            diagram_type="context",
            title="Test",
            elements=[
                {"type": "PersonExt", "alias": "admin", "label": "Admin"},
                {"type": "System", "alias": "app", "label": "App"},
            ],
            relationships=[],
        )
        dsl = build_structurizr_source(input_data)

        assert 'admin = person "Admin" external' in dsl

    def test_database_system(self):
        """Should tag database systems."""
        input_data = CreateDiagramInput(
            diagram_type="context",
            title="Test",
            elements=[
                {"type": "System", "alias": "app", "label": "App"},
                {"type": "SystemDb", "alias": "db", "label": "Database", "description": "Stores data"},
            ],
            relationships=[],
        )
        dsl = build_structurizr_source(input_data)

        assert '"Database"' in dsl

    def test_relationship_with_technology(self):
        """Should include technology in relationships."""
        input_data = CreateDiagramInput(
            diagram_type="context",
            title="Test",
            elements=[
                {"type": "Person", "alias": "user", "label": "User"},
                {"type": "System", "alias": "app", "label": "App"},
            ],
            relationships=[
                {"source": "user", "target": "app", "label": "Uses", "technology": "HTTPS"},
            ],
        )
        dsl = build_structurizr_source(input_data)

        assert '"Uses" "HTTPS"' in dsl


class TestBuildContainerDiagram:
    """Test Structurizr DSL generation for container diagrams."""

    def test_container_diagram(self):
        """Should generate container view with containers inside system."""
        input_data = CreateDiagramInput(
            diagram_type="container",
            title="My System - Containers",
            elements=[
                {"type": "Person", "alias": "user", "label": "User"},
                {"type": "System", "alias": "sys", "label": "System"},
                {"type": "Container", "alias": "web", "label": "Web App", "technology": "React"},
                {"type": "ContainerDb", "alias": "db", "label": "Database", "technology": "PostgreSQL"},
            ],
            relationships=[
                {"source": "user", "target": "web", "label": "Uses"},
                {"source": "web", "target": "db", "label": "Reads"},
            ],
        )
        dsl = build_structurizr_source(input_data)

        assert "container sys" in dsl
        assert 'container "Web App"' in dsl
        assert "React" in dsl
        assert "PostgreSQL" in dsl


class TestBuildComponentDiagram:
    """Test Structurizr DSL generation for component diagrams."""

    def test_component_diagram(self):
        """Should generate component view."""
        input_data = CreateDiagramInput(
            diagram_type="component",
            title="My System - Components",
            elements=[
                {"type": "Container", "alias": "web", "label": "Web App", "technology": "React"},
                {"type": "Component", "alias": "ctrl", "label": "Controller", "technology": "Python"},
                {"type": "Component", "alias": "svc", "label": "Service", "technology": "Python"},
            ],
            relationships=[
                {"source": "ctrl", "target": "svc", "label": "Calls"},
            ],
        )
        dsl = build_structurizr_source(input_data)

        assert "component web" in dsl
        assert 'component "Controller"' in dsl
        assert 'component "Service"' in dsl


class TestBuildDynamicDiagram:
    """Test Structurizr DSL generation for dynamic diagrams."""

    def test_dynamic_diagram(self):
        """Should generate dynamic view with numbered interactions."""
        input_data = CreateDiagramInput(
            diagram_type="dynamic",
            title="Login Flow",
            elements=[
                {"type": "Person", "alias": "user", "label": "User"},
                {"type": "System", "alias": "app", "label": "App"},
            ],
            relationships=[
                {"source": "user", "target": "app", "label": "1. Enters credentials"},
                {"source": "app", "target": "user", "label": "2. Returns token"},
            ],
        )
        dsl = build_structurizr_source(input_data)

        assert "dynamic app" in dsl
        assert "1. Enters credentials" in dsl
        assert "2. Returns token" in dsl


class TestBuildWithBoundaries:
    """Test Structurizr DSL generation with boundaries."""

    def test_boundary_as_group(self):
        """Should wrap boundary elements in a group."""
        input_data = CreateDiagramInput(
            diagram_type="container",
            title="Test",
            elements=[
                {"type": "Person", "alias": "user", "label": "User"},
                {"type": "System", "alias": "sys", "label": "System"},
                {"type": "Container", "alias": "web", "label": "Web"},
                {"type": "Container", "alias": "api", "label": "API"},
            ],
            relationships=[],
            boundaries=[
                {
                    "type": "SystemBoundary",
                    "alias": "sys_b",
                    "label": "System Boundary",
                    "element_aliases": ["web", "api"],
                }
            ],
        )
        dsl = build_structurizr_source(input_data)

        assert 'group "System Boundary"' in dsl
        # Boundary elements should be nested inside the group
        assert 'web = container "Web"' in dsl
        assert 'api = container "API"' in dsl
        # Free-standing elements should be at top level, not in the group
        assert 'user = person "User"' in dsl
        assert 'sys = softwareSystem "System"' in dsl


class TestEscaping:
    """Test string escaping in Structurizr DSL."""

    def test_escapes_quotes_in_label(self):
        """Should escape double quotes in labels."""
        input_data = CreateDiagramInput(
            diagram_type="context",
            title='He said "hello"',
            elements=[
                {"type": "System", "alias": "app", "label": 'App "v2"', "description": "Test"},
            ],
            relationships=[],
        )
        dsl = build_structurizr_source(input_data)

        assert '\\"v2\\"' in dsl
        assert '\\"hello\\"' in dsl
