# Research background

This lab implements the classical steady blade-element momentum (BEM)
method for a small horizontal-axis wind turbine rotor. This document
summarises the theory the code follows and lists the sources it was
checked against. Everything claimed here is standard textbook BEM; the
novel part of this repository is only the clean-room, standard-library
implementation and its validation suite.

## Actuator disk and the Betz limit

Momentum theory models the rotor as an actuator disk that slows the
wind from U to U(1-a) at the disk and U(1-2a) in the far wake, where a
is the axial induction factor. The extracted power coefficient is

    Cp = 4a(1-a)^2,        CT = 4a(1-a)

maximised at a = 1/3, giving the Betz limit Cp,max = 16/27 = 0.5926
and CT = 8/9. No steady rotor in uniform flow can exceed this; the
validation suite checks both the hand values and that the computed
rotor Cp stays below the limit.

## Blade-element momentum theory

BEM combines the annular momentum balance with blade-element section
forces. For an annulus at radius r with local tip-speed ratio
lambda_r = Omega*r/U, inflow angle phi = atan2(1-a, (1+a')*lambda_r),
angle of attack alpha = phi - beta (beta = twist + pitch), and section
coefficients Cl(alpha), Cd(alpha):

    Cn = Cl*cos(phi) + Cd*sin(phi)      (normal, thrust direction)
    Cq = Cl*sin(phi) - Cd*cos(phi)      (tangential, torque direction)
    sigma = B*c/(2*pi*r)                (local solidity)

Equating blade-element thrust with annular momentum thrust gives the
induction updates used in `bem.py`, including the tangential induction
a' that accounts for wake rotation. The optimum-rotor design relations
in `geometry.py` (a = 1/3, lambda_r^2 a'(1+a') = a(1-a), chord from
thrust equality) are the standard first-pass sizing equations.

## Tip and hub loss (Prandtl)

A finite number of blades sheds a helical wake; Prandtl's correction
scales the momentum balance by

    f = (B/2)*(R-r)/(r*sin(phi)),   F = (2/pi)*acos(exp(-f))

with the mirror form at the hub. F -> 0 at the tip and F -> 1 inboard.
Tip-loss modelling is the largest single correction to ideal BEM for
three-blade rotors; the literature compares Prandtl's form with
refinements (e.g. Shen et al.) and evaluates their effect on predicted
power and loads. This lab uses the classical Prandtl form for both tip
and hub and documents that choice.

## High-thrust correction (Glauert / Buhl)

Simple momentum theory breaks down for a >~ 0.4 (the turbulent-wake
state). Following the empirical Glauert curve as fitted by Buhl (the
form used in NREL's AeroDyn), the annular thrust relation becomes

    CT = 8/9 + (4F - 40/9)*a + (50/9 - 4F)*a^2     (a > 0.4)

which is continuous with 4a(1-a)F at a = 0.4 (CT = 0.96 for F = 1) and
reaches CT = 2 at a = 1. `losses.py` implements both the forward
relation and its inversion.

## Airfoil data: NREL S809

The S809 is a 21%-thick laminar-flow section designed at NREL for
wind-turbine blades and measured in the Colorado State University wind
tunnel. The polar bundled in `data/s809_polar.csv` is the measured
Re = 300,000 table (alpha from 0 to 90 degrees, including the stall
collapse near 16 degrees and the deep-stall branch) as tabulated in
the DOE/NREL UAE machine-data document. The design point used here,
alpha = 6.11 degrees (Cl = 0.748, Cd = 0.0135, Cl/Cd = 55.4), is the
measured best-glide node. The source table contains no negative-alpha
measurements; the code's negative-alpha extrapolation is documented in
`polar.py` and flagged in results, and must not be read as data.

## Operating strategy and energy yield

Below rated wind speed the rotor tracks the Cp-optimal tip-speed ratio
(variable speed); above rated it holds constant speed and feathers the
pitch to cap power at the rated value (computed here at 11 m/s, not
prescribed). Cut-in 3 m/s and cut-out 25 m/s are conventional small-
turbine values. Annual energy production integrates the power curve
against a Weibull wind distribution (k = 2, mean 7 m/s by default):

    AEP = 8760 * integral P(U) f(U) dU,   f = Weibull pdf

with scale c = mean/Gamma(1+1/k). For scale context only: the NREL
5 MW reference turbine (R = 63 m, rated 11.4 m/s, cut-out 25 m/s) uses
the same operating philosophy at utility scale; this lab's 10 m rotor
is a small-turbine analogue, not a scaled copy.

## Limitations of the model class

Steady BEM assumes axisymmetric, uniform, incompressible inflow; rigid
blades; 2-D section data applied stripwise; and no dynamic stall,
yaw, shear, turbulence, tower shadow, aeroelastic deflection, or
drivetrain losses. Predicted Cp values around 0.44-0.45 for a
well-designed three-blade rotor with a real (draggy) polar are
consistent with the BEM literature; certified design requires
higher-fidelity aeroelastic simulation and testing.

## References

1. Shen, W. Z., Mikkelsen, R., Sorensen, J. N., Bak, C. - tip-loss
   correction article (hosted copy):
   https://de.scribd.com/doc/88056648/Tip-Loss-Article
2. Evaluation of Tip Loss Corrections for Wind Turbine Performance
   (Applied Sciences, MDPI):
   https://mdpi-res.com/d_attachment/applsci/applsci-09-04919/article_deploy/applsci-09-04919.pdf
3. El Khchine, Y., Sriti, M. - BEM-based wind turbine blade
   optimisation (IJRES):
   https://iaras.org/iaras/filedownloads/ijres/2017/020-0013(2017).pdf
4. Betz's law:
   https://en.wikipedia.org/wiki/Betz's_law
5. Blade element momentum theory:
   https://en.wikipedia.org/wiki/Blade_Element_Momentum_Theory
6. S809 / UAE machine data (U.S. DOE / NREL):
   https://wdh.energy.gov/docs/uae6/MachineData.pdf
7. NREL 5 MW reference turbine specifications (NLR document):
   https://docs.nlr.gov/docs/fy19osti/72760.pdf
