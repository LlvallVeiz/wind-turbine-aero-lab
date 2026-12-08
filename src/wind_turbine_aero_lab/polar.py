"""Airfoil polar handling: measured S809 data with linear interpolation.

The bundled polar (``data/s809_polar.csv``) is the measured S809 section
data at Re = 300,000 (Colorado State University wind tunnel, as tabulated
in the DOE/NREL UAE machine-data document; see docs/RESEARCH.md).

Interpolation is piecewise linear between measured points and reproduces
the measured values exactly at the nodes. Outside the measured range:

* ``alpha > 90 deg``: clamped to the 90-degree point (the solver never
  legitimately needs alpha beyond 90 degrees for this rotor).
* ``alpha < 0 deg``: **no negative-alpha measurements are present in the
  source table.** Values are extrapolated linearly using the slope of the
  first measured segment (0 to 1.99 deg) and the query alpha is clamped
  to -30 deg. This is an honest, documented extrapolation - it is only
  exercised at strongly feathered pitch settings and is flagged in the
  reports. It must not be read as measured data.
"""

import csv
import math
from dataclasses import dataclass
from pathlib import Path

# Measured S809 points (alpha_deg, Cl, Cd), Re = 300,000. This table is
# the in-code mirror of data/s809_polar.csv; a test asserts they match.
S809_POINTS = (
    (0.0, 0.105, 0.0117),
    (1.99, 0.307, 0.0116),
    (4.08, 0.545, 0.0139),
    (6.11, 0.748, 0.0135),
    (8.14, 0.880, 0.0198),
    (10.2, 0.878, 0.0360),
    (11.2, 0.870, 0.0446),
    (12.2, 0.854, 0.0496),
    (13.1, 0.877, 0.0619),
    (14.1, 0.894, 0.0731),
    (15.2, 0.891, 0.0865),
    (16.3, 0.745, 0.2200),
    (17.2, 0.591, 0.2480),
    (18.1, 0.592, 0.2650),
    (19.2, 0.580, 0.2790),
    (20.2, 0.604, 0.2980),
    (22.1, 0.588, 0.3230),
    (26.2, 0.669, 0.4120),
    (30.2, 0.946, 0.6330),
    (35.2, 1.020, 0.7990),
    (40.3, 1.080, 0.9830),
    (45.2, 1.230, 1.3100),
    (50.0, 1.210, 1.5100),
    (60.0, 1.050, 1.8600),
    (69.9, 0.805, 2.2700),
    (80.0, 0.456, 2.1600),
    (90.0, 0.128, 2.2400),
)

ALPHA_MIN_EXTRAP = -30.0  # deg, clamp for negative-alpha extrapolation


@dataclass(frozen=True)
class PolarPoint:
    """Lift/drag coefficients at one angle of attack."""

    alpha_deg: float
    cl: float
    cd: float
    extrapolated: bool = False


class AirfoilPolar:
    """Piecewise-linear airfoil polar with optional Cl/Cd scaling.

    ``cl_scale`` and ``cd_scale`` support sensitivity studies (e.g.
    ``cd_scale=1.5`` for a roughened blade). Scaling is applied after
    interpolation so node-exactness tests use the unscaled polar.
    """

    def __init__(self, points=S809_POINTS, cl_scale: float = 1.0, cd_scale: float = 1.0):
        pts = sorted((float(a), float(cl), float(cd)) for a, cl, cd in points)
        if len(pts) < 2:
            raise ValueError("polar needs at least two points")
        for (a0, _, _), (a1, _, _) in zip(pts, pts[1:]):
            if a1 <= a0:
                raise ValueError("polar alpha values must be strictly increasing")
        self._points = pts
        self.cl_scale = float(cl_scale)
        self.cd_scale = float(cd_scale)

    @property
    def points(self):
        """The (alpha, Cl, Cd) node table, unscaled."""
        return tuple(self._points)

    @property
    def alpha_range(self):
        return self._points[0][0], self._points[-1][0]

    def lookup(self, alpha_deg: float) -> PolarPoint:
        """Return Cl/Cd at ``alpha_deg`` (see module docstring for edges)."""
        pts = self._points
        a = float(alpha_deg)
        extrapolated = False
        if a <= pts[0][0]:
            if a < pts[0][0]:
                extrapolated = True
            a_eff = max(a, ALPHA_MIN_EXTRAP) if a < pts[0][0] else a
            (a0, cl0, cd0), (a1, cl1, cd1) = pts[0], pts[1]
            t = (a_eff - a0) / (a1 - a0)
            cl = cl0 + t * (cl1 - cl0)
            cd = cd0 + t * (cd1 - cd0)
            cd = max(cd, 0.001)  # drag stays positive under extrapolation
        elif a >= pts[-1][0]:
            extrapolated = a > pts[-1][0]
            _, cl, cd = pts[-1]
        else:
            # Binary search for the bracketing segment.
            lo, hi = 0, len(pts) - 1
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if pts[mid][0] <= a:
                    lo = mid
                else:
                    hi = mid
            (a0, cl0, cd0), (a1, cl1, cd1) = pts[lo], pts[hi]
            t = (a - a0) / (a1 - a0)
            cl = cl0 + t * (cl1 - cl0)
            cd = cd0 + t * (cd1 - cd0)
        return PolarPoint(a, cl * self.cl_scale, cd * self.cd_scale, extrapolated)

    def cl_cd(self, alpha_deg: float):
        """Convenience: return (Cl, Cd) only."""
        p = self.lookup(alpha_deg)
        return p.cl, p.cd

    def best_glide(self):
        """Measured node with maximum Cl/Cd, as (alpha, Cl, Cd, Cl/Cd)."""
        best = max(self._points, key=lambda p: p[1] / p[2] if p[2] > 0 else -math.inf)
        return best[0], best[1], best[2], best[1] / best[2]

    def stall_alpha(self):
        """Alpha of the pre-stall Cl maximum (first local max before drop).

        The S809 table peaks at 8.14 deg (Cl=0.880), dips slightly, then
        collapses at 16.3 deg. We report the alpha where Cl first reaches
        its pre-collapse maximum in the 0..20 deg window.
        """
        window = [p for p in self._points if 0.0 <= p[0] <= 20.0]
        peak = max(window, key=lambda p: p[1])
        return peak[0], peak[1]


def load_polar_csv(path) -> AirfoilPolar:
    """Load a polar from a CSV file with alpha_deg,cl,cd columns."""
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rows.append((float(row["alpha_deg"]), float(row["cl"]), float(row["cd"])))
    return AirfoilPolar(rows)


def default_polar_path() -> Path:
    """Path of the bundled S809 CSV relative to the repository root."""
    return Path(__file__).resolve().parents[2] / "data" / "s809_polar.csv"
