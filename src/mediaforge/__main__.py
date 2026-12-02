"""Ponto de entrada para `python -m mediaforge`."""

from __future__ import annotations

import sys

from mediaforge.app import main

if __name__ == "__main__":
    sys.exit(main())
