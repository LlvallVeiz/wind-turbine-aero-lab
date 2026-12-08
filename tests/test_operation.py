"""Tests for the operating strategy: tracking, regulation, power curve."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab import constants as C
from wind_turbine_aero_lab.config import TurbineConfig
from wind_turbine_aero_lab.operation import OperationModel


class TestOperation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = OperationModel(TurbineConfig(n_elements=24))
        cls.lam_opt, cls.cp_max = cls.model.lambda_optimum()
        cls.rated = cls.model.rated_power()

    def test_lambda_optimum_near_design(self):
        self.assertGreater(self.lam_opt, 5.0)
        self.assertLess(self.lam_opt, 7.0)

    def test_cp_max_realistic_and_below_betz(self):
        self.assertGreaterEqual(self.cp_max, 0.35)
        self.assertLessEqual(self.cp_max, 0.50)
        self.assertLess(self.cp_max, C.BETZ_LIMIT)

    def test_rated_power_is_computed_at_11(self):
        direct = self.model.solve(11.0, self.lam_opt * 11.0 / 5.0)
        self.assertAlmostEqual(self.rated, direct.power, places=6)
        self.assertGreater(self.rated, 10000.0)

    def test_tracking_below_rated(self):
        op = self.model.operating_point(8.0)
        self.assertEqual(op.state, "tracking")
        self.assertAlmostEqual(op.cp, self.cp_max, delta=0.002)
        self.assertEqual(op.pitch_deg, 0.0)

    def test_power_scales_cubically_in_tracking(self):
        p6 = self.model.operating_point(6.0).power
        p9 = self.model.operating_point(9.0).power
        self.assertAlmostEqual(p9 / p6, (9.0 / 6.0) ** 3, delta=0.05)

    def test_pitch_regulation_holds_rated(self):
        for u in (12.0, 15.0, 20.0, 25.0):
            op = self.model.operating_point(u)
            self.assertAlmostEqual(op.power, self.rated,
                                   delta=0.01 * self.rated, msg=f"U={u}")
            self.assertEqual(op.state, "regulated")

    def test_pitch_increases_with_wind_above_rated(self):
        p12 = self.model.operating_point(12.0).pitch_deg
        p20 = self.model.operating_point(20.0).pitch_deg
        self.assertGreater(p20, p12)
        self.assertGreater(p12, 0.0)

    def test_constant_speed_above_rated(self):
        op = self.model.operating_point(18.0)
        self.assertAlmostEqual(op.omega, self.model.omega_rated, places=12)

    def test_parked_outside_window(self):
        for u in (0.0, 2.9, 25.1, 30.0):
            op = self.model.operating_point(u)
            self.assertEqual(op.state, "parked")
            self.assertEqual(op.power, 0.0)

    def test_power_curve_shape(self):
        points = self.model.power_curve(step=1.0)
        speeds = [p.wind_speed for p in points]
        self.assertEqual(speeds[0], 0.0)
        self.assertEqual(speeds[-1], 30.0)
        by_u = {p.wind_speed: p.power for p in points}
        self.assertEqual(by_u[0.0], 0.0)
        self.assertGreater(by_u[11.0], by_u[8.0])
        self.assertAlmostEqual(by_u[20.0], self.rated, delta=0.01 * self.rated)
        self.assertEqual(by_u[30.0], 0.0)

    def test_power_curve_includes_kinks(self):
        speeds = [p.wind_speed for p in self.model.power_curve(step=2.0)]
        for kink in (3.0, 11.0, 25.0):
            self.assertIn(kink, speeds)

    def test_rated_override_respected(self):
        cfg = TurbineConfig(n_elements=16, rated_power_override=20000.0)
        model = OperationModel(cfg)
        self.assertEqual(model.rated_power(), 20000.0)

    def test_config_validation(self):
        with self.assertRaises(ValueError):
            OperationModel(TurbineConfig(cut_in=30.0))


if __name__ == "__main__":
    unittest.main()
