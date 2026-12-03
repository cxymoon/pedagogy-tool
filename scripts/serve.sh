#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
DEMO_PORT="${1:-8856}"
exec python3 -m http.server "$DEMO_PORT" --directory "$PROJECT_DIR/dist" --bind 127.0.0.1
