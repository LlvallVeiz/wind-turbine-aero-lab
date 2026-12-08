"""Physical constants and default rotor / operating parameters.

All values are SI. The default rotor is a small three-blade machine
(R = 5 m) using the NREL S809 airfoil section, designed at
lambda = 6 and alpha = 6.11 degrees (the measured S809 point with
Cl = 0.748, Cd = 0.0135 at Re = 300,000).
"""

import math

# --- Physics -------------------------------------------------------------
AIR_DENSITY = 1.225  # kg/m^3, sea-level standard density
BETZ_LIMIT = 16.0 / 27.0  # 0.592592..., actuator-disk maximum Cp
HOURS_PER_YEAR = 8760.0

# --- Rotor geometry (design defaults) ------------------------------------
N_BLADES = 3
ROTOR_RADIUS = 5.0  # m
HUB_RADIUS = 0.5  # m
DESIGN_LAMBDA = 6.0  # tip-speed ratio at the design point
DESIGN_ALPHA_DEG = 6.11  # deg, S809 measured point (Cl=0.748, Cd=0.0135)
DESIGN_CL = 0.748
DESIGN_CD = 0.0135
DESIGN_A = 1.0 / 3.0  # optimum axial induction factor (Betz point)
MAX_CHORD = 0.85  # m, root-chord cap for manufacturability (documented)
N_ELEMENTS = 40  # radial annuli used by the BEM solver by default

# --- Operation ------------------------------------------------------------
CUT_IN = 3.0  # m/s
RATED_WIND = 11.0  # m/s; rated power is the computed power at this speed
CUT_OUT = 25.0  # m/s
MAX_PITCH_DEG = 35.0  # pitch-search bound for above-rated regulation

# --- Wind resource (AEP defaults) -----------------------------------------
WEIBULL_K = 2.0
WEIBULL_MEAN = 7.0  # m/s

# --- Solver ----------------------------------------------------------------
BEM_TOL = 1e-6
BEM_MAX_ITER = 200
BEM_RELAX = 0.35  # under-relaxation factor for a / a' updates
GLAUERT_AC = 0.4  # axial induction above which the Buhl correction applies


def rotor_area(radius: float = ROTOR_RADIUS) -> float:
    """Swept area of the rotor disk in m^2."""
    return math.pi * radius * radius
