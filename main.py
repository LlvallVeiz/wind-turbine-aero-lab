#!/usr/bin/env python3
"""Convenience entry point: ``python3 main.py <subcommand> ...``.

Adds ``src/`` to the import path so the lab runs from a bare checkout
without installation. Equivalent to ``python -m wind_turbine_aero_lab``
with PYTHONPATH=src, or the installed ``wind-turbine-aero-lab`` script.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from wind_turbine_aero_lab.cli import main

if __name__ == "__main__":
    sys.exit(main())
