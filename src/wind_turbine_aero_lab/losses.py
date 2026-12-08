"""Prandtl tip/hub loss factors and the Buhl high-thrust correction.

Prandtl's tip-loss factor for a B-blade rotor,

    f_tip = (B/2) * (R - r) / (r * sin(phi))
    F_tip = (2/pi) * acos(exp(-f_tip))

tends to 0 at the tip (r -> R) and to 1 away from it. The hub-loss
factor is the mirror form with (r - R_hub). The combined factor
F = F_tip * F_hub scales the annular momentum balance.

For heavily loaded annuli (axial induction a > 0.4) the simple momentum
relation CT = 4*a*(1-a)*F is replaced by Buhl's polynomial fit of the
Glauert empirical curve (as used in NREL AeroDyn):

    CT = 8/9 + (4F - 40/9) * a + (50/9 - 4F) * a^2

which matches 4*a*(1-a) at a = 0.4 (CT = 0.96 for F = 1) and reaches
CT = 2 at a = 1.
"""

import math

from . import constants as C


def _prandtl(f: float) -> float:
    """(2/pi)*acos(exp(-f)) with f clamped to >= 0."""
    f = max(f, 0.0)
    return (2.0 / math.pi) * math.acos(min(1.0, math.exp(-f)))


def tip_loss(r: float, phi_rad: float, radius: float = C.ROTOR_RADIUS,
             n_blades: int = C.N_BLADES) -> float:
    """Prandtl tip-loss factor F_tip in [0, 1]; exactly 0 at r = R."""
    if r >= radius:
        return 0.0
    sin_phi = max(math.sin(phi_rad), 1e-9)
    f = 0.5 * n_blades * (radius - r) / (r * sin_phi)
    return _prandtl(f)


def hub_loss(r: float, phi_rad: float, hub_radius: float = C.HUB_RADIUS,
             n_blades: int = C.N_BLADES) -> float:
    """Prandtl hub-loss factor F_hub in [0, 1]; exactly 0 at r = R_hub."""
    if r <= hub_radius:
        return 0.0
    sin_phi = max(math.sin(phi_rad), 1e-9)
    f = 0.5 * n_blades * (r - hub_radius) / (r * sin_phi)
    return _prandtl(f)


def total_loss(r: float, phi_rad: float, radius: float = C.ROTOR_RADIUS,
               hub_radius: float = C.HUB_RADIUS,
               n_blades: int = C.N_BLADES) -> float:
    """Combined Prandtl factor F = F_tip * F_hub."""
    return (tip_loss(r, phi_rad, radius, n_blades)
            * hub_loss(r, phi_rad, hub_radius, n_blades))


def momentum_ct(a: float, F: float) -> float:
    """Annular thrust coefficient from momentum theory (with Buhl branch)."""
    if a <= C.GLAUERT_AC:
        return 4.0 * a * (1.0 - a) * F
    return (8.0 / 9.0 + (4.0 * F - 40.0 / 9.0) * a
            + (50.0 / 9.0 - 4.0 * F) * a * a)


def induction_from_ct(ct: float, F: float) -> float:
    """Invert the momentum CT(a) relation (Buhl quadratic above a=0.4).

    Returns a in [0, 0.99]. For CT <= 0 the annulus produces no (or
    negative) thrust and a = 0 is returned; the blade-element loads are
    still computed from the section forces, so negative-thrust annuli
    remain visible in the load output.
    """
    if ct <= 0.0 or F <= 0.0:
        return 0.0
    # Standard branch: ct = 4 F a (1-a)  ->  a = (1 - sqrt(1 - ct/F)) / 2
    ratio = ct / F
    if ratio <= 0.96:  # ct at a=0.4 is 0.96*F
        return 0.5 * (1.0 - math.sqrt(max(0.0, 1.0 - ratio)))
    # Buhl branch: (50/9 - 4F) a^2 + (4F - 40/9) a + (8/9 - ct) = 0
    qa = 50.0 / 9.0 - 4.0 * F
    qb = 4.0 * F - 40.0 / 9.0
    qc = 8.0 / 9.0 - ct
    disc = qb * qb - 4.0 * qa * qc
    if disc < 0.0 or qa == 0.0:
        return 0.99
    root = (-qb + math.sqrt(disc)) / (2.0 * qa)
    return min(max(root, C.GLAUERT_AC), 0.99)


def actuator_disk_cp(a: float) -> float:
    """Ideal actuator-disk power coefficient Cp = 4a(1-a)^2."""
    return 4.0 * a * (1.0 - a) ** 2


def actuator_disk_ct(a: float) -> float:
    """Ideal actuator-disk thrust coefficient CT = 4a(1-a)."""
    return 4.0 * a * (1.0 - a)
