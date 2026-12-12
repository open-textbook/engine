"""Resolve the current build's book and paths from its config.

The pipeline builds a plain dict through :func:`textbook.pipeline.make_config`, with
the same ``extra`` block every hook reads:

    extra:
      book: gcse-maths
      book_dir: books/gcse-maths
      tier_profile: higher

Hooks read paths through this module rather than guessing from ``__file__``, so a
hook works for any book and a test can drive it with a hand-written config.
"""

from __future__ import annotations

import os
from pathlib import Path

from . import book as books_module
from .book import Book, book_by_id, discover_books, repo_root
from .themes import default_bundle, ordered_bundles


def extra(config) -> dict:
    if config is None:
        return {}
    return dict(config.get("extra") or {})


def book(config) -> Book:
    """The book being built, from ``extra.book``.

    With no config (as in a focused unit test) or no ``extra.book``, fall back to
    the only book in the collection — and fail loudly if that is ambiguous.
    """
    book_id = extra(config).get("book")
    if book_id:
        return book_by_id(book_id)
    books = discover_books()
    if len(books) != 1:
        raise ValueError(
            "config.extra.book is not set and the collection has "
            f"{len(books)} books, so the target is ambiguous"
        )
    return books[0]


def book_dir(config) -> Path:
    raw = extra(config).get("book_dir")
    return repo_root() / raw if raw else book(config).root


def profile(config) -> str:
    """The profile **id** for this build, e.g. ``higher``.

    Not the tier filter: `book.default_profile.tier_filter` is `"H"`, a different
    vocabulary for a different question, so the fallback is the default profile's id.
    """
    current = extra(config).get("tier_profile")
    if current:
        return current
    return book(config).default_profile.id


def proofs_dir(book_: Book) -> str:
    """The reference work's directory, relative to the repository root.

    Empty when there is no reference work, and the hook then falls back to
    discovery — but a build knows, so it says.
    """
    reference = books_module.proof_book()
    return book_.rel(reference.root) if reference else ""


def proofs_base_url() -> str:
    """Where the proof book publishes, so any book can link to it."""
    reference = books_module.proof_book()
    if reference is not None:
        return "/" + reference.deploy_path(reference.default_profile.id)
    from . import external

    return external.proofs_base_url() or "/proofs"


def classmap_base_url() -> str:
    """Where the map of problem classes publishes.

    The same reasoning as the proof book's URL: a class is linked from a page in
    another book, and the two are at different depths, so a relative href would
    resolve against whichever page happened to carry it.
    """
    reference = books_module.map_book()
    if reference is not None:
        return "/" + reference.deploy_path(reference.default_profile.id)
    from . import external

    return external.classes_base_url() or "/numerical-methods"


def from_parts(docs_dir, *, book=None, profile=None, **extra_values) -> dict:
    """Build the hook config in one place.

    **Why a constructor and not a dict literal.** This is the `extra` block every hook
    reads, an engine contract. Tests build it here too, so a hook that starts reading a
    new key cannot pass in production and silently misbehave in a test.

    `book` is optional because a test's docs tree is often a temporary directory; the
    bundle registry is always present because it is global rather than book-specific.
    """
    values: dict = {
        "tier_profile": profile,
        "themes": [bundle.id for bundle in ordered_bundles()],
        "default_theme": default_bundle().id,
        "layouts": books_module.layout_ids(books_module.load_collection()),
        "default_layout": books_module.default_layout(),
        **reference_paths(),
    }
    if book is not None:
        values.update(
            {
                "book": book.id,
                "book_dir": book.rel(book.root),
                "qualification": book.qualification,
                "proofs_dir": proofs_dir(book),
                "proofs_url": proofs_base_url(),
                "classmap_url": classmap_base_url(),
            }
        )
    values.update(extra_values)
    return {"extra": values, "docs_dir": str(docs_dir)}


SOURCES_ROOT_ENV = "TEXTBOOK_SOURCES_ROOT"


def reference_paths() -> dict:
    """Where ``:::source`` and ``:::adr`` read from, as the collection declares it.

    ``sources_root`` is relative to the site root, and ``TEXTBOOK_SOURCES_ROOT``
    overrides it, so a container or a CI job can mount the sources anywhere.
    ``adr_dir`` is relative to the site root or, failing that, the sources root.
    Every value is a string, empty when the collection does not declare it.
    """
    collection = books_module.load_collection()
    site = repo_root()
    override = os.environ.get(SOURCES_ROOT_ENV, "").strip()
    declared = str(collection.get("sources_root") or "").strip()
    sources = ""
    if override:
        sources = str(Path(override).expanduser().resolve())
    elif declared:
        sources = str((site / declared).resolve())
    adr = str(collection.get("adr_dir") or "").strip()
    adr_dir = ""
    if adr:
        candidates = [site / adr] + ([Path(sources) / adr] if sources else [])
        found = next((c for c in candidates if c.is_dir()), candidates[-1])
        adr_dir = str(found.resolve())
    return {
        "sources_root": sources,
        "adr_dir": adr_dir,
        "adr_base_url": str(collection.get("adr_base_url") or "").strip(),
    }


def sources_root(config) -> Path | None:
    value = extra(config).get("sources_root")
    if value is None:
        value = reference_paths()["sources_root"]
    return Path(value) if value else None


def adr_dir(config) -> Path | None:
    value = extra(config).get("adr_dir")
    if value is None:
        value = reference_paths()["adr_dir"]
    return Path(value) if value else None


def adr_base_url(config) -> str:
    value = extra(config).get("adr_base_url")
    if value is None:
        value = reference_paths()["adr_base_url"]
    return str(value or "")


def curriculum_path(config) -> Path:
    return book_dir(config) / book(config).curriculum_name


def banks_dir(config) -> Path:
    return book_dir(config) / book(config).banks_name


def root_prefix(url: str) -> str:
    """The relative path from a page back to the site root: one ``../`` per level.

    Here because two callers need it and neither may import the other: the
    pipeline shapes a page's asset links, and the figure hook writes the loader's
    `src`, and `pipeline` imports `hooks` so the dependency only runs one way.
    """
    depth = len([part for part in url.strip("/").split("/") if part])
    return "../" * depth


def docs_dir(config) -> Path:
    if config is not None and config.get("docs_dir"):
        return Path(config["docs_dir"])
    return book_dir(config) / "docs"
