"""Graphviz DOT generation and SVG rendering."""

import subprocess
from pathlib import Path


def to_dot(graph: dict[str, list[str]]) -> str:
    """Convert the adjacency list to a safe DOT description."""
    names = set(graph)
    names.update(dep for children in graph.values() for dep in children)
    lines = ["digraph Dependencies {", '  rankdir="LR";']
    lines.append('  node [shape="box", style="rounded"];')
    for name in sorted(names):
        lines.append(f'  "{escape(name)}";')
    for parent in sorted(graph):
        for dep in graph[parent]:
            lines.append(f'  "{escape(parent)}" -> "{escape(dep)}";')
    return "\n".join([*lines, "}", ""])


def escape(value: str) -> str:
    """Escape Graphviz quoted identifiers."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def save_svg(dot: str, output: str) -> None:
    """Render DOT into SVG using the graphviz dot executable."""
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = subprocess.run(
            ["dot", "-Tsvg", "-o", str(path)],
            input=dot, text=True, capture_output=True, check=False
        )
    except FileNotFoundError as error:
        raise RuntimeError("Install Graphviz (dot) for SVG output") from error
    if result.returncode:
        raise RuntimeError(f"Graphviz failed: {result.stderr.strip()}")
