"""Resolve the site root and the engine's own root.

A site is whatever directory holds ``collection.yaml``. The engine no longer lives
inside that site: it is an installed package, so the two roots are separate and
this module is the one place that knows how each is found.

Site root, in order: an explicit ``--root`` (via :func:`set_root`),
``TEXTBOOK_ROOT``, then the nearest ancestor of the current directory that holds
``collection.yaml``. There is no fallback to the engine's own path: a site that
cannot be found is an error, not a guess.

Engine root: ``TEXTBOOK_ENGINE_ROOT``, the data directory inside an installed
wheel, then the source checkout the package is imported from.
"""

from __future__ import annotations

import os
from pathlib import Path

COLLECTION_FILE = "collection.yaml"

_explicit: Path | None = None


class RootNotFound(RuntimeError):
    """Raised when neither a site nor the engine's own files can be found."""


def set_root(path: str | Path | None) -> None:
    """Pin the site root for this process, as ``--root`` does."""
    global _explicit
    _explicit = Path(path).expanduser().resolve() if path else None


def reset_root() -> None:
    """Forget an explicit root. Tests call this between cases."""
    set_root(None)


def root() -> Path:
    """The site root: ``collection.yaml``'s directory."""
    if _explicit is not None:
        return _explicit
    override = os.environ.get("TEXTBOOK_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    here = Path.cwd().resolve()
    for candidate in (here, *here.parents):
        if (candidate / COLLECTION_FILE).is_file():
            return candidate
    raise RootNotFound(
        "no site root: pass --root, set TEXTBOOK_ROOT, or run inside a "
        f"directory tree containing {COLLECTION_FILE}"
    )


def engine_root() -> Path:
    """The directory holding the engine's runtime assets, themes and tools."""
    override = os.environ.get("TEXTBOOK_ENGINE_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    package = Path(__file__).resolve().parent
    bundled = package / "_engine"
    if (bundled / "assets" / "figures" / "kit.js").is_file():
        return bundled
    for candidate in (package, *package.parents):
        if (candidate / "assets" / "figures" / "kit.js").is_file() and (
            candidate / "themes"
        ).is_dir():
            return candidate
    raise RootNotFound(
        "no engine root: set TEXTBOOK_ENGINE_ROOT or install the textbook package "
        "with its runtime assets"
    )


def add_root_argument(parser) -> None:
    """Add the ``--root`` option every module CLI shares."""
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="site root holding collection.yaml (default: discover it)",
    )


def apply_root(args) -> None:
    """Honour ``--root`` from a parsed argument namespace."""
    if getattr(args, "root", None) is not None:
        set_root(args.root)
