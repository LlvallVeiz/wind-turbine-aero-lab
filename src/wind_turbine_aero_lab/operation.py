"""Operating strategy: lambda tracking below rated, pitch regulation above.

Strategy (steady, textbook pitch-regulated variable-speed operation):

* ``U < cut_in`` or ``U > cut_out``: parked, power 0.
* ``cut_in <= U <= rated_wind``: variable speed at the Cp-optimal
  tip-speed ratio lambda_opt (found once by golden-section maximisation
  of Cp(lambda); in BEM without Reynolds effects Cp depends only on
  lambda and pitch, so lambda_opt is wind-speed independent).
* ``rated_wind < U <= cut_out``: constant rotor speed
  omega_rated = lambda_opt * rated_wind / R and pitch regulation: the
  pitch angle is chosen so the aerodynamic power equals the rated
  power. Rated power itself is *computed* as the tracking power at
  ``rated_wind`` (never prescribed), unless an override is supplied for
  sensitivity studies.

Pitch regulation detail: at high wind speed and fixed rotor speed the
power-vs-pitch curve is non-monotonic (at pitch 0 the inboard sections
are deeply stalled, so initial feathering first *raises* power). The
regulator therefore scans pitch from the offset to the maximum pitch,
finds the last downward crossing of the rated power (the feathered-side
root), and refines it by bisection. If no crossing exists because even
the pitch-maximum power is below rated (possible in derated sensitivity
cases), the turbine stays at the pitch offset and produces what it can.
"""

import math
from dataclasses import dataclass

from . import constants as C
from .bem import RotorResult, solve_rotor
from .config import TurbineConfig
from .geometry import RotorGeometry, design_rotor
from .polar import AirfoilPolar


@dataclass
class OperatingPoint:
    """One point on the operating envelope."""

    wind_speed: float
    state: str  # "parked" | "tracking" | "regulated" | "below_rated_cap"
    omega: float
    pitch_deg: float
    power: float
    thrust: float
    torque: float
    cp: float
    ct: float
    rotor: RotorResult = None  # full BEM result when operating

    @property
    def rpm(self) -> float:
        return self.omega * 60.0 / (2.0 * math.pi)


class OperationModel:
    """Bundles geometry + polar + config into an operating model."""

    def __init__(self, config: TurbineConfig = TurbineConfig(),
                 geometry: RotorGeometry = None, polar: AirfoilPolar = None):
        config.validate()
        self.config = config
        self.geometry = geometry or design_rotor(
            n_elements=config.n_elements, radius=config.radius,
            hub_radius=config.hub_radius,
            design_lambda=config.design_lambda,
            design_alpha_deg=config.design_alpha_deg)
        self.polar = polar or AirfoilPolar(cl_scale=config.cl_scale,
                                           cd_scale=config.cd_scale)
        self._lambda_opt = None
        self._rated_power = None

    # -- basic solves ------------------------------------------------------
    def solve(self, wind_speed: float, omega: float,
              pitch_deg: float = 0.0) -> RotorResult:
        return solve_rotor(self.geometry, self.polar, wind_speed, omega,
                           pitch_deg=pitch_deg, rho=self.config.rho)

    def cp_at_lambda(self, lam: float, wind_speed: float = 8.0,
                     pitch_deg: float = 0.0) -> float:
        omega = lam * wind_speed / self.geometry.radius
        return self.solve(wind_speed, omega, pitch_deg).cp

    def cp_curve(self, lambdas, wind_speed: float = 8.0, pitch_deg: float = 0.0):
        """Return [(lambda, Cp, Ct)] over the given lambda values."""
        out = []
        for lam in lambdas:
            res = self.solve(wind_speed, lam * wind_speed / self.geometry.radius,
                             pitch_deg)
            out.append((lam, res.cp, res.ct))
        return out

    def lambda_optimum(self):
        """(lambda_opt, Cp_max) by golden-section search on Cp(lambda)."""
        if self._lambda_opt is not None:
            return self._lambda_opt
        lo, hi = 2.0, 12.0
        gr = (math.sqrt(5.0) - 1.0) / 2.0
        x1 = hi - gr * (hi - lo)
        x2 = lo + gr * (hi - lo)
        f1 = self.cp_at_lambda(x1, pitch_deg=self.config.pitch_offset_deg)
        f2 = self.cp_at_lambda(x2, pitch_deg=self.config.pitch_offset_deg)
        for _ in range(40):
            if hi - lo < 1e-4:
                break
            if f1 < f2:
                lo = x1
                x1, f1 = x2, f2
                x2 = lo + gr * (hi - lo)
                f2 = self.cp_at_lambda(x2, pitch_deg=self.config.pitch_offset_deg)
            else:
                hi = x2
                x2, f2 = x1, f1
                x1 = hi - gr * (hi - lo)
                f1 = self.cp_at_lambda(x1, pitch_deg=self.config.pitch_offset_deg)
        lam = 0.5 * (lo + hi)
        cp = self.cp_at_lambda(lam, pitch_deg=self.config.pitch_offset_deg)
        self._lambda_opt = (lam, cp)
        return self._lambda_opt

    @property
    def omega_rated(self) -> float:
        lam_opt, _ = self.lambda_optimum()
        return lam_opt * self.config.rated_wind / self.geometry.radius

    def rated_power(self) -> float:
        """Rated power: computed tracking power at rated_wind (or override)."""
        if self.config.rated_power_override is not None:
            return self.config.rated_power_override
        if self._rated_power is None:
            lam_opt, _ = self.lambda_optimum()
            u = self.config.rated_wind
            res = self.solve(u, lam_opt * u / self.geometry.radius,
                             self.config.pitch_offset_deg)
            self._rated_power = res.power
        return self._rated_power

    # -- pitch regulation ----------------------------------------------------
    def regulate_pitch(self, wind_speed: float):
        """Return (pitch_deg, RotorResult) holding rated power at omega_rated.

        Scans for the feathered-side crossing of rated power, then
        bisects. Falls back to the pitch offset when rated power is
        unreachable at this wind speed.
        """
        cfg = self.config
        rated = self.rated_power()
        omega = self.omega_rated
        p0 = cfg.pitch_offset_deg
        p_max = C.MAX_PITCH_DEG
        step = 2.5
        pitches = []
        p = p0
        while p < p_max - 1e-9:
            pitches.append(p)
            p += step
        pitches.append(p_max)
        results = [self.solve(wind_speed, omega, pp) for pp in pitches]
        # Last downward crossing of rated power.
        bracket = None
        for i in range(len(pitches) - 1):
            if results[i].power >= rated and results[i + 1].power < rated:
                bracket = (pitches[i], pitches[i + 1], results[i], results[i + 1])
        if bracket is None:
            # Rated unreachable (or never exceeded): stay at the offset.
            return p0, results[0]
        lo, hi, res_lo, _ = bracket
        for _ in range(24):
            mid = 0.5 * (lo + hi)
            res_mid = self.solve(wind_speed, omega, mid)
            if res_mid.power >= rated:
                lo, res_lo = mid, res_mid
            else:
                hi = mid
            if hi - lo < 1e-3:
                break
        pitch = 0.5 * (lo + hi)
        return pitch, self.solve(wind_speed, omega, pitch)

    # -- operating point / power curve ---------------------------------------
    def operating_point(self, wind_speed: float) -> OperatingPoint:
        cfg = self.config
        u = float(wind_speed)
        if u < cfg.cut_in or u > cfg.cut_out:
            return OperatingPoint(u, "parked", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        lam_opt, _ = self.lambda_optimum()
        if u <= cfg.rated_wind:
            omega = lam_opt * u / self.geometry.radius
            res = self.solve(u, omega, cfg.pitch_offset_deg)
            return OperatingPoint(u, "tracking", omega, cfg.pitch_offset_deg,
                                  res.power, res.thrust, res.torque,
                                  res.cp, res.ct, res)
        pitch, res = self.regulate_pitch(u)
        state = "regulated" if abs(res.power - self.rated_power()) <= 0.02 * self.rated_power() else "below_rated_cap"
        return OperatingPoint(u, state, self.omega_rated, pitch,
                              res.power, res.thrust, res.torque,
                              res.cp, res.ct, res)

    def power_curve(self, u_max: float = 30.0, step: float = 0.5):
        """Operating points from 0 to u_max inclusive (kinks included)."""
        cfg = self.config
        speeds = set()
        n = int(round(u_max / step))
        for i in range(n + 1):
            speeds.add(round(i * step, 10))
        for kink in (cfg.cut_in, cfg.rated_wind, cfg.cut_out):
            if kink <= u_max:
                speeds.add(kink)
        return [self.operating_point(u) for u in sorted(speeds)]
