# Wind Turbine Aero Lab - Analysis Report

> Educational steady-state BEM model. Results are for learning and back-of-envelope analysis only - not a design certification, not a structural verification, and not a substitute for validated aeroelastic tools or wind-tunnel data.

## Rotor and headline results

| Quantity | Value |
|---|---|
| Rotor radius / hub radius | 5.0 m / 0.5 m |
| Blades / radial elements | 3 / 40 |
| Design lambda / alpha | 6.0 / 6.11 deg |
| Chord root (capped) / tip | 0.850 m / 0.343 m |
| Twist root / tip | 30.08 / 0.26 deg |
| Cp_max | 0.4491 at lambda = 5.932 |
| Rated power (computed at 11 m/s) | 28753.3 W |
| Rated rotor speed | 124.6 rpm |
| AEP (Weibull k=2, mean 7 m/s) | 89788.8 kWh/yr |
| Capacity factor | 0.3565 |

## Charts

![Cp-lambda curve](cp_curve.svg)

![Power curve](power_curve.svg)

![Radial loads](radial_loads.svg)

## Load envelope (steady operating points)

| Quantity | Value | At wind speed |
|---|---|---|
| Max thrust | 4768.4 N | 11.0 m/s |
| Max torque | 2203.5 N*m | 22.0 m/s |
| Max root flap moment / blade | 4510.6 N*m | 11.0 m/s |
| Max root edge moment / blade | 599.5 N*m | 11.0 m/s |
| Max power | 28756.3 W | 22.0 m/s |

## Sensitivity (baseline rated power held fixed)

| Case | Cp_max | lambda_opt | P @ 8 m/s (W) | AEP (kWh/yr) | AEP delta |
|---|---|---|---|---|---|
| baseline | 0.4491 | 5.932 | 11060.6 | 89788.8 | +0.00% |
| air_density_1.00 | 0.4491 | 5.932 | 9029.1 | 78970.6 | -12.05% |
| cd_x1.5_rough | 0.4174 | 5.869 | 10281.3 | 85793.3 | -4.45% |
| pitch_offset_+1 | 0.4468 | 5.776 | 11005.1 | 89504.2 | -0.32% |
| pitch_offset_-1 | 0.4422 | 5.849 | 10892.2 | 88925.9 | -0.96% |
| cl_x0.90_derate | 0.4427 | 6.180 | 10903.1 | 88981.1 | -0.90% |

## Validation

| Check | Result | Detail |
|---|---|---|
| actuator-disk Betz point | PASS | Cp(a=1/3)=0.592593 (16/27=0.592593), CT=0.888889 (8/9=0.888889) |
| Buhl correction continuity at a=0.4 | PASS | CT(0.4)=0.960000, CT(0.4+)=0.960000, expected 0.96 |
| Prandtl tip/hub loss limits | PASS | F_tip(R)=0.0, F_hub(R_hub)=0.0, F_tip(2.5m)=0.9995 |
| S809 nodes reproduced exactly | PASS | 27 measured nodes checked |
| S809 linear interpolation (hand value) | PASS | Cl(3.035)=0.42600 (hand 0.426), Cd=0.01275 (hand 0.01275) |
| blade twist monotonic, tip chord < mid chord | PASS | twist 30.08 -> 0.26 deg, chord mid 0.582 m, tip 0.343 m |
| design alpha recovered at lambda_design | PASS | mid-span alpha 5.99..6.11 deg (design 6.11), converged 40/40 |
| momentum vs blade-element thrust consistency | PASS | momentum 2536.8 N vs blade 2536.8 N (rel. diff 0.000%) |
| Cp_max below Betz limit and realistic | PASS | Cp_max=0.4491 at lambda=5.932 (Betz 0.5926) |
| pitch regulation holds rated power (20 m/s) | PASS | P(20)=28751.2 W vs rated 28753.3 W (rel. diff 0.007%), pitch 19.52 deg |
| zero power below cut-in / above cut-out | PASS | P(2 m/s)=0.0, P(26 m/s)=0.0 |
| Weibull pdf normalisation and mean | PASS | integral=0.99999, numeric mean=7.0000 m/s (prescribed 7.0) |
| AEP and capacity factor sane | PASS | AEP=90081.9 kWh/yr, CF=0.3576 (k=2.0, mean=7.0 m/s) |

## Notes

- Airfoil data: measured S809 polar at Re = 300,000 (data/s809_polar.csv); negative-alpha values are a documented linear extrapolation, not measurements.
- Rated power is the computed tracking power at 11 m/s, not a prescribed nameplate value.
- The load envelope covers steady operating points only (no gusts, turbulence, fatigue, or parked storm loads).
