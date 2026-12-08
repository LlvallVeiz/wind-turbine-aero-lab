"""Rotor blade geometry from optimum BEM design relations.

The blade is designed at the Betz operating point a = 1/3 with wake
rotation. For each radius r with local tip-speed ratio
lambda_r = lambda_design * r / R:

* a' solves  lambda_r^2 * a' * (1 + a') = a * (1 - a)   (angular-momentum
  balance of the optimum rotor),
* inflow angle  phi = atan( (1 - a) / ((1 + a') * lambda_r) ),
* twist (built-in pitch)  beta = phi - alpha_design,
* chord from equating annular momentum thrust with blade-element thrust
  at the design point (drag neglected in the sizing step, as is standard
  for first-pass optimum design):

      c = 4 * pi * r * sin^2(phi) / (B * Cl_design * cos(phi))

  which is the optimum-solidity relation sigma = B*c/(2*pi*r) written
  for the chord. The chord is capped at ``MAX_CHORD`` near the root for
  manufacturability; the cap affects only the innermost elements, which
  contribute little power, and the cap is reported in the geometry table.
"""

import math
from dataclasses import dataclass

from . import constants as C


@dataclass(frozen=True)
class BladeElement:
    """One radial blade station (annulus midpoint)."""

    r: float  # m, annulus midpoint radius
    dr: float  # m, annulus width
    chord: float  # m
    twist_deg: float  # deg, built-in twist beta (pitch=0 reference)
    phi_design_deg: float  # deg, design inflow angle
    chord_capped: bool = False

    @property
    def solidity(self) -> float:
        """Local solidity sigma = B*c / (2*pi*r)."""
        return C.N_BLADES * self.chord / (2.0 * math.pi * self.r)


@dataclass(frozen=True)
class RotorGeometry:
    """Discretised rotor: a tuple of blade elements plus metadata."""

    elements: tuple
    radius: float = C.ROTOR_RADIUS
    hub_radius: float = C.HUB_RADIUS
    n_blades: int = C.N_BLADES
    design_lambda: float = C.DESIGN_LAMBDA
    design_alpha_deg: float = C.DESIGN_ALPHA_DEG

    @property
    def area(self) -> float:
        return math.pi * self.radius * self.radius

    def summary(self) -> dict:
        chords = [e.chord for e in self.elements]
        twists = [e.twist_deg for e in self.elements]
        return {
            "radius_m": self.radius,
            "hub_radius_m": self.hub_radius,
            "n_blades": self.n_blades,
            "n_elements": len(self.elements),
            "design_lambda": self.design_lambda,
            "design_alpha_deg": self.design_alpha_deg,
            "chord_root_m": chords[0],
            "chord_tip_m": chords[-1],
            "chord_max_m": max(chords),
            "twist_root_deg": twists[0],
            "twist_tip_deg": twists[-1],
            "n_capped": sum(1 for e in self.elements if e.chord_capped),
        }


def optimum_aprime(lambda_r: float, a: float = C.DESIGN_A) -> float:
    """Tangential induction a' of the optimum rotor at local lambda_r.

    Solves lambda_r^2 * a' * (1 + a') = a * (1 - a) for the positive root.
    """
    if lambda_r <= 0:
        raise ValueError("lambda_r must be positive")
    rhs = a * (1.0 - a) / (lambda_r * lambda_r)
    return 0.5 * (math.sqrt(1.0 + 4.0 * rhs) - 1.0)


def design_phi_deg(lambda_r: float, a: float = C.DESIGN_A) -> float:
    """Design inflow angle phi in degrees at local lambda_r."""
    ap = optimum_aprime(lambda_r, a)
    return math.degrees(math.atan2(1.0 - a, (1.0 + ap) * lambda_r))


def optimum_chord(r: float, phi_deg: float, cl_design: float = C.DESIGN_CL,
                  n_blades: int = C.N_BLADES) -> float:
    """Optimum chord from momentum/blade-element thrust equality."""
    phi = math.radians(phi_deg)
    return (4.0 * math.pi * r * math.sin(phi) ** 2
            / (n_blades * cl_design * math.cos(phi)))


def design_rotor(n_elements: int = C.N_ELEMENTS,
                 radius: float = C.ROTOR_RADIUS,
                 hub_radius: float = C.HUB_RADIUS,
                 design_lambda: float = C.DESIGN_LAMBDA,
                 design_alpha_deg: float = C.DESIGN_ALPHA_DEG,
                 cl_design: float = C.DESIGN_CL,
                 max_chord: float = C.MAX_CHORD) -> RotorGeometry:
    """Build the optimum-BEM blade geometry on ``n_elements`` annuli."""
    if n_elements < 4:
        raise ValueError("need at least 4 radial elements")
    if not (0.0 < hub_radius < radius):
        raise ValueError("hub_radius must be in (0, radius)")
    dr = (radius - hub_radius) / n_elements
    elements = []
    for i in range(n_elements):
        r = hub_radius + (i + 0.5) * dr
        lambda_r = design_lambda * r / radius
        phi = design_phi_deg(lambda_r)
        c = optimum_chord(r, phi, cl_design)
        capped = c > max_chord
        if capped:
            c = max_chord
        twist = phi - design_alpha_deg
        elements.append(BladeElement(r=r, dr=dr, chord=c, twist_deg=twist,
                                     phi_design_deg=phi, chord_capped=capped))
    return RotorGeometry(elements=tuple(elements), radius=radius,
                         hub_radius=hub_radius, design_lambda=design_lambda,
                         design_alpha_deg=design_alpha_deg)
