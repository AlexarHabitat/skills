#!/usr/bin/env python3
"""Launcher so the tool runs without installation: python skillman.py <command>."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from skill_manager.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
