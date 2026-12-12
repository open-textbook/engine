#!/bin/sh
# GitHub passes action inputs as INPUT_<NAME>; the workspace is the site.
set -eu

WORKSPACE="${GITHUB_WORKSPACE:-/github/workspace}"
cd "$WORKSPACE"

status=0
textbook-action \
    --root "${INPUT_ROOT:-.}" \
    --command "${INPUT_COMMAND:-all}" || status=$?

# The container runs as root and the runner's later steps do not, so everything
# this action generated is handed back to whoever owns the workspace. Without
# this, a step after the action cannot write into site/ (copying _redirects in,
# for example) even though it can read it.
owner=$(stat -c '%u:%g' "$WORKSPACE" 2>/dev/null || echo "")
if [ -n "$owner" ]; then
    for dir in site books assets; do
        [ -d "$WORKSPACE/$dir" ] && chown -R "$owner" "$WORKSPACE/$dir" 2>/dev/null || true
    done
fi

exit "$status"
