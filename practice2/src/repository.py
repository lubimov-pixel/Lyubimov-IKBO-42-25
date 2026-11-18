"""Read and parse repository package metadata without APT libraries."""

import gzip
import re
from pathlib import Path
from urllib.request import urlopen


DEPENDENCY_NAME = re.compile(r"^([a-zA-Z0-9][a-zA-Z0-9+.-]*)")


def load_text(source: str) -> str:
    """Retrieve a Packages index from a URL or local file URL."""
    with urlopen(source, timeout=25) as response:
        raw = response.read()
    if source.endswith(".gz") or raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    return raw.decode("utf-8", errors="replace")


def parse_control(text: str) -> list[dict[str, str]]:
    """Parse Debian control paragraphs including continuation lines."""
    records = []
    record = {}
    last_key = None
    for line in [*text.splitlines(), ""]:
        if not line.strip():
            if record:
                records.append(record)
            record, last_key = {}, None
        elif line.startswith((" ", "\t")) and last_key:
            record[last_key] += " " + line.strip()
        elif ":" in line:
            key, value = line.split(":", 1)
            record[key] = value.strip()
            last_key = key
    return records


def parse_depends(value: str) -> list[str]:
    """Read package names; select first alternative in each group."""
    result = []
    for clause in value.split(","):
        candidate = clause.strip().split("|", 1)[0].strip()
        match = DEPENDENCY_NAME.match(candidate)
        if match and match.group(1) not in result:
            result.append(match.group(1))
    return result


def parse_packages(text: str) -> dict[tuple[str, str], list[str]]:
    """Build (package, version) -> direct dependencies lookup."""
    result = {}
    for record in parse_control(text):
        name, version = record.get("Package"), record.get("Version")
        if name and version:
            result[(name, version)] = parse_depends(
                record.get("Depends", "")
            )
    return result


def test_graph(filename: str) -> dict[str, list[str]]:
    """Read an uppercase-letter adjacency list from disk."""
    graph = {}
    for line_number, line in enumerate(
        Path(filename).read_text(encoding="utf-8").splitlines(), 1
    ):
        stripped = line.split("#", 1)[0].strip()
        if not stripped:
            continue
        if ":" not in stripped:
            raise ValueError(f"Line {line_number}: expected NAME: ...")
        name, children = stripped.split(":", 1)
        name = name.strip()
        deps = [item.strip() for item in children.split(",")]
        deps = [item for item in deps if item]
        if any(not valid_name(item) for item in [name, *deps]):
            raise ValueError(f"Line {line_number}: uppercase names required")
        if name in graph:
            raise ValueError(f"Line {line_number}: duplicate package {name}")
        graph[name] = deps
    return graph


def valid_name(value: str) -> bool:
    """Check the test repository naming convention."""
    return bool(value) and value.isascii() and value.isalpha() \
        and value.isupper()


def apt_graph(index: dict, name: str, version: str) -> dict[str, list[str]]:
    """Resolve the root exactly and other nodes by index order."""
    if (name, version) not in index:
        raise ValueError(f"Package {name} version {version} not found")
    versions = {}
    for (package, release), deps in index.items():
        versions.setdefault(package, (release, deps))
    graph = {package: deps for package, (_, deps) in versions.items()}
    graph[name] = index[(name, version)]
    return graph
