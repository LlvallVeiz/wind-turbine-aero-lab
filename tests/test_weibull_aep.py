"""Tests for the Weibull distribution and AEP integration."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab.weibull import Weibull


class TestWeibull(unittest.TestCase):
    def setUp(self):
        self.w = Weibull(k=2.0, mean=7.0)

    def test_scale_from_mean(self):
        expected = 7.0 / math.gamma(1.5)
        self.assertAlmostEqual(self.w.scale, expected, places=12)
        self.assertAlmostEqual(self.w.scale, 7.899, places=3)

    def test_pdf_normalisation(self):
        self.assertAlmostEqual(self.w.normalisation_check(), 1.0, delta=2e-3)

    def test_numeric_mean_recovers_prescribed(self):
        self.assertAlmostEqual(self.w.numeric_mean(), 7.0, delta=0.02)

    def test_cdf_limits(self):
        self.assertEqual(self.w.cdf(0.0), 0.0)
        self.assertAlmostEqual(self.w.cdf(60.0), 1.0, places=9)
        self.assertEqual(self.w.pdf(-1.0), 0.0)

    def test_cdf_at_scale(self):
        # F(c) = 1 - exp(-1) for any k.
        self.assertAlmostEqual(self.w.cdf(self.w.scale), 1.0 - math.exp(-1.0),
                               places=12)

    def test_survival_complements_cdf(self):
        self.assertAlmostEqual(self.w.survival(10.0) + self.w.cdf(10.0), 1.0,
                               places=12)

    def test_pdf_positive_and_peaked(self):
        self.assertGreater(self.w.pdf(6.0), self.w.pdf(1.0))
        self.assertGreater(self.w.pdf(6.0), self.w.pdf(20.0))

    def test_invalid_parameters_rejected(self):
        with self.assertRaises(ValueError):
            Weibull(k=0.0)
        with self.assertRaises(ValueError):
            Weibull(mean=-1.0)


class TestAEP(unittest.TestCase):
    def setUp(self):
        self.w = Weibull(k=2.0, mean=7.0)
        # Toy curve: 0 below 3, linear ramp to 1000 W at 11, flat to 25.
        self.curve = [(float(u), 0.0 if u < 3 else
                       (1000.0 * (u - 3) / 8.0 if u <= 11 else
                        (1000.0 if u <= 25 else 0.0))) for u in range(0, 31)]

    def test_aep_bounds(self):
        aep = self.w.aep(self.curve)
        self.assertGreater(aep, 0.0)
        self.assertLess(aep, 1000.0 * 8760.0)

    def test_capacity_factor_bounds(self):
        cf = self.w.capacity_factor(self.curve, 1000.0)
        self.assertGreater(cf, 0.0)
        self.assertLess(cf, 1.0)

    def test_constant_power_curve(self):
        # P = 500 W at every speed 0..60 -> mean power = 500 * F(60) ~ 500.
        # Fine nodes keep the trapezoid error well below 1 W.
        curve = [(i * 0.1, 500.0) for i in range(0, 601)]
        self.assertAlmostEqual(self.w.mean_power(curve), 500.0, delta=0.5)

    def test_zero_curve_zero_aep(self):
        curve = [(float(u), 0.0) for u in range(0, 31)]
        self.assertEqual(self.w.aep(curve), 0.0)

    def test_higher_mean_wind_higher_aep(self):
        windy = Weibull(k=2.0, mean=9.0)
        self.assertGreater(windy.aep(self.curve), self.w.aep(self.curve))

    def test_capacity_factor_rejects_zero_rated(self):
        with self.assertRaises(ValueError):
            self.w.capacity_factor(self.curve, 0.0)


if __name__ == "__main__":
    unittest.main()
