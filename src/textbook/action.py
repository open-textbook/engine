"""The Docker action's named commands.

A command is a name for a fixed sequence of steps; ``COMMANDS`` is the whole set,
and an unknown name is an error. ``all`` runs the build in the order the collection
needs: the plan, the scaffold, the booklet data, one pipeline build per book and
profile in ``collection.yaml``, the portal, the search index, verification and lint.
Any failure stops the run with a non-zero exit code.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import plan, roots

STEPS = ("plan", "scaffold", "booklet", "pipeline", "portal", "search", "verify", "lint")


@dataclass(frozen=True)
class Command:
    steps: tuple[str, ...]
    meaning: str


COMMANDS: dict[str, Command] = {
    "all": Command(STEPS, "the whole build and both gates, plan through lint"),
    "build": Command(
        ("plan", "scaffold", "booklet", "pipeline", "portal", "search"),
        "the deployable site/ and its search index, without verify and lint",
    ),
    "check": Command(("verify", "lint"), "the content gates only; writes nothing to site/"),
    "plan": Command(("plan",), "list the books and profiles"),
    "scaffold": Command(("scaffold",), "write missing docs stubs and generated CSS"),
    "booklet": Command(("booklet",), "render booklet data to MathML"),
    "pipeline": Command(("pipeline",), "render every book and profile to site/<book>/"),
    "portal": Command(("portal",), "write the deployment root"),
    "search": Command(("search",), "build the one Pagefind index over site/"),
    "verify": Command(("verify",), "check the problem banks"),
    "lint": Command(("lint",), "check voice and structure"),
}


def _run(module: str, args: list[str], root: Path) -> int:
    command = [sys.executable, "-m", f"textbook.{module}", "--root", str(root), *args]
    print(f"\n== {module} ==", flush=True)
    return subprocess.run(command, check=False).returncode


def _step(step: str, root: Path) -> int:
    if step != "pipeline":
        return _run(step, [], root)
    for row in plan.rows():
        code = _run("pipeline", ["--book", row["book"], "--profile", row["profile"]], root)
        if code:
            return code
    return 0


def run(name: str, root: Path) -> int:
    """Run the named command's steps in order, stopping at the first failure."""
    roots.set_root(root)
    for step in COMMANDS[name].steps:
        code = _step(step, root)
        if code:
            return code
    return 0


def main(argv: list[str] | None = None) -> int:
    names = "\n".join(f"  {name:<9} {command.meaning}" for name, command in COMMANDS.items())
    parser = argparse.ArgumentParser(
        description="Run the textbook build action.",
        epilog=f"commands:\n{names}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--root", default=".", help="site root (default: .)")
    parser.add_argument("--command", default="all", choices=COMMANDS, metavar="NAME")
    args = parser.parse_args(argv)
    return run(args.command, Path(args.root).expanduser().resolve())


if __name__ == "__main__":
    sys.exit(main())
