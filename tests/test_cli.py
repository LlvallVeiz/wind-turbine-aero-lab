"""Tests for the CLI subcommands (exit codes and key output)."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab.cli import main


def run_cli(argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(argv)
    return code, buf.getvalue()


class TestCLI(unittest.TestCase):
    def test_analyze(self):
        code, out = run_cli(["analyze", "--wind", "8", "--elements", "16"])
        self.assertEqual(code, 0)
        self.assertIn("power_W", out)
        self.assertIn("Cp", out)

    def test_analyze_radial(self):
        code, out = run_cli(["analyze", "--wind", "8", "--elements", "12",
                             "--radial"])
        self.assertEqual(code, 0)
        self.assertIn("dT/dr", out)

    def test_cp_curve(self):
        code, out = run_cli(["cp-curve", "--elements", "16",
                             "--lam-min", "4", "--lam-max", "8", "--step", "1"])
        self.assertEqual(code, 0)
        self.assertIn("Cp_max=", out)

    def test_power_curve_stdout(self):
        code, out = run_cli(["power-curve", "--elements", "16", "--step", "5"])
        self.assertEqual(code, 0)
        self.assertIn("rated_power_W=", out)

    def test_power_curve_out_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = str(Path(tmp) / "pc.csv")
            code, _ = run_cli(["power-curve", "--elements", "12",
                               "--step", "5", "--out", target])
            self.assertEqual(code, 0)
            self.assertTrue(Path(target).exists())
            self.assertIn("wind_speed_ms", Path(target).read_text())

    def test_aep(self):
        code, out = run_cli(["aep", "--elements", "16", "--step", "2"])
        self.assertEqual(code, 0)
        self.assertIn("AEP_kWh_per_yr", out)
        self.assertIn("capacity_factor", out)

    def test_loads(self):
        code, out = run_cli(["loads", "--elements", "16", "--step", "2"])
        self.assertEqual(code, 0)
        self.assertIn("max_thrust_N", out)

    def test_validate(self):
        code, out = run_cli(["validate", "--elements", "20"])
        self.assertEqual(code, 0)
        self.assertIn("13/13 checks passed", out)

    def test_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = run_cli(["report", "--elements", "16",
                                 "--step", "2", "--out", tmp])
            self.assertEqual(code, 0)
            for name in ("report.md", "report.html", "cp_curve.svg",
                         "power_curve.svg", "radial_loads.svg",
                         "power_curve.csv", "summary.json"):
                self.assertTrue((Path(tmp) / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
