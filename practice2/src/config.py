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
    validate_svg(settings.svg)
    if settings.test_mode:
        validate_test_source(settings)
    else:
        validate_real_source(settings.source)


def validate_svg(svg: str) -> None:
    """Check the name of the SVG output file."""
    if Path(svg).suffix.lower() != ".svg":
        raise ValueError("Output filename must have the .svg extension")
    if not Path(svg).name:
        raise ValueError("SVG output filename must not be empty")


def validate_test_source(settings: Settings) -> None:
    """Check the package name and file of the test repository."""
    name = settings.package
    if not (name.isascii() and name.isalpha() and name.isupper()):
        raise ValueError("Test package must use uppercase Latin letters")
    if not Path(settings.source).is_file():
        raise ValueError("Test repository file does not exist")


def validate_real_source(source: str) -> None:
    """Check the URL of a real repository."""
    if urlparse(source).scheme not in {"http", "https", "file"}:
        raise ValueError("Use a URL: http://, https:// or file://")
