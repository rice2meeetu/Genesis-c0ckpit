#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# GENESIS FINAL is local-only. Ignore any saved or inherited remote endpoint.
unset GENESIS_BACKEND_MODE GENESIS_RUNPOD_URL GENESIS_COMFY_URL
unset GENESIS_RUNPOD_AUTOCONNECT GENESIS_RUNPOD_SSH_HOST
exec "$SCRIPT_DIR/.venv/bin/python" "$SCRIPT_DIR/qt_cockpit_linux_premium.py" "$@"
