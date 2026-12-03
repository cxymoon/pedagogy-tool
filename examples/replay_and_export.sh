#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"
if [[ -x .venv/bin/python ]]; then
  PYTHON_BIN=.venv/bin/python
else
  PYTHON_BIN=python3
fi
"$PYTHON_BIN" -m pedagogy_tool replay --output output/trajectories.json
"$PYTHON_BIN" -m pedagogy_tool export --input output/trajectories.json --format alpaca --output output/train-alpaca.json
"$PYTHON_BIN" -m pedagogy_tool summarize --input output/trajectories.json --output output/summary.json
