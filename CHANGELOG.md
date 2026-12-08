# Changelog

## 1.0.0 - 2026-12-01

Initial release.

- Measured S809 polar (Re = 300,000) with exact-node linear
  interpolation and documented negative-alpha extrapolation.
- Optimum-BEM blade design (a = 1/3, lambda_design = 6,
  alpha_design = 6.11 deg) with a flagged 0.85 m root-chord cap.
- Steady BEM solver: Prandtl tip/hub loss, Buhl high-thrust
  correction, under-relaxed induction iteration with per-annulus
  convergence flags.
- Operating strategy: lambda-optimal tracking below rated, constant
  speed + feathered-root pitch regulation above rated, computed
  rated power at 11 m/s, cut-in 3 m/s, cut-out 25 m/s.
- Cp-lambda curve, power curve, Weibull AEP + capacity factor,
  steady load envelope, radial load distributions, sensitivity
  cases (density, drag x1.5, pitch offsets, lift derate).
- Markdown/HTML reports with dependency-free SVG charts.
- CLI: analyze, cp-curve, power-curve, aep, loads, sensitivity,
  validate, report.
- 123 unit tests and a 13-check hand-verifiable validation suite,
  all passing. Cp_max = 0.4491 at lambda = 5.932; rated power
  28,753 W; AEP 89,789 kWh/yr (Weibull k=2, mean 7 m/s).
