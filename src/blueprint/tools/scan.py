"""scan_codebase MCP tool — returns a structural overview of a project."""

from __future__ import annotations

import json
import os
from pathlib import Path


# Language detection by file extension
EXTENSION_LANGUAGE_MAP: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "javascript",
    ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".cs": "csharp",
    ".cpp": "cpp",
    ".c": "c",
    ".h": "c",
    ".hpp": "cpp",
    ".php": "php",
    ".swift": "swift",
    ".kt": "kotlin",
    ".scala": "scala",
    ".ex": "elixir",
    ".exs": "elixir",
    ".erl": "erlang",
}

# Dependency manifest files
DEPENDENCY_MANIFESTS: dict[str, dict] = {
    "pyproject.toml": {"language": "python", "parser": "toml"},
    "requirements.txt": {"language": "python", "parser": "requirements"},
    "setup.py": {"language": "python", "parser": "setup"},
    "package.json": {"language": "javascript", "parser": "json"},
    "go.mod": {"language": "go", "parser": "gomod"},
    "pom.xml": {"language": "java", "parser": "xml"},
    "build.gradle": {"language": "java", "parser": "gradle"},
    "Cargo.toml": {"language": "rust", "parser": "toml"},
    "Gemfile": {"language": "ruby", "parser": "gemfile"},
    "composer.json": {"language": "php", "parser": "json"},
}

# Framework detection patterns
FRAMEWORK_PATTERNS: dict[str, str] = {
    "fastapi": "fastapi",
    "flask": "flask",
    "django": "django",
    "express": "express",
    "next": "nextjs",
    "nuxt": "nuxtjs",
    "spring": "spring",
    "rails": "rails",
    "gin": "gin",
    "actix": "actix",
    "rocket": "rocket",
}

# Entry point patterns
ENTRY_POINT_NAMES = {
    "main.py", "app.py", "server.py", "manage.py", "cli.py",
    "index.js", "index.ts", "main.js", "main.ts", "server.js",
    "main.go", "cmd/main.go",
    "Main.java", "Application.java",
    "main.rs", "lib.rs",
}

# Config file patterns
CONFIG_PATTERNS = {
    "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
    ".env", ".env.example", ".env.local",
    "Makefile", "Justfile",
    "nginx.conf", "Caddyfile",
    "terraform.tf", "main.tf",
    "k8s", "kubernetes",
}


def scan_codebase(project_path: str, max_depth: int = 3) -> str:
    """Scan a project directory and return a structural overview.

    Returns JSON with: project name, detected language/framework,
    directory tree, dependencies, entry points, and config files.
    Does NOT interpret code — that's the LLM's job.
    """
    root = Path(project_path).resolve()
    if not root.is_dir():
        return json.dumps({"error": f"Path is not a directory: {project_path}"})

    result: dict = {
        "project_name": root.name,
        "detected_language": "unknown",
        "detected_framework": "unknown",
        "directory_tree": "",
        "dependencies": {"direct": [], "source": ""},
        "entry_points": [],
        "config_files": [],
        "readme_summary": "",
    }

    # Collect file statistics for language detection
    language_counts: dict[str, int] = {}
    all_files: list[Path] = []
    manifest_files: list[Path] = []
    config_files: list[Path] = []
    entry_points: list[str] = []

    for current_depth, (dirpath, dirnames, filenames) in enumerate(
        os.walk(root)
    ):
        # Respect max_depth
        rel_dir = Path(dirpath).relative_to(root)
        depth = len(rel_dir.parts) if str(rel_dir) != "." else 0
        if depth >= max_depth:
            dirnames.clear()
            continue

        # Skip hidden directories and common non-source dirs
        dirnames[:] = [
            d for d in dirnames
            if not d.startswith(".")
            and d not in {
                "node_modules", "__pycache__", ".git", ".venv", "venv",
                "env", ".env", "dist", "build", "target", "vendor",
                ".tox", ".mypy_cache", ".pytest_cache", "egg-info",
            }
        ]

        for filename in filenames:
            filepath = Path(dirpath) / filename
            all_files.append(filepath)

            # Language detection
            ext = filepath.suffix.lower()
            if ext in EXTENSION_LANGUAGE_MAP:
                lang = EXTENSION_LANGUAGE_MAP[ext]
                language_counts[lang] = language_counts.get(lang, 0) + 1

            # Dependency manifests
            if filename in DEPENDENCY_MANIFESTS:
                manifest_files.append(filepath)

            # Entry points
            if filename in ENTRY_POINT_NAMES:
                entry_points.append(str(filepath.relative_to(root)))

            # Config files
            if filename in CONFIG_PATTERNS:
                config_files.append(str(filepath.relative_to(root)))

    # Detect primary language
    if language_counts:
        result["detected_language"] = max(language_counts, key=language_counts.get)

    # Parse dependencies from manifests
    deps, source_file = _parse_dependencies(root, manifest_files)
    result["dependencies"] = {"direct": deps, "source": source_file}

    # Detect framework
    result["detected_framework"] = _detect_framework(root, manifest_files, deps)

    # Build directory tree
    result["directory_tree"] = _build_tree(root, max_depth)

    # Entry points and config files
    result["entry_points"] = entry_points
    result["config_files"] = config_files

    # README summary
    result["readme_summary"] = _get_readme_summary(root)

    return json.dumps(result, indent=2)


def _parse_dependencies(
    root: Path, manifests: list[Path]
) -> tuple[list[str], str]:
    """Extract dependency names from manifest files."""
    deps: list[str] = []
    source = ""

    for manifest in manifests:
        name = manifest.name
        rel = str(manifest.relative_to(root))
        source = rel

        try:
            content = manifest.read_text(encoding="utf-8")
        except Exception:
            continue

        if name == "pyproject.toml":
            # Simple extraction of [project] dependencies
            deps.extend(_parse_pyproject_deps(content))
        elif name == "requirements.txt":
            deps.extend(_parse_requirements(content))
        elif name == "package.json":
            deps.extend(_parse_package_json(content))
        elif name == "go.mod":
            deps.extend(_parse_go_mod(content))
        elif name == "Cargo.toml":
            deps.extend(_parse_cargo_toml(content))

    return deps, source


def _parse_pyproject_deps(content: str) -> list[str]:
    """Extract dependencies from pyproject.toml (simple text parsing)."""
    import re

    deps: list[str] = []
    in_deps = False

    for line in content.splitlines():
        stripped = line.strip()

        # Detect start of dependencies (single-line or multi-line)
        if re.match(r'dependencies\s*=\s*\[', stripped):
            # Check if it's a single-line array: dependencies = ["pkg1", "pkg2"]
            if "]" in stripped:
                # Extract all quoted strings from the line
                for match in re.finditer(r'["\']([^"\']+)["\']', stripped):
                    dep = match.group(1)
                    name = dep.split(">=")[0].split("<=")[0].split("==")[0].split("~=")[0].split("!=")[0].split("[")[0].strip()
                    if name:
                        deps.append(name)
            else:
                in_deps = True
            continue

        if in_deps:
            if stripped.startswith("]"):
                in_deps = False
                continue
            # Skip non-dependency lines (other keys)
            if stripped and not stripped.startswith('"') and not stripped.startswith("'") and "=" in stripped:
                continue
            # Extract package name
            dep = stripped.strip('",\' ')
            if dep:
                name = dep.split(">=")[0].split("<=")[0].split("==")[0].split("~=")[0].split("!=")[0].split("[")[0].strip()
                if name:
                    deps.append(name)

    return deps


def _parse_requirements(content: str) -> list[str]:
    """Extract package names from requirements.txt."""
    deps = []
    for line in content.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and not line.startswith("-"):
            name = line.split(">=")[0].split("<=")[0].split("==")[0].split("~=")[0].split("!=")[0].strip()
            if name:
                deps.append(name)
    return deps


def _parse_package_json(content: str) -> list[str]:
    """Extract dependency names from package.json."""
    try:
        data = json.loads(content)
        deps = list(data.get("dependencies", {}).keys())
        deps.extend(data.get("devDependencies", {}).keys())
        return deps
    except json.JSONDecodeError:
        return []


def _parse_go_mod(content: str) -> list[str]:
    """Extract module dependencies from go.mod."""
    deps = []
    in_require = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("require ("):
            in_require = True
            continue
        if in_require:
            if stripped == ")":
                in_require = False
                continue
            parts = stripped.split()
            if parts:
                deps.append(parts[0])
        elif stripped.startswith("require "):
            parts = stripped.split()
            if len(parts) >= 2:
                deps.append(parts[1])
    return deps


def _parse_cargo_toml(content: str) -> list[str]:
    """Extract dependency names from Cargo.toml (simple text parsing)."""
    deps = []
    in_deps = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped in ("[dependencies]", "[dev-dependencies]"):
            in_deps = True
            continue
        if in_deps:
            if stripped.startswith("["):
                in_deps = False
                continue
            if "=" in stripped:
                name = stripped.split("=")[0].strip()
                if name:
                    deps.append(name)
    return deps


def _detect_framework(
    root: Path, manifests: list[Path], deps: list[str]
) -> str:
    """Detect framework from dependencies or config files."""
    # Check dependencies for framework patterns
    for dep in deps:
        dep_lower = dep.lower()
        for pattern, framework in FRAMEWORK_PATTERNS.items():
            if pattern in dep_lower:
                return framework

    # Check for framework-specific files
    framework_files = {
        "manage.py": "django",
        "next.config.js": "nextjs",
        "next.config.ts": "nextjs",
        "nuxt.config.js": "nuxtjs",
        "nuxt.config.ts": "nuxtjs",
        "angular.json": "angular",
        "vue.config.js": "vue",
        "svelte.config.js": "svelte",
    }

    for manifest in manifests:
        parent = manifest.parent
        for fname, framework in framework_files.items():
            if (parent / fname).exists():
                return framework

    return "unknown"


def _build_tree(root: Path, max_depth: int) -> str:
    """Build a text representation of the directory tree."""
    lines: list[str] = []
    _walk_tree(root, root, max_depth, 0, lines)
    return "\n".join(lines)


def _walk_tree(
    root: Path, current: Path, max_depth: int, depth: int, lines: list[str]
) -> None:
    """Recursively build directory tree lines."""
    if depth >= max_depth:
        return

    skip_dirs = {
        "node_modules", "__pycache__", ".git", ".venv", "venv",
        "env", "dist", "build", "target", "vendor", ".tox",
        ".mypy_cache", ".pytest_cache",
    }

    try:
        entries = sorted(current.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        return

    for entry in entries:
        if entry.name.startswith(".") or entry.name in skip_dirs:
            continue

        rel = entry.relative_to(root)
        indent = "  " * depth

        if entry.is_dir():
            lines.append(f"{indent}{entry.name}/")
            _walk_tree(root, entry, max_depth, depth + 1, lines)
        else:
            lines.append(f"{indent}{entry.name}")


def _get_readme_summary(root: Path) -> str:
    """Read the first 500 chars of README if present."""
    for name in ("README.md", "README.rst", "README.txt", "README"):
        readme = root / name
        if readme.exists():
            try:
                content = readme.read_text(encoding="utf-8")
                return content[:500]
            except Exception:
                pass
    return ""
