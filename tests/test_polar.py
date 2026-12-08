"""Tests for the S809 polar: node exactness, interpolation, edges."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab.polar import (S809_POINTS, AirfoilPolar,
                                         default_polar_path, load_polar_csv)


class TestPolarNodes(unittest.TestCase):
    def setUp(self):
        self.polar = AirfoilPolar()

    def test_all_nodes_exact(self):
        for alpha, cl, cd in S809_POINTS:
            p = self.polar.lookup(alpha)
            self.assertAlmostEqual(p.cl, cl, places=12)
            self.assertAlmostEqual(p.cd, cd, places=12)
            self.assertFalse(p.extrapolated)

    def test_node_count(self):
        self.assertEqual(len(S809_POINTS), 27)

    def test_csv_matches_in_code_table(self):
        csv_polar = load_polar_csv(default_polar_path())
        self.assertEqual(csv_polar.points, self.polar.points)

    def test_design_point_values(self):
        cl, cd = self.polar.cl_cd(6.11)
        self.assertAlmostEqual(cl, 0.748, places=12)
        self.assertAlmostEqual(cd, 0.0135, places=12)

    def test_midpoint_interpolation_hand_value(self):
        # Midpoint of (1.99, 0.307, 0.0116) and (4.08, 0.545, 0.0139).
        p = self.polar.lookup(3.035)
        self.assertAlmostEqual(p.cl, 0.426, places=9)
        self.assertAlmostEqual(p.cd, 0.01275, places=9)

    def test_quarter_point_interpolation(self):
        # alpha=2.5125 is 1/4 of the way from 1.99 to 4.08.
        p = self.polar.lookup(2.5125)
        self.assertAlmostEqual(p.cl, 0.307 + 0.25 * (0.545 - 0.307), places=9)

    def test_stall_collapse_present(self):
        # Measured S809: Cl drops from 0.891 (15.2) to 0.745 (16.3).
        self.assertLess(self.polar.lookup(16.3).cl, self.polar.lookup(15.2).cl)
        self.assertGreater(self.polar.lookup(16.3).cd, 0.2)

    def test_best_glide_node(self):
        alpha, cl, cd, ratio = self.polar.best_glide()
        self.assertEqual(alpha, 6.11)
        self.assertAlmostEqual(ratio, 0.748 / 0.0135, places=6)

    def test_stall_alpha_window(self):
        alpha, cl = self.polar.stall_alpha()
        self.assertEqual(alpha, 14.1)
        self.assertAlmostEqual(cl, 0.894, places=12)


class TestPolarEdges(unittest.TestCase):
    def setUp(self):
        self.polar = AirfoilPolar()

    def test_above_90_clamped(self):
        p = self.polar.lookup(120.0)
        self.assertAlmostEqual(p.cl, 0.128, places=12)
        self.assertTrue(p.extrapolated)

    def test_negative_alpha_extrapolation_flagged(self):
        p = self.polar.lookup(-5.0)
        self.assertTrue(p.extrapolated)
        # First-segment slope: (0.307-0.105)/1.99 per degree.
        expected_cl = 0.105 - 5.0 * (0.307 - 0.105) / 1.99
        self.assertAlmostEqual(p.cl, expected_cl, places=9)
        self.assertGreater(p.cd, 0.0)

    def test_negative_alpha_clamped_at_minus_30(self):
        self.assertAlmostEqual(self.polar.lookup(-100.0).cl,
                               self.polar.lookup(-30.0).cl, places=12)

    def test_scaling_applied_after_interpolation(self):
        scaled = AirfoilPolar(cd_scale=1.5, cl_scale=0.9)
        p = scaled.lookup(6.11)
        self.assertAlmostEqual(p.cl, 0.748 * 0.9, places=12)
        self.assertAlmostEqual(p.cd, 0.0135 * 1.5, places=12)

    def test_invalid_polar_rejected(self):
        with self.assertRaises(ValueError):
            AirfoilPolar([(0.0, 0.1, 0.01)])
        with self.assertRaises(ValueError):
            AirfoilPolar([(0.0, 0.1, 0.01), (0.0, 0.2, 0.01)])


if __name__ == "__main__":
    unittest.main()
