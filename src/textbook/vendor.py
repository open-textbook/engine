"""Find the third-party browser runtimes the engine installs with npm, not commits.

Mermaid is pinned in ``package.json`` and, in the action's image, installed beside
the KaTeX renderer in ``textbook/js/node_modules``. Resolution walks up from there the
way Node resolves a module, so a source checkout with ``npm install`` and the image
find the same file. Nothing is fetched at build or read time.
"""

from __future__ import annotations

from pathlib import Path

from . import roots

MERMAID = Path("@mermaid-js") / "tiny" / "dist" / "mermaid.tiny.js"
MERMAID_PACKAGE = "@mermaid-js/tiny@12.4.1"


def _find(relative: Path) -> Path | None:
    start = Path(__file__).resolve().parent / "js"
    bases = [start, *start.parents]
    try:
        bases.append(roots.engine_root())
    except roots.RootNotFound:
        pass
    for base in bases:
        candidate = base / "node_modules" / relative
        if candidate.is_file():
            return candidate
    return None


def mermaid_runtime() -> Path | None:
    """The vendored Mermaid build, or ``None`` when it is not installed."""
    return _find(MERMAID)
