"""Steady blade-element momentum (BEM) solver.

For each annulus the solver iterates the axial induction a and the
tangential induction a' with under-relaxation:

    phi   = atan2(1 - a, (1 + a') * lambda_r)
    alpha = phi - (twist + pitch)
    Cn    = Cl*cos(phi) + Cd*sin(phi)     (normal / thrust direction)
    Cq    = Cl*sin(phi) - Cd*cos(phi)     (tangential / torque direction)
    sigma = B*c / (2*pi*r)
    CT    = sigma * Cn * (1 - a)^2 / sin^2(phi)     (blade element)
    a     <- inversion of momentum CT(a) with Prandtl F and Buhl branch
    a'    <- 1 / (4*F*sin(phi)*cos(phi) / (sigma*Cq) - 1)

Convergence is declared when both |da| and |da'| fall below the
tolerance; every annulus carries a ``converged`` flag and the rotor
result reports how many annuli converged. Loads are integrated from the
blade-element section forces (not from momentum), so the two thrust
estimates can be cross-checked in the validation suite.

Guards (documented, exercised only off-design): if Cn <= 0 the momentum
inversion returns a = 0 for that annulus; if Cq <= 0 the tangential
induction update is set to 0. Induction factors are clamped to
a in [0, 0.99] and a' in [-0.5, 2.0] during iteration.
"""

import math
from dataclasses import dataclass, field

from . import constants as C
from .geometry import RotorGeometry
from .losses import induction_from_ct, total_loss
from .polar import AirfoilPolar


@dataclass
class AnnulusResult:
    """Solved state of one annulus."""

    r: float
    dr: float
    chord: float
    twist_deg: float
    a: float
    aprime: float
    phi_deg: float
    alpha_deg: float
    cl: float
    cd: float
    F: float
    cn: float
    cq: float
    dT: float  # N, total thrust contribution (all blades)
    dQ: float  # N*m, total torque contribution (all blades)
    dP: float  # W, power contribution
    iterations: int
    converged: bool
    polar_extrapolated: bool = False


@dataclass
class RotorResult:
    """Integrated rotor performance at one operating point."""

    wind_speed: float
    omega: float  # rad/s
    pitch_deg: float
    power: float  # W
    thrust: float  # N
    torque: float  # N*m
    cp: float
    ct: float
    lam: float  # tip-speed ratio
    root_flap_moment: float  # N*m per blade, about the hub radius
    root_edge_moment: float  # N*m per blade, about the hub radius
    n_converged: int
    n_elements: int
    radius: float = C.ROTOR_RADIUS
    annuli: list = field(default_factory=list)

    @property
    def all_converged(self) -> bool:
        return self.n_converged == self.n_elements

    @property
    def rpm(self) -> float:
        return self.omega * 60.0 / (2.0 * math.pi)

    @property
    def tip_speed(self) -> float:
        return self.omega * C.ROTOR_RADIUS


def _iterate_annulus(element, wind_speed, omega, pitch_deg, polar,
                     rho, radius, hub_radius, n_blades, tol, max_iter,
                     relax, a0, ap0) -> dict:
    """One fixed-point attempt; returns {a, ap, converged, iterations}."""
    r, chord = element.r, element.chord
    beta = math.radians(element.twist_deg + pitch_deg)
    lam_r = omega * r / wind_speed
    sigma = n_blades * chord / (2.0 * math.pi * r)
    a, ap = a0, ap0
    converged = False
    it = 0
    for it in range(1, max_iter + 1):
        phi = math.atan2(1.0 - a, (1.0 + ap) * lam_r)
        alpha = phi - beta
        pp = polar.lookup(math.degrees(alpha))
        sin_phi, cos_phi = math.sin(phi), math.cos(phi)
        cn = pp.cl * cos_phi + pp.cd * sin_phi
        cq = pp.cl * sin_phi - pp.cd * cos_phi
        F = total_loss(r, phi, radius, hub_radius, n_blades)
        if cn > 0.0 and sin_phi > 1e-9:
            ct_blade = sigma * cn * (1.0 - a) ** 2 / (sin_phi * sin_phi)
            a_new = induction_from_ct(ct_blade, F)
        else:
            a_new = 0.0
        if cq > 1e-9 and sin_phi > 1e-9:
            denom = 4.0 * F * sin_phi * cos_phi / (sigma * cq) - 1.0
            ap_new = 1.0 / denom if abs(denom) > 1e-9 else ap
        else:
            ap_new = 0.0
        a_new = min(max(a_new, 0.0), 0.99)
        ap_new = min(max(ap_new, -0.5), 2.0)
        da = relax * (a_new - a)
        dap = relax * (ap_new - ap)
        a += da
        ap += dap
        if abs(da) < tol and abs(dap) < tol:
            converged = True
            break
    return {"a": a, "ap": ap, "converged": converged, "iterations": it}


def solve_annulus(element, wind_speed, omega, pitch_deg, polar: AirfoilPolar,
                  rho: float = C.AIR_DENSITY, radius: float = C.ROTOR_RADIUS,
                  hub_radius: float = C.HUB_RADIUS,
                  n_blades: int = C.N_BLADES,
                  tol: float = C.BEM_TOL, max_iter: int = C.BEM_MAX_ITER,
                  relax: float = C.BEM_RELAX) -> AnnulusResult:
    """Solve one annulus; returns forces integrated over its width dr."""
    r, dr, chord = element.r, element.dr, element.chord
    beta = math.radians(element.twist_deg + pitch_deg)
    lam_r = omega * r / wind_speed
    sigma = n_blades * chord / (2.0 * math.pi * r)

    # Robustness fallback: if the fixed-point iteration has not converged
    # with the requested relaxation, retry from the last state with a
    # smaller relaxation factor (the innermost annulus, where hub loss
    # makes F small, is the usual case). The converged flag always
    # reflects the final attempt honestly.
    state = _iterate_annulus(element, wind_speed, omega, pitch_deg, polar,
                             rho, radius, hub_radius, n_blades, tol,
                             max_iter, relax, 0.3, 0.01)
    attempts = 1
    while not state["converged"] and attempts < 3:
        state = _iterate_annulus(element, wind_speed, omega, pitch_deg,
                                 polar, rho, radius, hub_radius, n_blades,
                                 tol, max_iter, relax * (0.4 ** attempts),
                                 state["a"], state["ap"])
        attempts += 1
    a, ap = state["a"], state["ap"]
    converged = state["converged"]
    it = state["iterations"]

    # Final section forces from the converged (or last) state.
    phi = math.atan2(1.0 - a, (1.0 + ap) * lam_r)
    alpha = phi - beta
    pp = polar.lookup(math.degrees(alpha))
    cl, cd, extrapolated = pp.cl, pp.cd, pp.extrapolated
    sin_phi, cos_phi = math.sin(phi), math.cos(phi)
    cn = cl * cos_phi + cd * sin_phi
    cq = cl * sin_phi - cd * cos_phi
    F = total_loss(r, phi, radius, hub_radius, n_blades)
    W = wind_speed * (1.0 - a) / sin_phi if sin_phi > 1e-9 else 0.0
    q = 0.5 * rho * W * W
    dT = n_blades * q * chord * cn * dr
    dQ = n_blades * q * chord * cq * r * dr
    return AnnulusResult(
        r=r, dr=dr, chord=chord, twist_deg=element.twist_deg,
        a=a, aprime=ap, phi_deg=math.degrees(phi),
        alpha_deg=math.degrees(alpha), cl=cl, cd=cd, F=F, cn=cn, cq=cq,
        dT=dT, dQ=dQ, dP=omega * dQ, iterations=it, converged=converged,
        polar_extrapolated=extrapolated)


def solve_rotor(geometry: RotorGeometry, polar: AirfoilPolar,
                wind_speed: float, omega: float, pitch_deg: float = 0.0,
                rho: float = C.AIR_DENSITY,
                tol: float = C.BEM_TOL, max_iter: int = C.BEM_MAX_ITER,
                relax: float = C.BEM_RELAX) -> RotorResult:
    """Solve the whole rotor at one (wind speed, rotor speed, pitch)."""
    if wind_speed <= 0:
        raise ValueError("wind_speed must be positive")
    if omega < 0:
        raise ValueError("omega must be non-negative")
    annuli = [
        solve_annulus(e, wind_speed, omega, pitch_deg, polar, rho=rho,
                      radius=geometry.radius, hub_radius=geometry.hub_radius,
                      n_blades=geometry.n_blades, tol=tol,
                      max_iter=max_iter, relax=relax)
        for e in geometry.elements
    ]
    thrust = sum(x.dT for x in annuli)
    torque = sum(x.dQ for x in annuli)
    power = omega * torque
    area = geometry.area
    cp = power / (0.5 * rho * wind_speed ** 3 * area)
    ct = thrust / (0.5 * rho * wind_speed ** 2 * area)
    # Per-blade root bending moments about the hub radius: flapwise from
    # the axial force, edgewise from the tangential force dQ/(B*r).
    flap = sum((x.dT / geometry.n_blades) * (x.r - geometry.hub_radius)
               for x in annuli)
    edge = sum((x.dQ / (geometry.n_blades * x.r)) * (x.r - geometry.hub_radius)
               for x in annuli)
    return RotorResult(
        wind_speed=wind_speed, omega=omega, pitch_deg=pitch_deg,
        power=power, thrust=thrust, torque=torque, cp=cp, ct=ct,
        lam=omega * geometry.radius / wind_speed,
        root_flap_moment=flap, root_edge_moment=edge,
        n_converged=sum(1 for x in annuli if x.converged),
        n_elements=len(annuli), radius=geometry.radius, annuli=annuli)
