# Validation

Validation is hand-checkable: every check compares the implementation
against a value computable independently of the BEM code (textbook
results, measured data nodes, analytic moments). Run it with:

```bash
python3 main.py validate
```

## Checks (13/13 passing at release)

1. **Actuator-disk Betz point** - Cp(a=1/3) = 16/27 and CT = 8/9 to
   1e-12.
2. **Buhl continuity** - CT(0.4) = 0.96 from both branches (F = 1).
3. **Prandtl limits** - F_tip(R) = 0, F_hub(R_hub) = 0 exactly;
   F_tip(2.5 m) = 0.9995.
4. **S809 nodes exact** - interpolation reproduces all 27 measured
   (Cl, Cd) pairs to 1e-12.
5. **Hand interpolation** - Cl(3.035 deg) = 0.426, Cd = 0.01275
   (segment midpoint, computed by hand).
6. **Geometry sanity** - twist strictly decreasing outward; tip chord
   below mid-span chord.
7. **Design-point recovery** - at lambda = 6 the solver returns
   mid-span alpha within 0.6 deg of the 6.11 deg design value and
   a ~= 1/3, all annuli converged.
8. **Momentum vs blade-element thrust** - independent integrations
   agree (observed relative difference 0.000% at the design point;
   tolerance 2%).
9. **Cp_max** - below the Betz limit and inside the realistic
   0.35-0.50 band (observed 0.4491 at lambda = 5.932).
10. **Pitch regulation** - P(20 m/s) within 1% of rated (observed
    0.007%, pitch 19.52 deg).
11. **Parked window** - P = 0 at 2 m/s and 26 m/s.
12. **Weibull** - pdf integral 0.99999; numeric mean 7.0000 m/s for a
    prescribed 7 m/s.
13. **AEP sanity** - 0 < AEP < P_rated*8760 and 0 < CF < 1
    (observed CF = 0.3576 on the 1 m/s-step curve in `validate`;
    the 0.5 m/s-step report curve gives AEP = 89,788.8 kWh/yr,
    CF = 0.3565 - the small difference is integration resolution).

## Unit tests

123 unittest tests cover the polar (nodes, interpolation, edges,
scaling), geometry (optimum relations, caps, monotonic twist), losses
(Prandtl limits, Buhl round-trips), the BEM solver (convergence,
design recovery, Betz bound, density scaling), operation (tracking,
regulation, power-curve shape), Weibull/AEP (normalisation, bounds),
loads, sensitivity directions, the validation suite itself, the CLI,
and report/SVG generation. See `examples/RESULTS.md` for the recorded
run.

## What validation does not claim

These checks verify internal consistency and textbook limits. They do
not validate the model against a physical turbine; no wind-tunnel or
field data for this exact rotor exists, and none is claimed.
