# -*- coding: utf-8 -*-
"""Launches the legacy full UI (legacy/aaron_ai_core.py) from the installed package."""

from __future__ import annotations

from pathlib import Path
import runpy
import sys


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    legacy = root / "legacy" / "aaron_ai_core.py"
    if not legacy.is_file():
        print(f"Legacy module not found: {legacy}", file=sys.stderr)
        return 1
    runpy.run_path(str(legacy), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
