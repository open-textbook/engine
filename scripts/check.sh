#!/usr/bin/env bash
# Run the engine gate against a site root.
#
# Usage: scripts/check.sh [site-root]
#
# The default is TEXTBOOK_ROOT, then the current directory. The build is the
# action's own `all` command, so this gate and the Action cannot run different
# steps. It works for a site that depends on the engine as a path or a git
# dependency.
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

"$PYTHON" -m textbook.action --root "$ROOT" --command all

if "$PYTHON" -c 'import pytest' >/dev/null 2>&1; then
  step "tests"
  "$PYTHON" -m pytest "$HERE/../tests" -q
else
  echo "pytest is not installed; skipped the tests step" >&2
fi

printf '\nall checks passed\n'
