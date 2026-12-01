#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -x ".venv/bin/python" ]; then
  PY=python3
  command -v python3 >/dev/null 2>&1 || PY=python
  "$PY" install.py
fi
exec ".venv/bin/python" -m aaron_ai.main "$@"
