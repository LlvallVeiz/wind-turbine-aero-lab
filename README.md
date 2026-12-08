# wind-turbine-aero-lab

An end-to-end, educational blade-element momentum (BEM) aerodynamics
lab for a small three-blade wind turbine: measured S809 airfoil data,
optimum-BEM blade design, a steady BEM solver with Prandtl tip/hub
loss and a Buhl high-thrust correction, Cp-lambda and power curves,
Weibull AEP, a steady load envelope, sensitivity studies, and
Markdown/HTML reports with SVG charts. Python standard library only -
no numpy, no plotting dependency.

> **Scope:** this is a steady-state educational BEM model for learning
> and back-of-envelope analysis. It is **not** a design-certification
> tool, not a structural verification, and not a substitute for
> validated aeroelastic simulation or wind-tunnel testing.

## Headline results (computed, reproducible)

| Quantity | Value |
| --- | --- |
| Rotor | 3 blades, R = 5 m, hub radius 0.5 m, S809 sections |
| Cp_max | **0.4491** at lambda = 5.932 (Betz limit 0.5926) |
| Rated power (computed at 11 m/s) | **28,753 W** at 124.6 rpm |
| Power at 8 m/s (tracking) | 11,061 W, thrust 2,522 N, Cp = 0.4491 |
| AEP (Weibull k = 2, mean 7 m/s) | **89,789 kWh/yr**, capacity factor 0.3565 |
| Max thrust | 4,768 N at 11 m/s |
| Max root flap moment | 4,511 N*m per blade at 11 m/s |
| Pitch at 20 / 25 m/s | 19.52 / 25.44 deg (holds rated power) |
| Validation | 13/13 hand-checkable checks pass; 123 unit tests pass |

Sensitivity (baseline rated power held fixed): air density
1.00 kg/m^3 -> AEP -12.05%; drag x1.5 (roughness proxy) -> Cp_max
0.4174, AEP -4.45%; pitch offset +1/-1 deg -> AEP -0.32%/-0.96%;
lift derated to 90% -> AEP -0.90%. Full tables in
`examples/RESULTS.md` and `examples/output/`.

## Background and theory

The rotor is designed at the Betz operating point a = 1/3 with wake
rotation. At each radius, with lambda_r = lambda*r/R:

```
lambda_r^2 * a'(1+a') = a(1-a)
phi   = atan2(1-a, (1+a')*lambda_r)
twist = phi - alpha_design
chord = 4*pi*r*sin^2(phi) / (B*Cl_design*cos(phi))   (capped at 0.85 m)
```

with lambda_design = 6 and alpha_design = 6.11 deg, the measured S809
best-glide point (Cl = 0.748, Cd = 0.0135, Re = 300,000). The analysis
solver iterates a and a' per annulus with under-relaxation:

```
phi = atan2(1-a, (1+a')*lambda_r),  alpha = phi - (twist + pitch)
Cn = Cl*cos(phi) + Cd*sin(phi),     Cq = Cl*sin(phi) - Cd*cos(phi)
CT = sigma*Cn*(1-a)^2/sin^2(phi)    (blade element)
a  <- invert momentum CT(a) with Prandtl F and the Buhl branch (a>0.4)
a' <- 1/(4F*sin(phi)cos(phi)/(sigma*Cq) - 1)
```

Operation: lambda-optimal tracking from cut-in (3 m/s) to rated wind
(11 m/s); constant speed plus pitch regulation above rated (the
feathered-side root of P(pitch) = P_rated); parked above cut-out
(25 m/s). AEP integrates the power curve against a Weibull
distribution. See `docs/RESEARCH.md` for sources and
`docs/FORMULAS.md` for the full equation list.

**Honesty notes.** The S809 source table has no negative-alpha
measurements; the solver's negative-alpha values are a documented
linear extrapolation (first-segment slope, clamped at -30 deg),
flagged in results. Rated power is computed at 11 m/s, never
prescribed. The load envelope covers steady operating points only.

## Project structure

```
wind-turbine-aero-lab/
├── main.py                  # convenience entry point
├── data/s809_polar.csv      # measured S809 polar (Re=300,000)
├── docs/                    # RESEARCH, DESIGN, FORMULAS, USAGE, VALIDATION
├── examples/
│   ├── run_examples.py      # regenerates examples/output
│   ├── RESULTS.md           # recorded example outputs
│   └── output/              # report.md/html, SVG charts, CSVs, summary.json
├── scripts/run_tests.py     # test runner
├── src/wind_turbine_aero_lab/
│   ├── constants.py  config.py   polar.py      geometry.py
│   ├── losses.py     bem.py      operation.py  weibull.py
│   ├── loads.py      sensitivity.py validate.py
│   ├── svgplot.py    report.py   io_utils.py   cli.py
└── tests/                   # 123 unittest tests
```

## Quick start

```bash
python3 main.py validate            # 13/13 physics hand-checks
python3 main.py analyze --wind 8 --radial
python3 main.py cp-curve
python3 main.py power-curve --out power_curve.csv
python3 main.py aep --k 2 --mean 7
python3 main.py loads
python3 main.py sensitivity
python3 main.py report --out examples/output
python3 -m unittest discover -s tests -v
```

Example (`analyze --wind 11`, the computed rated point):

```
wind_speed_ms   11.00
omega_rad_s     13.0501  (124.6 rpm)
lambda          5.932
power_W         28753.3
thrust_N        4768.4
torque_Nm       2203.3
Cp              0.4491
Ct              0.8192
root_flap_Nm    4510.6 per blade
converged       40/40 annuli
```

## Design decisions

- Geometry is sized by the same optimum-BEM theory that analyses it;
  the solver recovers alpha ~= 6.11 deg and a ~= 1/3 at mid-span at
  the design lambda - a built-in consistency check.
- Prandtl tip+hub loss and the Buhl (Glauert-fit) high-thrust branch:
  closed-form, hand-checkable corrections.
- Loads are integrated from blade elements and cross-checked against
  an independent momentum-thrust integration (0.000% difference at
  the design point).
- Pitch regulation searches the feathered-side root because
  P(pitch) is non-monotonic at high wind (deep stall at pitch 0).
- AEP uses trapezoidal integration on the published power-curve
  table, so it is exactly reproducible from the CSV.

## Limitations

Steady, axisymmetric, uniform inflow; rigid blades; single-Reynolds
2-D polar applied stripwise; no dynamic stall, yaw, shear,
turbulence, tower shadow, aeroelasticity, or drivetrain losses.
Extreme feathered/stall states rely on the measured high-alpha
branch plus the documented negative-alpha extrapolation and are
indicative only. See `docs/DESIGN.md`.

## References

See `docs/RESEARCH.md` for the full list, including the S809 DOE/NREL
machine-data document, tip-loss literature (Shen et al.; MDPI
evaluation), a BEM optimisation study, and Betz/BEM theory references.

## License

MIT - see `LICENSE`.
