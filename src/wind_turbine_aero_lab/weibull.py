"""Weibull wind-speed distribution and AEP integration.

The two-parameter Weibull pdf with shape k and scale c,

    f(U) = (k/c) * (U/c)^(k-1) * exp(-(U/c)^k),

is parameterised here by its mean wind speed: c = mean / Gamma(1 + 1/k).
Annual energy production is the expectation of the power curve under
this distribution, times 8760 hours:

    AEP = 8760 * integral P(U) f(U) dU

The integral is evaluated by the trapezoidal rule on the tabulated
power curve (which includes the cut-in / rated / cut-out kink points),
with the pdf evaluated at the same nodes. P(U) = 0 above cut-out, so
truncating the integral at the power-curve maximum (30 m/s default)
loses nothing.
"""

import math

from . import constants as C


class Weibull:
    """Weibull distribution defined by shape k and mean wind speed."""

    def __init__(self, k: float = C.WEIBULL_K, mean: float = C.WEIBULL_MEAN):
        if k <= 0 or mean <= 0:
            raise ValueError("k and mean must be positive")
        self.k = float(k)
        self.mean = float(mean)
        self.scale = self.mean / math.gamma(1.0 + 1.0 / self.k)

    def pdf(self, u: float) -> float:
        if u < 0:
            return 0.0
        if u == 0.0:
            return 0.0 if self.k > 1.0 else (1.0 / self.scale if self.k == 1.0 else math.inf)
        x = u / self.scale
        return (self.k / self.scale) * x ** (self.k - 1.0) * math.exp(-x ** self.k)

    def cdf(self, u: float) -> float:
        if u <= 0:
            return 0.0
        return 1.0 - math.exp(-(u / self.scale) ** self.k)

    def survival(self, u: float) -> float:
        """P(U > u) = 1 - CDF(u)."""
        return 1.0 - self.cdf(u)

    def mean_power(self, power_curve) -> float:
        """E[P(U)] in watts from [(wind_speed, power)] nodes (trapezoid)."""
        pts = sorted(power_curve)
        total = 0.0
        for (u0, p0), (u1, p1) in zip(pts, pts[1:]):
            total += 0.5 * (p0 * self.pdf(u0) + p1 * self.pdf(u1)) * (u1 - u0)
        return total

    def aep(self, power_curve, hours: float = C.HOURS_PER_YEAR) -> float:
        """Annual energy production in Wh (mean power x hours)."""
        return self.mean_power(power_curve) * hours

    def capacity_factor(self, power_curve, rated_power: float,
                        hours: float = C.HOURS_PER_YEAR) -> float:
        if rated_power <= 0:
            raise ValueError("rated_power must be positive")
        return self.aep(power_curve, hours) / (rated_power * hours)

    def normalisation_check(self, u_max: float = 60.0, step: float = 0.05) -> float:
        """Numerical integral of the pdf; should be 1 within tolerance."""
        total = 0.0
        n = int(round(u_max / step))
        prev = self.pdf(0.0)
        for i in range(1, n + 1):
            cur = self.pdf(i * step)
            total += 0.5 * (prev + cur) * step
            prev = cur
        return total

    def numeric_mean(self, u_max: float = 60.0, step: float = 0.05) -> float:
        """Numerical first moment; should recover the prescribed mean."""
        total = 0.0
        n = int(round(u_max / step))
        prev_u, prev = 0.0, self.pdf(0.0)
        for i in range(1, n + 1):
            u = i * step
            cur = self.pdf(u)
            total += 0.5 * (prev_u * prev + u * cur) * step
            prev_u, prev = u, cur
        return total
