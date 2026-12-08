# Design decisions

## Scope

An end-to-end educational pipeline: measured airfoil data -> optimum
blade geometry -> steady BEM solver -> operating strategy -> power
curve, AEP, load envelope, sensitivity -> reports. Python standard
library only (no numpy), so the physics is readable line by line and
the repository runs anywhere Python 3.10+ exists.

## Key decisions

1. **Measured polar, linear interpolation.** The S809 table is used
   as-is with piecewise-linear interpolation (exact at nodes). No
   smoothing or synthetic 360-degree extension is invented. The one
   extrapolation (alpha < 0, first-segment slope, clamped at -30 deg)
   is flagged per lookup and documented, because feathered operation
   legitimately queries small negative alphas and silently clamping to
   alpha = 0 would be less honest.

2. **Geometry from the same theory that analyses it.** The blade is
   sized by optimum BEM relations (a = 1/3, design alpha = the
   measured best-glide node 6.11 deg, lambda_design = 6). The solver
   then recovers alpha ~= 6.11 deg and a ~= 1/3 at mid-span - a
   built-in consistency check that both halves implement the same
   physics. The 0.85 m root-chord cap is the single deliberate
   deviation from the optimum; it is flagged per element and affects
   only the low-power root region.

3. **Prandtl tip+hub loss and Buhl high-thrust branch.** Classical
   corrections, chosen because they are closed-form, checkable by
   hand (F(R) = 0; CT continuous at a = 0.4), and sufficient for an
   educational model. Shen-type refinements are cited but not
   implemented; the difference is a documented limitation.

4. **Loads from blade elements, cross-checked against momentum.**
   Thrust/torque are integrated from section forces; the validation
   suite independently integrates the momentum thrust and requires
   agreement within 2% at the design point (observed 0.000%).

5. **Rated power computed, never prescribed.** P_rated is the
   tracking power at 11 m/s. Sensitivity cases hold this baseline
   rated power fixed so AEP deltas isolate aerodynamics.

6. **Pitch regulation by feathered-side root finding.** At high wind
   and fixed speed, P(pitch) is non-monotonic (deep stall at pitch 0),
   so naive bisection from pitch 0 fails. The regulator scans for the
   last downward crossing of rated power - the feathered operating
   root a real pitch controller would settle on - and bisects there.

7. **AEP on the tabulated power curve.** Trapezoidal integration of
   P(U)*f(U) over the same table the CLI prints (kinks at cut-in,
   rated, cut-out included as nodes), so the AEP is exactly
   reproducible from the published curve.

8. **Deterministic SVG charts, no plotting dependency.** Charts are
   generated as standalone SVG strings; identical inputs give
   byte-identical charts.

## Known limitations

- Steady, axisymmetric, uniform inflow; no yaw, shear, turbulence,
  dynamic stall, or aeroelasticity.
- Single-Reynolds polar (Re = 300,000) applied at all radii/speeds;
  no 3-D rotational augmentation (stall delay) correction.
- Deep-stall and strongly feathered states use the measured
  high-alpha branch and the documented negative-alpha extrapolation;
  extreme feathered loads are indicative only.
- Load envelope covers steady operating points only - no gusts,
  fatigue spectra, or parked storm cases.
- No drivetrain/generator losses: power is aerodynamic shaft power.

## Module map

| Module | Responsibility |
| --- | --- |
| `constants.py` | Physical constants and defaults |
| `config.py` | `TurbineConfig` run configuration |
| `polar.py` | S809 data, interpolation, scaling |
| `geometry.py` | Optimum-BEM blade design |
| `losses.py` | Prandtl factors, Buhl correction, actuator disk |
| `bem.py` | Annulus iteration and rotor integration |
| `operation.py` | Lambda tracking, pitch regulation, power curve |
| `weibull.py` | Wind distribution and AEP |
| `loads.py` | Load envelope and radial distributions |
| `sensitivity.py` | Sensitivity cases |
| `validate.py` | Hand-checkable validation suite |
| `svgplot.py` | Dependency-free SVG charts |
| `report.py` | Markdown/HTML report + artifacts |
| `io_utils.py` | CSV/JSON writers |
| `cli.py` | Command-line interface |
