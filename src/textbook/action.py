"""The Docker action's command sequence.

``command: all`` runs the build in the order the collection needs: the plan, the
scaffold, the booklet data, one pipeline build per book in ``collection.yaml``,
the portal, the search index, verification and lint. Any failure stops the run with
a non-zero exit code.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from . import plan, roots

STEPS = ("plan", "scaffold", "booklet", "pipeline", "portal", "search", "verify", "lint")


def _run(module: str, args: list[str], root: Path) -> int:
    command = [sys.executable, "-m", f"textbook.{module}", "--root", str(root), *args]
    print(f"\n== {module} ==", flush=True)
    return subprocess.run(command, check=False).returncode


def build(root: Path) -> int:
    roots.set_root(root)
    for step in ("plan", "scaffold", "booklet"):
        code = _run(step, [], root)
        if code:
            return code
    for row in plan.rows():
        code = _run(
            "pipeline", ["--book", row["book"], "--profile", row["profile"]], root
        )
        if code:
            return code
    for step in ("portal", "search", "verify", "lint"):
        code = _run(step, [], root)
        if code:
            return code
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the textbook build action.")
    parser.add_argument("--root", default=".", help="site root (default: .)")
    parser.add_argument("--command", default="all", choices=("all", *STEPS))
    args = parser.parse_args()
    root = Path(args.root).expanduser().resolve()
    if args.command == "all":
        return build(root)
    roots.set_root(root)
    return _run(args.command, [], root)


if __name__ == "__main__":
    sys.exit(main())
