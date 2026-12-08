"""Allow ``python -m wind_turbine_aero_lab``."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
