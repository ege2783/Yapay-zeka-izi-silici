#!/usr/bin/env python3
"""Unutsam mı unutulsam mı çapraz platform başlatıcısı (Windows, macOS, Linux)."""
from pathlib import Path
import sys

KOK = Path(__file__).resolve().parents[3]
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

from unutsam.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
