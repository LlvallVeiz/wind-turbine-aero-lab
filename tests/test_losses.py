"""Tests for Prandtl loss factors and the Buhl correction."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab.losses import (actuator_disk_cp, actuator_disk_ct,
                                          hub_loss, induction_from_ct,
                                          momentum_ct, tip_loss, total_loss)


class TestActuatorDisk(unittest.TestCase):
    def test_betz_point(self):
        self.assertAlmostEqual(actuator_disk_cp(1.0 / 3.0), 16.0 / 27.0, places=12)
        self.assertAlmostEqual(actuator_disk_ct(1.0 / 3.0), 8.0 / 9.0, places=12)

    def test_cp_max_at_one_third(self):
        best = max((actuator_disk_cp(a / 100.0), a / 100.0) for a in range(1, 100))
        self.assertAlmostEqual(best[1], 0.33, places=2)
        self.assertLessEqual(best[0], 16.0 / 27.0 + 1e-9)

    def test_zero_induction_zero_power(self):
        self.assertEqual(actuator_disk_cp(0.0), 0.0)
        self.assertEqual(actuator_disk_ct(0.0), 0.0)


class TestPrandtl(unittest.TestCase):
    def test_tip_loss_zero_at_tip(self):
        self.assertEqual(tip_loss(5.0, math.radians(8.0)), 0.0)

    def test_hub_loss_zero_at_hub(self):
        self.assertEqual(hub_loss(0.5, math.radians(20.0)), 0.0)

    def test_tip_loss_near_one_midspan(self):
        self.assertGreater(tip_loss(2.5, math.radians(12.0)), 0.99)

    def test_tip_loss_decreases_toward_tip(self):
        phi = math.radians(8.0)
        self.assertGreater(tip_loss(4.0, phi), tip_loss(4.9, phi))

    def test_total_loss_is_product(self):
        phi = math.radians(10.0)
        self.assertAlmostEqual(total_loss(3.0, phi),
                               tip_loss(3.0, phi) * hub_loss(3.0, phi), places=15)

    def test_loss_bounds(self):
        for r in (0.6, 1.5, 3.0, 4.5, 4.99):
            f = total_loss(r, math.radians(10.0))
            self.assertGreaterEqual(f, 0.0)
            self.assertLessEqual(f, 1.0)


class TestBuhl(unittest.TestCase):
    def test_continuity_at_ac(self):
        self.assertAlmostEqual(momentum_ct(0.4, 1.0), 0.96, places=12)
        self.assertAlmostEqual(momentum_ct(0.4 + 1e-9, 1.0), 0.96, places=6)

    def test_ct_at_a1_is_two(self):
        self.assertAlmostEqual(momentum_ct(1.0, 1.0), 2.0, places=12)

    def test_low_branch_matches_momentum(self):
        self.assertAlmostEqual(momentum_ct(0.3, 0.9), 4 * 0.3 * 0.7 * 0.9, places=12)

    def test_inversion_roundtrip_low(self):
        for a in (0.1, 0.25, 1.0 / 3.0, 0.39):
            ct = momentum_ct(a, 1.0)
            self.assertAlmostEqual(induction_from_ct(ct, 1.0), a, places=9)

    def test_inversion_roundtrip_high(self):
        for a in (0.5, 0.7, 0.9):
            ct = momentum_ct(a, 1.0)
            self.assertAlmostEqual(induction_from_ct(ct, 1.0), a, places=9)

    def test_inversion_with_loss(self):
        ct = momentum_ct(0.33, 0.85)
        self.assertAlmostEqual(induction_from_ct(ct, 0.85), 0.33, places=9)

    def test_nonpositive_ct_gives_zero(self):
        self.assertEqual(induction_from_ct(0.0, 1.0), 0.0)
        self.assertEqual(induction_from_ct(-0.5, 1.0), 0.0)
        self.assertEqual(induction_from_ct(0.5, 0.0), 0.0)


if __name__ == "__main__":
    unittest.main()
