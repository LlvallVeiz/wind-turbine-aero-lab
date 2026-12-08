# Example results (recorded from real runs)

Every number below was produced by running the commands shown, on the
release code. Regenerate with `python3 examples/run_examples.py`
(artifacts land in `examples/output/`).

## Validation - `python3 main.py validate`

```
[PASS] actuator-disk Betz point: Cp(a=1/3)=0.592593 (16/27=0.592593), CT=0.888889 (8/9=0.888889)
[PASS] Buhl correction continuity at a=0.4: CT(0.4)=0.960000, CT(0.4+)=0.960000, expected 0.96
[PASS] Prandtl tip/hub loss limits: F_tip(R)=0.0, F_hub(R_hub)=0.0, F_tip(2.5m)=0.9995
[PASS] S809 nodes reproduced exactly: 27 measured nodes checked
[PASS] S809 linear interpolation (hand value): Cl(3.035)=0.42600 (hand 0.426), Cd=0.01275 (hand 0.01275)
[PASS] blade twist monotonic, tip chord < mid chord: twist 30.08 -> 0.26 deg, chord mid 0.582 m, tip 0.343 m
[PASS] design alpha recovered at lambda_design: mid-span alpha 5.99..6.11 deg (design 6.11), converged 40/40
[PASS] momentum vs blade-element thrust consistency: momentum 2536.8 N vs blade 2536.8 N (rel. diff 0.000%)
[PASS] Cp_max below Betz limit and realistic: Cp_max=0.4491 at lambda=5.932 (Betz 0.5926)
[PASS] pitch regulation holds rated power (20 m/s): P(20)=28751.2 W vs rated 28753.3 W (rel. diff 0.007%), pitch 19.52 deg
[PASS] zero power below cut-in / above cut-out: P(2 m/s)=0.0, P(26 m/s)=0.0
[PASS] Weibull pdf normalisation and mean: integral=0.99999, numeric mean=7.0000 m/s (prescribed 7.0)
[PASS] AEP and capacity factor sane: AEP=90081.9 kWh/yr, CF=0.3576 (k=2.0, mean=7.0 m/s)
13/13 checks passed
```

(The `validate` AEP uses a 1 m/s-step curve; the 0.5 m/s-step report
curve gives 89,788.8 kWh/yr, CF = 0.3565.)

## Rated point - `python3 main.py analyze --wind 11`

```
wind_speed_ms   11.00
omega_rad_s     13.0501  (124.6 rpm)
lambda          5.932
pitch_deg       0.00
power_W         28753.3
thrust_N        4768.4
torque_Nm       2203.3
Cp              0.4491
Ct              0.8192
root_flap_Nm    4510.6 per blade
root_edge_Nm    599.5 per blade
converged       40/40 annuli
```

Rated power is the computed tracking power at 11 m/s - it is an
output of the model, not an input.

## Power curve excerpt (from `examples/output/power_curve.csv`)

| U (m/s) | state | rpm | pitch (deg) | P (W) | thrust (N) | Cp |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | tracking | 34.0 | 0.00 | 583 | 355 | 0.4491 |
| 5 | tracking | 56.6 | 0.00 | 2,700 | 985 | 0.4491 |
| 8 | tracking | 90.6 | 0.00 | 11,061 | 2,522 | 0.4491 |
| 11 | tracking | 124.6 | 0.00 | 28,753 | 4,768 | 0.4491 |
| 15 | regulated | 124.6 | 12.15 | 28,752 | 2,501 | 0.1771 |
| 20 | regulated | 124.6 | 19.52 | 28,751 | 1,952 | 0.0747 |
| 25 | regulated | 124.6 | 25.44 | 28,752 | 1,690 | 0.0383 |
| 30 | parked | 0.0 | 0.00 | 0 | 0 | 0.0000 |

## AEP - `python3 main.py aep --k 2 --mean 7`

Weibull scale c = 7.8987 m/s. AEP = 89,788.8 kWh/yr, capacity factor
0.3565 (0.5 m/s-step power curve, trapezoidal integration).

## Load envelope - `python3 main.py loads`

```
max_thrust_N          4768.4 at 11.0 m/s
max_torque_Nm         2203.5 at 22.0 m/s
max_root_flap_Nm      4510.6 per blade at 11.0 m/s
max_root_edge_Nm      599.5 per blade at 11.0 m/s
max_power_W           28756.3 at 22.0 m/s
```

(The 22 m/s maxima exceed the 11 m/s rated values by ~0.01% - the
pitch-regulation bisection tolerance; reported as computed.)

## Sensitivity (from `examples/output/sensitivity.csv`)

| Case | Cp_max | lambda_opt | P @ 8 m/s (W) | AEP (kWh/yr) | AEP delta |
| --- | --- | --- | --- | --- | --- |
| baseline | 0.4491 | 5.932 | 11,060.6 | 89,788.8 | 0.00% |
| air_density_1.00 | 0.4491 | 5.932 | 9,029.1 | 78,970.6 | -12.05% |
| cd_x1.5_rough | 0.4174 | 5.869 | 10,281.3 | 85,793.3 | -4.45% |
| pitch_offset_+1 | 0.4468 | 5.776 | 11,005.1 | 89,504.2 | -0.32% |
| pitch_offset_-1 | 0.4422 | 5.849 | 10,892.2 | 88,925.9 | -0.96% |
| cl_x0.90_derate | 0.4427 | 6.180 | 10,903.1 | 88,981.1 | -0.90% |

## Unit tests

`python3 -m unittest discover -s tests` - 123 tests, all passing
(recorded at release; see the repository test run).
