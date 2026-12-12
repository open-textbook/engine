"""CLI: verify every problem bank under a path.

    python -m textbook.verify                     # every book's banks
    python -m textbook.verify books/gcse-maths/problems
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..book import discover_books
from .. import book as books
from .. import roots
from .verify import verify_bank


def default_paths() -> list[str]:
    """Every book's banks; a book that declares no oracle and has no banks has none."""
    return [
        str(book.banks) for book in discover_books() if book.oracles or book.banks.is_dir()
    ]


def banks_from(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        found.extend(sorted(path.glob("*.yaml")) if path.is_dir() else [path])
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the problem banks.")
    parser.add_argument("paths", nargs="*", help="bank files or directories")
    roots.add_root_argument(parser)
    args = parser.parse_args()
    roots.apply_root(args)

    failed = 0
    for path in banks_from(args.paths or default_paths()):
        report = verify_bank(path)
        if report.load_error is not None:
            print(f"FAIL {path}")
        else:
            print(f"{'ok  ' if report.ok else 'FAIL'} {path} ({len(report.reports)} problems)")
        for error in report.errors:
            print(f"      error: {error}")
        for warning in report.warnings:
            print(f"      warn:  {warning}")
        failed += 0 if report.ok else 1

    if not args.paths:
        from . import coverage

        for book in books.discover_books():
            bad = coverage.check_book(book)
            for problem in bad:
                print(f"      coverage: {problem}")
            failed += 1 if bad else 0
            gap = coverage.undeclared(book)
            if gap:
                print(
                    f"coverage {book.id}: {len(gap)} record(s) carry symbols and "
                    f"declare no booklet equation"
                )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
