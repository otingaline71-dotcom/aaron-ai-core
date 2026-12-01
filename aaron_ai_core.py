# -*- coding: utf-8 -*-
"""Compatibility entry point for the legacy Aaron AI Core full suite.

The modern cross-platform application lives in `aaron_ai/` and starts via
`app.py` / `START_AARON_AI.sh` / `START_AARON_AI.cmd`. This wrapper keeps old
shortcuts and commands working while the full legacy UI is imported from
`legacy/aaron_ai_core.py`.
"""

from __future__ import annotations

from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LEGACY = ROOT / "legacy" / "aaron_ai_core.py"


def main() -> int:
    if not LEGACY.is_file():
        print(f"Legacy module not found: {LEGACY}", file=sys.stderr)
        return 1
    print(
        "Aaron AI Core · legacy full suite\n"
        "  Modern free app: python -m aaron_ai.main  (see README.md)\n"
        "  GitHub: https://github.com/otingaline71-dotcom/vortex-code\n",
        flush=True,
    )
    runpy.run_path(str(LEGACY), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
