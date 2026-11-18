"""Regression coverage for configuration, CLI, and graph rendering."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.config import load_settings
from src.graph import traverse
from src.repository import test_graph as read_test_graph
from src.visualize import save_svg, to_dot

ROOT = Path(__file__).resolve().parents[1]


class EndToEndTests(unittest.TestCase):
    def test_default_config(self):
        settings = load_settings(str(ROOT / "config.ini"))
        self.assertEqual(settings.package, "A")
        self.assertTrue(settings.test_mode)

    def test_three_root_examples(self):
        graph = read_test_graph(str(ROOT / "examples/test_repository.txt"))
        expected = {
            "A": {"A", "B", "C", "D", "E", "F"},
            "G": {"A", "B", "C", "D", "E", "F", "G", "H"},
            "I": {"I"},
        }
        for package, nodes in expected.items():
            with self.subTest(package=package):
                self.assertEqual(set(traverse(graph, package)), nodes)

    def test_cli_direct(self):
        result = subprocess.run(
            [sys.executable, "-m", "src.main", "--config", "config.ini",
             "--action", "direct"], cwd=ROOT, capture_output=True,
            text=True, check=True)
        self.assertEqual(result.stdout.splitlines(), ["B", "C"])

    @unittest.skipUnless(shutil.which("dot"), "Graphviz dot not installed")
    def test_svg_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "graph.svg"
            save_svg(to_dot({"A": ["B"], "B": []}), str(output))
            self.assertIn("<svg", output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
