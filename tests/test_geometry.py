"""Tests for optimum-BEM blade geometry design."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab import constants as C
from wind_turbine_aero_lab.geometry import (design_phi_deg, design_rotor,
                                            optimum_aprime, optimum_chord)


class TestOptimumRelations(unittest.TestCase):
    def test_aprime_satisfies_balance(self):
        for lam_r in (0.72, 1.5, 3.0, 6.0):
            ap = optimum_aprime(lam_r)
            lhs = lam_r ** 2 * ap * (1.0 + ap)
            self.assertAlmostEqual(lhs, (1.0 / 3.0) * (2.0 / 3.0), places=12)

    def test_aprime_decreases_with_lambda(self):
        self.assertGreater(optimum_aprime(1.0), optimum_aprime(6.0))

    def test_aprime_rejects_nonpositive(self):
        with self.assertRaises(ValueError):
            optimum_aprime(0.0)

    def test_phi_at_tip_hand_value(self):
        # lambda_r=6: a' solves 36 a'(1+a')=2/9 -> a'=0.006136...
        ap = optimum_aprime(6.0)
        expected = math.degrees(math.atan2(2.0 / 3.0, (1.0 + ap) * 6.0))
        self.assertAlmostEqual(design_phi_deg(6.0), expected, places=12)
        self.assertAlmostEqual(design_phi_deg(6.0), 6.302, places=3)

    def test_chord_formula_hand_value(self):
        phi = math.radians(10.0)
        expected = 4.0 * math.pi * 2.5 * math.sin(phi) ** 2 / (3 * 0.748 * math.cos(phi))
        self.assertAlmostEqual(optimum_chord(2.5, 10.0), expected, places=12)


class TestRotorGeometry(unittest.TestCase):
    def setUp(self):
        self.geom = design_rotor(n_elements=20)

    def test_element_count_and_span(self):
        self.assertEqual(len(self.geom.elements), 20)
        self.assertGreater(self.geom.elements[0].r, C.HUB_RADIUS)
        self.assertLess(self.geom.elements[-1].r, C.ROTOR_RADIUS)
        total_dr = sum(e.dr for e in self.geom.elements)
        self.assertAlmostEqual(total_dr, C.ROTOR_RADIUS - C.HUB_RADIUS, places=12)

    def test_twist_equals_phi_minus_alpha(self):
        for e in self.geom.elements:
            self.assertAlmostEqual(e.twist_deg,
                                   e.phi_design_deg - C.DESIGN_ALPHA_DEG, places=12)

    def test_twist_decreases_outward(self):
        twists = [e.twist_deg for e in self.geom.elements]
        self.assertTrue(all(b < a for a, b in zip(twists, twists[1:])))

    def test_chord_capped_at_root_only(self):
        self.assertEqual(self.geom.elements[0].chord, C.MAX_CHORD)
        self.assertTrue(self.geom.elements[0].chord_capped)
        self.assertFalse(self.geom.elements[-1].chord_capped)
        self.assertTrue(all(e.chord <= C.MAX_CHORD for e in self.geom.elements))

    def test_tip_chord_smaller_than_mid(self):
        chords = [e.chord for e in self.geom.elements]
        self.assertLess(chords[-1], chords[len(chords) // 2])

    def test_solidity_positive_and_decreasing_outboard(self):
        sols = [e.solidity for e in self.geom.elements]
        self.assertTrue(all(s > 0 for s in sols))
        self.assertLess(sols[-1], sols[len(sols) // 2])

    def test_area(self):
        self.assertAlmostEqual(self.geom.area, math.pi * 25.0, places=12)

    def test_summary_keys(self):
        s = self.geom.summary()
        self.assertEqual(s["n_elements"], 20)
        self.assertEqual(s["radius_m"], 5.0)
        self.assertGreaterEqual(s["n_capped"], 1)

    def test_invalid_geometry_rejected(self):
        with self.assertRaises(ValueError):
            design_rotor(n_elements=2)
        with self.assertRaises(ValueError):
            design_rotor(hub_radius=6.0)


if __name__ == "__main__":
    unittest.main()
