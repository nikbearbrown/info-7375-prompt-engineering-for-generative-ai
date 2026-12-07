#!/usr/bin/env python3
"""JS4 entry point. Python 3 standard library only. See README.md for every command."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from js4.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
