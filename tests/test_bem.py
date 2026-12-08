"""Tests for the BEM solver: convergence, Betz bound, design recovery."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab import constants as C
from wind_turbine_aero_lab.bem import solve_annulus, solve_rotor
from wind_turbine_aero_lab.geometry import design_rotor
from wind_turbine_aero_lab.losses import momentum_ct
from wind_turbine_aero_lab.polar import AirfoilPolar


class TestBEMSolver(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geom = design_rotor(n_elements=24)
        cls.polar = AirfoilPolar()
        cls.design = solve_rotor(cls.geom, cls.polar, 8.0, 6.0 * 8.0 / 5.0)

    def test_design_point_converges(self):
        self.assertTrue(self.design.all_converged)

    def test_design_alpha_recovered_midspan(self):
        for x in self.design.annuli:
            if 0.4 <= x.r / 5.0 <= 0.8:
                self.assertAlmostEqual(x.alpha_deg, 6.11, delta=0.6)

    def test_design_induction_near_one_third(self):
        mid = [x.a for x in self.design.annuli if 0.4 <= x.r / 5.0 <= 0.8]
        for a in mid:
            self.assertAlmostEqual(a, 1.0 / 3.0, delta=0.05)

    def test_cp_below_betz(self):
        self.assertLess(self.design.cp, C.BETZ_LIMIT)
        self.assertGreater(self.design.cp, 0.35)

    def test_power_equals_omega_torque(self):
        self.assertAlmostEqual(self.design.power,
                               self.design.omega * self.design.torque, places=6)

    def test_cp_definition(self):
        expected = self.design.power / (0.5 * 1.225 * 8.0 ** 3 * math.pi * 25.0)
        self.assertAlmostEqual(self.design.cp, expected, places=12)

    def test_momentum_thrust_consistency(self):
        u = 8.0
        t_mom = sum(math.pi * x.r * 1.225 * u * u * momentum_ct(x.a, x.F) * x.dr
                    for x in self.design.annuli)
        rel = abs(t_mom - self.design.thrust) / self.design.thrust
        self.assertLess(rel, 0.02)

    def test_thrust_positive_and_ct_sane(self):
        self.assertGreater(self.design.thrust, 0.0)
        self.assertGreater(self.design.ct, 0.5)
        self.assertLess(self.design.ct, 1.0)

    def test_root_moments_positive(self):
        self.assertGreater(self.design.root_flap_moment, 0.0)
        self.assertGreater(self.design.root_edge_moment, 0.0)
        self.assertGreater(self.design.root_flap_moment,
                           self.design.root_edge_moment)

    def test_tip_loss_reduces_tip_loading(self):
        # F at the outermost annulus is well below the mid-span value.
        self.assertLess(self.design.annuli[-1].F, self.design.annuli[12].F)

    def test_pitch_reduces_power_at_design_lambda(self):
        pitched = solve_rotor(self.geom, self.polar, 8.0, 6.0 * 8.0 / 5.0,
                              pitch_deg=5.0)
        self.assertLess(pitched.power, self.design.power)

    def test_density_scales_power_linearly(self):
        dense = solve_rotor(self.geom, self.polar, 8.0, 6.0 * 8.0 / 5.0, rho=2.45)
        self.assertAlmostEqual(dense.power / self.design.power, 2.0, places=6)
        self.assertAlmostEqual(dense.cp, self.design.cp, places=9)

    def test_single_annulus_solve(self):
        el = self.geom.elements[12]
        res = solve_annulus(el, 8.0, 6.0 * 8.0 / 5.0, 0.0, self.polar)
        self.assertTrue(res.converged)
        self.assertGreater(res.dT, 0.0)
        self.assertGreater(res.dP, 0.0)

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            solve_rotor(self.geom, self.polar, 0.0, 5.0)
        with self.assertRaises(ValueError):
            solve_rotor(self.geom, self.polar, 8.0, -1.0)

    def test_cp_curve_shape(self):
        cps = {}
        for lam in (3.0, 4.0, 5.0, 6.0, 7.0, 9.0):
            cps[lam] = solve_rotor(self.geom, self.polar, 8.0,
                                   lam * 8.0 / 5.0).cp
        self.assertGreater(cps[6.0], cps[4.0])
        self.assertGreater(cps[6.0], cps[9.0])
        self.assertTrue(all(cp < C.BETZ_LIMIT for cp in cps.values()))


if __name__ == "__main__":
    unittest.main()
