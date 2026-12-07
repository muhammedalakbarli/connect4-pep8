#!/usr/bin/env bash
# Start the game (creates the virtual environment on first run).
set -e
cd "$(dirname "$(readlink -f "$0")")"
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
    .venv/bin/pip install -q -e .
fi
exec .venv/bin/python -m connectfour
