# AGENTS.md — the test suite

`tests/` is the pytest suite for the engine: configuration, root discovery, the
asset overlay, render hooks, verification, lint, plan and external references. A
test lives in the file named for the behaviour it owns; `ls tests/` is the index.

- **Shared plumbing.** `conftest.py` compiles the git-ignored `tools/dist/` once per
  session when the TypeScript toolchain is installed, and holds fixtures that take
  `tmp_path`. `support.py` holds pure helpers, imported as `from support import ...`
  (`tests/` is not a package). `rules.py` holds shared checkers.
- **The fixture site.** `fixtures/site/` is the site the suite runs against: `conftest.py`
  copies it to a temp directory and runs `scaffold` and `booklet` there, unless
  `TEXTBOOK_ROOT` names another site (`scripts/check.sh` does). Add to it only what a
  test needs, and keep it lint-clean and verifiable.
- **`browser` tests are deselected by default** (`addopts` in `pyproject.toml`).
- **Content tests belong to a site.** A test that asserts a particular chapter,
  figure list or book belongs in the repository that owns the book, not here.

## Rules

- **Use `repo_root()`** from `textbook.book` for the site root and
  `textbook.roots.engine_root()` for the engine's own files; never guess either from
  `__file__` in a hook.
- **Never write into the repository**; use `tmp_path`.
- **A test pins both halves of a pair** (hook order in `hooks/__init__.py` and
  `pipeline.MARKDOWN_HOOKS`; a generator and its committed bytes).
- **The suite proves the mathematics, not the method**: a correct answer by another
  route passes.

Run: `python -m pytest tests -q`, or `scripts/check.sh <site-root>` for the gate.
