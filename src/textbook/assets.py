"""Resolve runtime assets across the engine and the site.

The engine ships the design system and a figure kit; a site ships its own figures,
data and any override. Both are copied into the output, and the site wins where a
relative path exists in both.

``resolve`` answers "which file is the one this build means" for a single path.
``directories`` answers "which trees combine" for a directory, engine first, site
second, so a later copy overwrites an earlier one.
"""

from __future__ import annotations

from pathlib import Path

from . import roots


def engine(relative: str | Path) -> Path:
    return roots.engine_root() / relative


def site(relative: str | Path) -> Path:
    return roots.root() / relative


def resolve(relative: str | Path) -> Path | None:
    """The file a logical asset path means: the site's copy, else the engine's."""
    return resolve_from(roots.root(), relative)


def resolve_from(base: Path, relative: str | Path) -> Path | None:
    """The file a path means under ``base``, falling back to the engine's copy."""
    for root in (base, roots.engine_root()):
        candidate = root / relative
        if candidate.exists():
            return candidate
    return None


def resolve_or_engine(relative: str | Path) -> Path:
    """Like :func:`resolve`, but an absent path is reported as the engine's copy.

    Callers that pass the result to a copier with ``missing="fail"`` want the
    engine's path in the error, not ``None``.
    """
    found = resolve(relative)
    return found if found is not None else engine(relative)


def directories(relative: str | Path) -> list[Path]:
    """Existing directories for one logical tree, engine first, site second."""
    return [
        path
        for path in (roots.engine_root() / relative, roots.root() / relative)
        if path.is_dir()
    ]
