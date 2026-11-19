"""Command line interface of the dependency graph utility."""

import argparse
import sys

from src.config import load_settings
from src.graph import reverse_dependencies, traverse
from src.repository import apt_graph, load_text, parse_packages, test_graph
from src.visualize import save_svg, to_dot


def parser() -> argparse.ArgumentParser:
    """Define command line options."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--config", default="config.ini")
    cli.add_argument("--action", choices=("config", "direct", "graph",
                                         "reverse", "render"),
                     default="render")
    return cli


def load_graph(settings) -> dict:
    """Load the dependency graph from the test file or the repository."""
    if settings.test_mode:
        return test_graph(settings.source)
    index = parse_packages(load_text(settings.source))
    return apt_graph(index, settings.package, settings.version)


def show_direct(graph: dict, root: str) -> None:
    """Print direct dependencies of the package."""
    if root not in graph:
        raise ValueError(f"Package {root} not found")
    print("\n".join(graph[root]) or "(no dependencies)")


def show_reverse(graph: dict, root: str) -> None:
    """Print packages that depend on the given package."""
    print("\n".join(reverse_dependencies(graph, root))
          or "(no reverse dependencies)")


def show_graph(graph: dict, root: str, action: str, svg: str) -> None:
    """Print the graph in DOT format or save it as SVG."""
    dot = to_dot(traverse(graph, root))
    if action == "graph":
        print(dot, end="")
    else:
        save_svg(dot, svg)
        print(f"SVG saved: {svg}")


def execute(action: str, settings) -> None:
    """Run the selected action with the loaded settings."""
    if action == "config":
        for key, value in vars(settings).items():
            print(f"{key} = {value}")
        return
    graph = load_graph(settings)
    root = settings.package
    if action == "direct":
        show_direct(graph, root)
    elif action == "reverse":
        show_reverse(graph, root)
    else:
        show_graph(graph, root, action, settings.svg)


def run() -> int:
    """Load configuration and execute the selected action."""
    args = parser().parse_args()
    try:
        execute(args.action, load_settings(args.config))
        return 0
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(run())
