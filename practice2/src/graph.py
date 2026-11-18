"""Recursive depth-first search and reverse dependency analysis."""


def traverse(graph: dict[str, list[str]], root: str) -> dict[str, list[str]]:
    """Build reachable dependency subgraph using recursive DFS."""
    if root not in graph:
        raise ValueError(f"Package {root} not found")
    result = {}
    visited = set()

    def visit(name: str) -> None:
        """Visit each package once to handle dependency cycles."""
        if name in visited:
            return
        visited.add(name)
        children = graph.get(name, [])
        result[name] = children.copy()
        for child in children:
            visit(child)

    visit(root)
    return result


def reverse_dependencies(
    graph: dict[str, list[str]], target: str
) -> list[str]:
    """Find all packages transitively depending on the target using DFS."""
    if target not in graph:
        raise ValueError(f"Package {target} not found")
    matches = []
    for root in graph:
        if root == target:
            continue
        reachable = traverse(graph, root)
        if target in reachable:
            matches.append(root)
    return sorted(matches)
