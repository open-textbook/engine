#!/usr/bin/env bash
# Run the engine gate against a site root.
#
# Usage: scripts/check.sh [site-root]
#
# The default is TEXTBOOK_ROOT, then the current directory. Every command is the
# installed package's module CLI, so this works for a site that depends on the
# engine as a path or a git dependency.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="${1:-${TEXTBOOK_ROOT:-$(pwd)}}"
ROOT="$(cd "$ROOT" && pwd)"
PYTHON="${PYTHON:-python3}"

if [ ! -f "$ROOT/collection.yaml" ]; then
  echo "not a site root (no collection.yaml): $ROOT" >&2
  exit 2
fi

export TEXTBOOK_ROOT="$ROOT"

step() { printf '\n== %s ==\n' "$1"; }

step "plan"
"$PYTHON" -m textbook.plan --root "$ROOT"

step "scaffold"
"$PYTHON" -m textbook.scaffold --root "$ROOT"

step "booklet"
"$PYTHON" -m textbook.booklet --root "$ROOT"

step "pipeline"
while read -r -a build; do
  [ "${#build[@]}" -gt 0 ] || continue
  "$PYTHON" -m textbook.pipeline --root "$ROOT" "${build[@]}"
done < <("$PYTHON" -m textbook.plan --root "$ROOT" --configs)

step "portal"
"$PYTHON" -m textbook.portal --root "$ROOT"

step "search"
"$PYTHON" -m textbook.search --root "$ROOT"

step "verify"
"$PYTHON" -m textbook.verify --root "$ROOT"

step "lint"
"$PYTHON" -m textbook.lint --root "$ROOT"

if "$PYTHON" -c 'import pytest' >/dev/null 2>&1; then
  step "tests"
  "$PYTHON" -m pytest "$HERE/../tests" -q
else
  echo "pytest is not installed; skipped the tests step" >&2
fi

printf '\nall checks passed\n'
