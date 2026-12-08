# Formulas used

All quantities SI. Angles in degrees at API boundaries, radians inside
the solver.

## Actuator disk

- Cp(a) = 4a(1-a)^2; CT(a) = 4a(1-a)
- Betz point: a = 1/3, Cp = 16/27 = 0.592593, CT = 8/9 = 0.888889

## Optimum blade design (`geometry.py`)

- lambda_r = lambda_design * r / R, a = 1/3
- a': lambda_r^2 * a'(1+a') = a(1-a)  (positive root)
- phi = atan2(1-a, (1+a')*lambda_r)
- twist beta = phi - alpha_design
- chord c = 4*pi*r*sin^2(phi) / (B*Cl_design*cos(phi)), capped at
  0.85 m near the root (cap flagged per element)
- solidity sigma = B*c/(2*pi*r)

## BEM annulus solve (`bem.py`, `losses.py`)

- phi = atan2(1-a, (1+a')*lambda_r); alpha = phi - (twist + pitch)
- Cn = Cl*cos(phi) + Cd*sin(phi); Cq = Cl*sin(phi) - Cd*cos(phi)
- Prandtl: f_tip = (B/2)(R-r)/(r*sin(phi)), F_tip = (2/pi)acos(e^-f);
  hub mirror with (r - R_hub); F = F_tip*F_hub
- Blade-element CT = sigma*Cn*(1-a)^2/sin^2(phi)
- Momentum CT(a) = 4a(1-a)F for a <= 0.4;
  Buhl: CT = 8/9 + (4F - 40/9)a + (50/9 - 4F)a^2 for a > 0.4
- a updated by inverting CT(a); a' = 1/(4F*sin(phi)cos(phi)/(sigma*Cq) - 1)
- Under-relaxation 0.35 (adaptive fallback x0.4), tolerance 1e-6,
  max 200 iterations per attempt; per-annulus converged flag
- W = U(1-a)/sin(phi); dT = B*0.5*rho*W^2*c*Cn*dr;
  dQ = B*0.5*rho*W^2*c*Cq*r*dr; dP = Omega*dQ
- Root moments per blade about R_hub:
  flap = sum (dT/B)(r - R_hub); edge = sum (dQ/(B*r))(r - R_hub)
- Cp = P/(0.5*rho*U^3*pi*R^2); CT = T/(0.5*rho*U^2*pi*R^2)

## Operation (`operation.py`)

- lambda_opt: golden-section maximisation of Cp(lambda) on [2, 12]
- Rated power: tracking power at rated wind (11 m/s), computed
- Tracking: Omega = lambda_opt*U/R for cut-in <= U <= rated wind
- Regulation: Omega = Omega_rated; pitch = feathered-side root of
  P(pitch) = P_rated (scan 2.5 deg steps + bisection to 1e-3 deg)
- Parked: P = 0 for U < 3 m/s or U > 25 m/s

## Weibull and AEP (`weibull.py`)

- f(U) = (k/c)(U/c)^(k-1) exp(-(U/c)^k); c = mean/Gamma(1+1/k)
- AEP = 8760 * integral P(U) f(U) dU (trapezoid on the power-curve
  table, kink points included)
- Capacity factor = AEP/(P_rated*8760)
