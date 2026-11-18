"""Unit tests for variant 18, including invalid input and graph cycles."""

import tempfile
import unittest
from pathlib import Path

from src.config import Settings, load_settings, validate
from src.graph import reverse_dependencies, traverse
from src.repository import apt_graph, parse_depends, parse_packages, test_graph
from src.visualize import to_dot


class GraphTests(unittest.TestCase):
    """Verify recursive graph traversal."""

    def test_dfs_cycle(self):
        graph = {"A": ["B"], "B": ["A", "C"], "C": []}
        self.assertEqual(list(traverse(graph, "A")), ["A", "B", "C"])

    def test_reverse_transitive(self):
        graph = {"A": ["B"], "B": ["C"], "C": [], "D": ["A"]}
        self.assertEqual(reverse_dependencies(graph, "C"),
                         ["A", "B", "D"])

    def test_self_cycle(self):
        self.assertEqual(traverse({"I": ["I"]}, "I"), {"I": ["I"]})

    def test_missing_root(self):
        with self.assertRaises(ValueError):
            traverse({"A": []}, "B")

    def test_dot(self):
        self.assertIn('"A" -> "B";', to_dot({"A": ["B"]}))


class RepositoryTests(unittest.TestCase):
    """Verify control file parsing without external package managers."""

    def test_depends(self):
        self.assertEqual(parse_depends("a (>= 1), b | c, d:any"),
                         ["a", "b", "d"])

    def test_package_version(self):
        index = parse_packages("Package: a\nVersion: 1\nDepends: b\n\n"
                               "Package: a\nVersion: 2\nDepends: c\n")
        self.assertEqual(apt_graph(index, "a", "2")["a"], ["c"])
        with self.assertRaises(ValueError):
            apt_graph(index, "a", "3")

    def test_graph_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "graph.txt"
            path.write_text("A: B\nB: A\n", encoding="utf-8")
            self.assertEqual(test_graph(str(path))["A"], ["B"])
            path.write_text("A: lowercase\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                test_graph(str(path))


class ConfigurationTests(unittest.TestCase):
    """Verify configuration file and parameter errors."""

    def test_valid(self):
        # Check a controlled fixture rather than depending on the active config.ini.
        with tempfile.TemporaryDirectory() as tmp:
            config_file = Path(tmp) / "config.ini"
            config_file.write_text(
                "[package]\nname = A\nversion = 1.0\n\n"
                "[repository]\ntest_mode = true\n"
                f"source = {Path('examples/test_repository.txt').resolve()}\n\n"
                "[output]\nsvg = output/test.svg\n",
                encoding="utf-8",
            )
            settings = load_settings(str(config_file))
            self.assertEqual(settings.package, "A")
            self.assertTrue(settings.test_mode)

    def test_missing_config(self):
        with self.assertRaises(ValueError):
            load_settings("no_such_config_file.ini")

    def test_invalid_package(self):
        settings = Settings("a", "1", "examples/test_repository.txt",
                            True, "out.svg")
        with self.assertRaises(ValueError):
            validate(settings)

    def test_invalid_url(self):
        settings = Settings("alpha", "1", "not_a_url", False, "out.svg")
        with self.assertRaises(ValueError):
            validate(settings)

    def test_invalid_svg(self):
        settings = Settings("A", "1", "examples/test_repository.txt",
                            True, "out.png")
        with self.assertRaises(ValueError):
            validate(settings)


if __name__ == "__main__":
    unittest.main()
