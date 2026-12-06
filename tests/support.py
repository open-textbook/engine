"""Pure helpers shared across the suite: no fixtures, no files, no state.

Two test files that each grow their own copy of the same builder is how a scanner
ends up fixed in one place and stale in the other. So a helper that is a plain
function takes its one definition here and is imported; a helper that is per-test
state built from ``tmp_path`` is a fixture in ``conftest.py`` instead.

Import it as ``from support import ...``: pytest puts this directory on the path
because it holds ``conftest.py``, and ``tests/`` is not a package.
"""

from __future__ import annotations

import re


def problem_record(check: dict, symbols: dict | None = None) -> dict:
    """A problem record as a bank holds it: an id, a check, and optional symbols.

    Shared by the algebra, units and statistics vocabularies. An absent ``symbols``
    key is what the verifier reads as "no assumptions".
    """
    record: dict = {"id": "case", "check": check}
    if symbols is not None:
        record["symbols"] = symbols
    return record


def call_expressions(text: str, name: str) -> list[str]:
    """Every ``name(...)`` call in ``text``, as written, by balancing parentheses.

    A regular expression stops at the first ``)``, so a call whose arguments contain
    one, such as ``max: Object.keys(EQUATIONS).length - 1``, would be truncated. A
    string is skipped whole, because a bracket inside one is not a bracket.

    The result is the call exactly as written, from ``(`` to its balanced ``)``,
    so a caller can look for a key inside the arguments. A call that never closes
    is dropped rather than returned half-open.
    """
    calls: list[str] = []
    for match in re.finditer(rf"\b{name}\(", text):
        start = match.end() - 1
        depth = 0
        quote: str | None = None
        i = start
        while i < len(text):
            char = text[i]
            if quote:
                if char == "\\":
                    i += 2
                    continue
                if char == quote:
                    quote = None
            elif char in "\"'`":
                quote = char
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    calls.append(text[start : i + 1])
                    break
            i += 1
    return calls


def written_assets(manifest: str) -> dict[str, str]:
    """The build's record of where it wrote each content-addressed asset, from text.

    A hashed name cannot be predicted from the source tree — that is what makes it
    worth having — so a test that follows a stylesheet link resolves it through
    ``assets/manifest.json`` instead of rebuilding the hash or hard-coding eight hex
    digits that change whenever a sheet does.
    """
    import json

    return json.loads(manifest)["assets"]


def stylesheet_href(manifest: str, relative: str, prefix: str = "") -> str:
    """The ``href`` a built page carries for a logical sheet path, at one depth."""
    return prefix + written_assets(manifest)[relative]
