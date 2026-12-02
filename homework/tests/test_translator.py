"""Tests of syntax, constant evaluation and command-line behavior."""

import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from translator import ConfigError, translate


def decoded(source):
    """Translate and verify that the output is valid TOML."""
    return tomllib.loads(translate(source))


class TranslatorTests(unittest.TestCase):
    """Verify each language construct and representative invalid input."""

    def test_numbers(self):
        self.assertEqual(decoded("{A=0b0,B=0B101,C=0b001}"),
                         {"A": 0, "B": 5, "C": 1})

    def test_comments(self):
        self.assertEqual(decoded("' hello\n{A=0b1 ' end\n}"), {"A": 1})

    def test_array(self):
        self.assertEqual(decoded("(list 0b1 0b10)"), {"VALUE": [1, 2]})

    def test_empty(self):
        self.assertEqual(decoded("{A=(list),B={}}"), {"A": [], "B": {}})

    def test_nested(self):
        source = "{A=(list (list 0b1) {B={C=0b10}} 0b11)}"
        expected = {"A": [[1], {"B": {"C": 2}}, 3]}
        self.assertEqual(decoded(source), expected)

    def test_constants(self):
        source = "(def A 0b11); (def B $[A]); {C=$[B]}"
        self.assertEqual(decoded(source), {"C": 3})

    def test_composite_constants(self):
        source = "(def A (list 0b1)); (def B {C=$[A]}); $[B]"
        self.assertEqual(decoded(source), {"C": [1]})

    def test_root_number(self):
        self.assertEqual(decoded("0b101"), {"VALUE": 5})

    def test_trailing_comma(self):
        self.assertEqual(decoded("{A=0b1,}"), {"A": 1})

    def test_bad_syntax(self):
        cases = ["", "42", "0b102", "0b1X", "{abc=0b1}", "{A1=0b1}",
                 "{A=0b1 B=0b0}", "(list 0b1, 0b0)", "{A=0b1",
                 "(def A 0b1) {B=$[A]}", "{A=\"text\"}", "0b1 0b0",
                 "(list0b1)", "(defA 0b1); $[A]"]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "Синтаксическая"):
                    translate(source)

    def test_semantic_errors(self):
        cases = ["$[MISSING]", "{A=0b1,A=0b0}",
                 "(def A 0b1); (def A 0b0); $[A]",
                 "(def A $[B]); (def B 0b1); $[A]"]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaises(ConfigError):
                    translate(source)

    def test_isolated_constants(self):
        decoded("(def A 0b1); $[A]")
        with self.assertRaises(ConfigError):
            decoded("$[A]")

    def test_examples(self):
        for path in (ROOT / "examples").glob("*.cfg"):
            with self.subTest(path=path):
                self.assertTrue(decoded(path.read_text(encoding="utf-8")))

    def test_cli(self):
        command = [sys.executable, str(ROOT / "src" / "main.py")]
        result = subprocess.run(command, input="{A=0b1}", text=True,
                                capture_output=True, check=True)
        self.assertEqual(tomllib.loads(result.stdout), {"A": 1})
        self.assertEqual(result.stderr, "")
        result = subprocess.run(command, input="bad", text=True,
                                capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Синтаксическая ошибка", result.stderr)


if __name__ == "__main__":
    unittest.main()
