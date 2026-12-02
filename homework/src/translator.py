"""Translation of the variant 18 configuration language to TOML."""

from pathlib import Path

import tomlkit
from lark import Lark, Transformer
from lark.exceptions import UnexpectedInput, VisitError

GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark.open(str(GRAMMAR), parser="lalr", maybe_placeholders=False)


class ConfigError(ValueError):
    """Invalid source configuration."""


class Evaluator(Transformer):
    """Convert the parse tree into Python values and resolve constants."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def number(self, items):
        """Convert a binary literal to an integer."""
        return int(items[0], 2)

    def array(self, items):
        """Collect array elements."""
        return list(items)

    def pair(self, items):
        """Return a dictionary key and its value."""
        name, value = items
        return str(name), value

    def dictionary(self, items):
        """Build a dictionary, rejecting duplicate keys."""
        result = {}
        for key, value in items:
            if key in result:
                raise ConfigError(f"Повторный ключ: {key}")
            result[key] = value
        return result

    def definition(self, items):
        """Remember a constant for subsequent expressions."""
        name, value = items
        if name in self.constants:
            raise ConfigError(f"Повторная константа: {name}")
        self.constants[name] = value

    def reference(self, items):
        """Return the value of a previously declared constant."""
        name = items[0]
        if name not in self.constants:
            raise ConfigError(f"Неизвестная константа: {name}")
        return self.constants[name]

    def start(self, items):
        """Return the final configuration rather than declarations."""
        return items[-1]


def parse_config(source):
    """Parse and evaluate the source or raise ConfigError."""
    try:
        return Evaluator().transform(PARSER.parse(source))
    except UnexpectedInput as error:
        context = error.get_context(source).rstrip()
        message = f"Строка {error.line}, столбец {error.column}:\n{context}"
        raise ConfigError(f"Синтаксическая ошибка: {message}") from error
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from error
        raise


def translate(source):
    """Produce TOML; wrap non-dictionary root values under VALUE."""
    value = parse_config(source)
    document = value if isinstance(value, dict) else {"VALUE": value}
    return tomlkit.dumps(document)
