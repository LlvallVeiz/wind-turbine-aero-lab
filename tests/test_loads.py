"""Tests for the load envelope and radial load distributions."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab.config import TurbineConfig
from wind_turbine_aero_lab.loads import load_envelope, radial_loads
from wind_turbine_aero_lab.operation import OperationModel


class TestLoads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = OperationModel(TurbineConfig(n_elements=20))
        cls.points = cls.model.power_curve(step=1.0)
        cls.env = load_envelope(cls.points)

    def test_envelope_extremes_positive(self):
        self.assertGreater(self.env.max_thrust, 0.0)
        self.assertGreater(self.env.max_torque, 0.0)
        self.assertGreater(self.env.max_flap_moment, 0.0)
        self.assertGreater(self.env.max_power, 0.0)

    def test_max_power_is_rated(self):
        self.assertAlmostEqual(self.env.max_power, self.model.rated_power(),
                               delta=0.02 * self.model.rated_power())

    def test_max_thrust_at_or_below_rated_wind(self):
        # For a pitch-regulated rotor the steady thrust peaks near rated.
        self.assertLessEqual(self.env.u_at_max_thrust, 12.0)

    def test_envelope_matches_manual_max(self):
        manual = max(p.thrust for p in self.points if p.rotor is not None)
        self.assertAlmostEqual(self.env.max_thrust, manual, places=9)

    def test_envelope_dict_keys(self):
        d = self.env.as_dict()
        for key in ("max_thrust_N", "max_torque_Nm",
                    "max_root_flap_moment_Nm_per_blade", "max_power_W"):
            self.assertIn(key, d)

    def test_empty_envelope_rejected(self):
        with self.assertRaises(ValueError):
            load_envelope([self.model.operating_point(0.0)])

    def test_radial_loads_integrate_to_totals(self):
        res = self.model.solve(8.0, 6.0 * 8.0 / 5.0)
        rows = radial_loads(res)
        dr = rows[0]["r_m"]  # placeholder to ensure rows exist
        self.assertGreater(dr, 0.0)
        total_t = sum(r["dT_dr_N_per_m"] * (res.annuli[i].dr)
                      for i, r in enumerate(rows))
        self.assertAlmostEqual(total_t, res.thrust, places=6)
        total_p = sum(r["dP_dr_W_per_m"] * (res.annuli[i].dr)
                      for i, r in enumerate(rows))
        self.assertAlmostEqual(total_p, res.power, places=6)

    def test_radial_peak_outboard(self):
        res = self.model.solve(8.0, 6.0 * 8.0 / 5.0)
        rows = radial_loads(res)
        peak = max(rows, key=lambda r: r["dP_dr_W_per_m"])
        self.assertGreater(peak["r_over_R"], 0.6)
        self.assertLess(peak["r_over_R"], 1.0)


if __name__ == "__main__":
    unittest.main()
