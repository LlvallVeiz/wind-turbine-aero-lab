"""Tests for sensitivity cases (directional, physics-based assertions)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab.config import TurbineConfig
from wind_turbine_aero_lab.sensitivity import run_sensitivity


class TestSensitivity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {s.name: s for s in run_sensitivity(
            TurbineConfig(n_elements=16), step=1.0)}

    def test_all_cases_present(self):
        for name in ("baseline", "air_density_1.00", "cd_x1.5_rough",
                     "pitch_offset_+1", "pitch_offset_-1", "cl_x0.90_derate"):
            self.assertIn(name, self.cases)

    def test_baseline_delta_zero(self):
        self.assertEqual(self.cases["baseline"].aep_delta_pct, 0.0)

    def test_roughness_reduces_cp_and_aep(self):
        base, rough = self.cases["baseline"], self.cases["cd_x1.5_rough"]
        self.assertLess(rough.cp_max, base.cp_max)
        self.assertLess(rough.aep_kwh, base.aep_kwh)

    def test_thinner_air_reduces_aep_not_cp(self):
        base, thin = self.cases["baseline"], self.cases["air_density_1.00"]
        self.assertAlmostEqual(thin.cp_max, base.cp_max, delta=0.005)
        self.assertLess(thin.power_8ms, base.power_8ms)
        self.assertLess(thin.aep_kwh, base.aep_kwh)

    def test_lift_derate_reduces_aep(self):
        self.assertLess(self.cases["cl_x0.90_derate"].aep_kwh,
                        self.cases["baseline"].aep_kwh)

    def test_pitch_offsets_do_not_beat_baseline_aep(self):
        base = self.cases["baseline"].aep_kwh
        self.assertLessEqual(self.cases["pitch_offset_+1"].aep_kwh, base + 1e-9)
        self.assertLessEqual(self.cases["pitch_offset_-1"].aep_kwh, base + 1e-9)

    def test_all_cp_below_betz(self):
        for s in self.cases.values():
            self.assertLess(s.cp_max, 16.0 / 27.0)


if __name__ == "__main__":
    unittest.main()
