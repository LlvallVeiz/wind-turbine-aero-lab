"""Load envelope: extremes of thrust, torque, and blade-root moments.

The envelope is taken over the steady operating points of the power
curve (parked points contribute zeros). It is a steady aerodynamic
envelope only - no gust, turbulence, fatigue, or parked-storm cases -
and is reported as such.
"""

from dataclasses import dataclass


@dataclass
class LoadEnvelope:
    max_thrust: float
    u_at_max_thrust: float
    max_torque: float
    u_at_max_torque: float
    max_flap_moment: float  # per blade, about hub radius
    u_at_max_flap: float
    max_edge_moment: float
    u_at_max_edge: float
    max_power: float
    u_at_max_power: float

    def as_dict(self) -> dict:
        return {
            "max_thrust_N": self.max_thrust,
            "u_at_max_thrust_ms": self.u_at_max_thrust,
            "max_torque_Nm": self.max_torque,
            "u_at_max_torque_ms": self.u_at_max_torque,
            "max_root_flap_moment_Nm_per_blade": self.max_flap_moment,
            "u_at_max_flap_ms": self.u_at_max_flap,
            "max_root_edge_moment_Nm_per_blade": self.max_edge_moment,
            "u_at_max_edge_ms": self.u_at_max_edge,
            "max_power_W": self.max_power,
            "u_at_max_power_ms": self.u_at_max_power,
        }


def load_envelope(operating_points) -> LoadEnvelope:
    """Extremes over operating points that carry a BEM rotor result."""
    pts = [p for p in operating_points if p.rotor is not None]
    if not pts:
        raise ValueError("no operating points with rotor results")

    def extreme(key):
        best = max(pts, key=key)
        return key(best), best.wind_speed

    thrust, u_t = extreme(lambda p: p.thrust)
    torque, u_q = extreme(lambda p: p.torque)
    flap, u_f = extreme(lambda p: p.rotor.root_flap_moment)
    edge, u_e = extreme(lambda p: p.rotor.root_edge_moment)
    power, u_p = extreme(lambda p: p.power)
    return LoadEnvelope(thrust, u_t, torque, u_q, flap, u_f, edge, u_e,
                        power, u_p)


def radial_loads(rotor_result):
    """Radial distributions from a RotorResult.

    Returns a list of dicts with r, dT/dr (N/m, all blades), dQ/dr
    (N*m/m), dP/dr (W/m), a, a', alpha, Cl, Cd, F per annulus.
    """
    rows = []
    for x in rotor_result.annuli:
        rows.append({
            "r_m": x.r,
            "r_over_R": x.r / rotor_result.radius,
            "chord_m": x.chord,
            "twist_deg": x.twist_deg,
            "a": x.a,
            "aprime": x.aprime,
            "phi_deg": x.phi_deg,
            "alpha_deg": x.alpha_deg,
            "cl": x.cl,
            "cd": x.cd,
            "F": x.F,
            "dT_dr_N_per_m": x.dT / x.dr,
            "dQ_dr_Nm_per_m": x.dQ / x.dr,
            "dP_dr_W_per_m": x.dP / x.dr,
            "converged": x.converged,
        })
    return rows
