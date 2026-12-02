"""Command-line entry point."""

import sys

from translator import ConfigError, translate


def main():
    """Read stdin, write TOML to stdout or report an error to stderr."""
    try:
        result = translate(sys.stdin.read())
    except ConfigError as error:
        print(error, file=sys.stderr)
        return 1
    sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
