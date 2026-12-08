#!/usr/bin/env python3
"""Regenerate every artifact in examples/output from the live model.

Usage (from the repository root):
    python3 examples/run_examples.py

Writes report.md/report.html, SVG charts, CSV tables, and summary.json
into examples/output/, then prints the headline numbers. All values
are computed by the BEM pipeline - nothing is hard-coded.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from wind_turbine_aero_lab.report import write_report


def main() -> int:
    out = ROOT / "examples" / "output"
    results = write_report(out, step=0.5)
    print(f"artifacts written to {out}")
    print(f"Cp_max          {results['cp_max']:.4f} at lambda={results['lambda_opt']:.3f}")
    print(f"rated_power_W   {results['rated_power_W']:.1f}")
    print(f"AEP_kWh_per_yr  {results['aep_kwh']:.1f}")
    print(f"capacity_factor {results['capacity_factor']:.4f}")
    env = results["load_envelope"]
    print(f"max_thrust_N    {env['max_thrust_N']:.1f} at {env['u_at_max_thrust_ms']:.1f} m/s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
