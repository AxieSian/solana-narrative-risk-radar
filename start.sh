#!/usr/bin/env bash
# Start the Long Tail Radar dashboard (zero dependencies, Python 3 stdlib).
set -euo pipefail
cd "$(dirname "$0")"
exec python3 server.py
