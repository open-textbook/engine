"""Fixtures shared by the whole suite.

A helper that builds per-test state out of ``tmp_path`` is a fixture here, so
there is one of it and no test writes into the repository to get one. A helper
that is a pure function over text is not a fixture: it lives in
``tests/support.py`` and is imported. ``tests/AGENTS.md`` says which is which.

Nothing here asserts anything; a fixture that decided the verdict would be a test
hiding in the plumbing.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from textbook.roots import engine_root

FIXTURE_SITE = Path(__file__).resolve().parent / "fixtures" / "site"
GENERATE_STEPS = ("scaffold", "booklet")
_SCRATCH = pytest.StashKey[Path]()


def pytest_configure(config: pytest.Config) -> None:
    """Point the suite at a generated copy of ``tests/fixtures/site``.

    Several modules read the site root at import, so this runs before collection.
    An explicit ``TEXTBOOK_ROOT`` wins: ``scripts/check.sh`` runs the suite against
    the site it was given.
    """
    if os.environ.get("TEXTBOOK_ROOT"):
        return
    scratch = Path(tempfile.mkdtemp(prefix="textbook-fixture-"))
    site = scratch / "site"
    shutil.copytree(FIXTURE_SITE, site)
    config.stash[_SCRATCH] = scratch
    for step in GENERATE_STEPS:
        result = subprocess.run(
            [sys.executable, "-m", f"textbook.{step}", "--root", str(site)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            raise pytest.UsageError(
                f"textbook.{step} failed on the fixture site:\n{result.stdout}{result.stderr}"
            )
    os.environ["TEXTBOOK_ROOT"] = str(site)


def pytest_unconfigure(config: pytest.Config) -> None:
    scratch = config.stash.get(_SCRATCH, None)
    if scratch is not None:
        os.environ.pop("TEXTBOOK_ROOT", None)
        shutil.rmtree(scratch, ignore_errors=True)


def pytest_sessionstart(session: pytest.Session) -> None:
    """Compile ``tools/dist/`` once, before any worker starts: it is not committed."""
    if hasattr(session.config, "workerinput") or shutil.which("node") is None:
        return
    if not (engine_root() / "node_modules" / ".bin" / "tsc").exists():
        return
    subprocess.run(["node", "tools/build.mjs", "tools"], cwd=engine_root(), check=True)


@pytest.fixture
def write(tmp_path: Path):
    """A writer into this test's ``tmp_path``, which returns the path it wrote.

    ``relative`` may name a file in a directory that does not exist yet: the
    parents are created first, so a test that builds a *site* can write nested pages
    (``chapter-1/review/index.html``). The path is always returned; a caller that
    does not need it ignores it.

    ``tmp_path`` is still the test's own argument, because the same test usually
    hands the directory to the thing under test as well as filling it.
    """

    def write(relative: str, content: str) -> Path:
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        return destination

    return write


@pytest.fixture
def portal_site(tmp_path: Path, monkeypatch) -> Path:
    """The deployment root `portal.main()` writes, written into ``tmp_path``."""
    from textbook import portal

    site = tmp_path / "site"
    monkeypatch.setattr(portal, "site", lambda: site)
    assert portal.main() == 0
    return site
