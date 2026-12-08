# Usage

No installation or third-party packages are needed (Python 3.10+,
standard library only). Run from the repository root:

```bash
python3 main.py <subcommand> [options]
# or, equivalently:
PYTHONPATH=src python3 -m wind_turbine_aero_lab <subcommand> [options]
```

## Subcommands

| Command | What it does |
| --- | --- |
| `analyze` | One operating point; `--wind`, `--lambda`/`--omega`, `--pitch`, `--radial` |
| `cp-curve` | Cp/Ct vs lambda table (`--lam-min/--lam-max/--step`, `--out`) |
| `power-curve` | Operating power curve 0-30 m/s (`--step`, `--out`) |
| `aep` | AEP and capacity factor (`--k`, `--mean`) |
| `loads` | Steady load envelope extremes |
| `sensitivity` | Baseline vs density/roughness/pitch/derate cases |
| `validate` | 13 hand-checkable validation checks (exit 1 on failure) |
| `report` | Full report: `report.md`, `report.html`, SVG charts, CSVs, `summary.json` (`--out`) |

Common options: `--rho` (air density, default 1.225) and `--elements`
(radial annuli, default 40; lower values run faster for exploration).

## Examples

```bash
python3 main.py analyze --wind 8 --radial
python3 main.py analyze --wind 20 --omega 13.05 --pitch 19.5
python3 main.py cp-curve --out cp_curve.csv
python3 main.py power-curve --step 0.5 --out power_curve.csv
python3 main.py aep --k 2 --mean 7
python3 main.py loads
python3 main.py sensitivity
python3 main.py validate
python3 main.py report --out examples/output
```

## Tests

```bash
python3 -m unittest discover -s tests -v
# or
python3 scripts/run_tests.py
```

## Library use

```python
import sys
sys.path.insert(0, "src")
from wind_turbine_aero_lab.operation import OperationModel

model = OperationModel()
lam_opt, cp_max = model.lambda_optimum()
print(cp_max, lam_opt, model.rated_power())
op = model.operating_point(15.0)
print(op.state, op.power, op.pitch_deg)
```
