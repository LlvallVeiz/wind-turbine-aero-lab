"""Tests for the validation suite itself."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab.config import TurbineConfig
from wind_turbine_aero_lab.validate import run_validation


class TestValidationSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checks = run_validation(TurbineConfig(n_elements=20))

    def test_all_checks_pass(self):
        failed = [c for c in self.checks if not c.passed]
        self.assertEqual(failed, [],
                         msg="; ".join(f"{c.name}: {c.detail}" for c in failed))

    def test_check_count(self):
        self.assertEqual(len(self.checks), 13)

    def test_expected_checks_present(self):
        names = [c.name for c in self.checks]
        for fragment in ("Betz", "Buhl", "Prandtl", "S809 nodes",
                         "pitch regulation", "Weibull", "AEP"):
            self.assertTrue(any(fragment in n for n in names), fragment)

    def test_details_nonempty(self):
        for c in self.checks:
            self.assertTrue(c.detail.strip())


if __name__ == "__main__":
    unittest.main()
