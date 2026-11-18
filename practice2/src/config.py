"""INI configuration loading and validation."""

import configparser
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


@dataclass(frozen=True)
class Settings:
    """Validated application settings."""

    package: str
    version: str
    source: str
    test_mode: bool
    svg: str


def load_settings(filename: str) -> Settings:
    """Read application settings from the specified INI file."""
    config = configparser.ConfigParser(interpolation=None)
    if not Path(filename).is_file():
        raise ValueError(f"Configuration file not found: {filename}")
    try:
        with open(filename, encoding="utf-8") as stream:
            config.read_file(stream)
        package = config["package"]["name"].strip()
        version = config["package"]["version"].strip()
        source = config["repository"]["source"].strip()
        test_mode = config["repository"].getboolean("test_mode")
        svg = config["output"]["svg"].strip()
    except (KeyError, ValueError, configparser.Error) as error:
        raise ValueError(f"Invalid INI configuration: {error}") from error
    # Resolve local test data and output relative to the configuration file,
    # not the terminal's current working directory.
    config_dir = Path(filename).resolve().parent
    if test_mode and not Path(source).is_absolute():
        source = str(config_dir / source)
    if not Path(svg).is_absolute():
        svg = str(config_dir / svg)
    settings = Settings(package, version, source, test_mode, svg)
    validate(settings)
    return settings


def validate(settings: Settings) -> None:
    """Reject missing, unsafe or incompatible parameters."""
    if not settings.package:
        raise ValueError("Package name must not be empty")
    if not settings.version:
        raise ValueError("Version must not be empty")
    if not settings.source:
        raise ValueError("Repository source must not be empty")
    if Path(settings.svg).suffix.lower() != ".svg":
        raise ValueError("Output filename must have the .svg extension")
    if not Path(settings.svg).name:
        raise ValueError("SVG output filename must not be empty")
    if settings.test_mode:
        if not settings.package.isalpha() or not settings.package.isupper():
            raise ValueError("Test package must use uppercase Latin letters")
        if not settings.package.isascii():
            raise ValueError("Test package must use uppercase Latin letters")
        if not Path(settings.source).is_file():
            raise ValueError("Test repository file does not exist")
    else:
        parsed = urlparse(settings.source)
        if parsed.scheme not in {"http", "https", "file"}:
            raise ValueError("Use a URL: http://, https:// or file://")
