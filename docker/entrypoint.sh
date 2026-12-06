#!/bin/sh
# GitHub passes action inputs as INPUT_<NAME>; the workspace is the site.
set -eu

cd "${GITHUB_WORKSPACE:-/github/workspace}"
exec textbook-action \
    --root "${INPUT_ROOT:-.}" \
    --command "${INPUT_COMMAND:-all}"
