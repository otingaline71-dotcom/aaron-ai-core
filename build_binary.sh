#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
PY=python3
command -v python3.12 >/dev/null 2>&1 && PY=python3.12
command -v python3.11 >/dev/null 2>&1 && PY=python3.11
command -v python3.10 >/dev/null 2>&1 && PY=python3.10
exec "$PY" build_binary.py "$@"
