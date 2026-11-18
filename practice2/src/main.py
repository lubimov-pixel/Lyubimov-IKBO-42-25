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


def run() -> int:
    """Load configuration and execute the selected action."""
    args = parser().parse_args()
    try:
        settings = load_settings(args.config)
        if args.action == "config":
            for key, value in vars(settings).items():
                print(f"{key} = {value}")
            return 0
        if settings.test_mode:
            graph = test_graph(settings.source)
        else:
            index = parse_packages(load_text(settings.source))
            graph = apt_graph(index, settings.package, settings.version)
        root = settings.package
        if args.action == "direct":
            if root not in graph:
                raise ValueError(f"Package {root} not found")
            print("\n".join(graph[root]) or "(no dependencies)")
        elif args.action == "reverse":
            print("\n".join(reverse_dependencies(graph, root))
                  or "(no reverse dependencies)")
        else:
            reachable = traverse(graph, root)
            if args.action == "graph":
                print(to_dot(reachable), end="")
            else:
                dot = to_dot(reachable)
                save_svg(dot, settings.svg)
                print(f"SVG saved: {settings.svg}")
        return 0
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(run())
