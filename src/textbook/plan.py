#!/usr/bin/env python3
"""List the book profiles, derived from ``books/*/book.yaml``.

    python -m textbook.plan                     # one row per line, for humans
    python -m textbook.plan --configs           # pipeline build args, one per line
    python -m textbook.plan --generated         # every generated file's path
"""

from __future__ import annotations

import argparse
import sys

from . import roots
from . import scaffold
from .book import discover_books, repo_root


def rows() -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for book in discover_books():
        for profile in book.profiles:
            out.append(
                {
                    "book": book.id,
                    "title": book.title,
                    "profile": profile.id,
                    "name": profile.name,
                    "site_dir": f"site/{book.deploy_path(profile.id)}",
                }
            )
    return out


def generated_paths() -> list[str]:
    """Every file the generators own, relative to the repository root.

    A drift check should look at these and nothing else. Diffing the whole working
    tree conflates "a generator is not reproducible" with "somebody has unsaved
    edits", and the second is not a failure.
    """
    root = repo_root()
    paths = [
        root / "assets" / "stylesheets" / "themes.css",
        root / "assets" / "stylesheets" / "layouts.css",
    ]
    for book in discover_books():
        paths.append(book.root / "CURRICULUM-MAP.md")
        paths.append(book.docs / scaffold.COLOPHON_FILE)
        paths.append(book.docs / "assets" / "stylesheets" / "book.css")
        if book.booklet_name:
            paths.append(book.docs / "assets" / "booklet" / "booklet.json")
    return sorted(str(path.relative_to(root)) for path in paths)


def main() -> int:
    parser = argparse.ArgumentParser(description="List the book profiles.")
    parser.add_argument(
        "--configs",
        action="store_true",
        help="print one pipeline build's arguments per line",
    )
    parser.add_argument(
        "--generated", action="store_true", help="print every generated file's path"
    )
    roots.add_root_argument(parser)
    args = parser.parse_args()
    roots.apply_root(args)

    if args.generated:
        for path in generated_paths():
            print(path)
        return 0

    matrix = rows()
    if args.configs:
        for row in matrix:
            print(f"--book {row['book']} --profile {row['profile']}")
        return 0

    for row in matrix:
        print(f"{row['book']:<14} {row['profile']:<12} {row['site_dir']}")
    print(f"\n{len(matrix)} build(s) across {len({r['book'] for r in matrix})} book(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
