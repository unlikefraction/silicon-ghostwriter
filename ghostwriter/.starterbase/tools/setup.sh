#!/bin/sh
# Runs once when the silicon connects: a Python environment for the tools.
set -eu
cd "${SILICON_HOME:-$(pwd)}"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q -r tools/requirements.txt
mkdir -p workspace/runs
command -v omni >/dev/null || { echo "omni is missing: grammar labelling needs it" >&2; exit 1; }
.venv/bin/python -c 'import requests; print("ghostwriter tools ready")'
