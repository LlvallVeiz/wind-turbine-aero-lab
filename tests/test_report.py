"""Tests for report rendering and SVG chart generation."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wind_turbine_aero_lab.config import TurbineConfig
from wind_turbine_aero_lab.report import (build_results, render_html,
                                          render_markdown, write_report)
from wind_turbine_aero_lab.svgplot import line_chart


class TestSVG(unittest.TestCase):
    def test_chart_structure(self):
        svg = line_chart([("y=x", [(0.0, 0.0), (1.0, 1.0), (2.0, 2.0)])],
                         "Title", "x", "y")
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("Title", svg)
        self.assertIn("<polyline", svg)

    def test_hline_rendered(self):
        svg = line_chart([("s", [(0.0, 0.1), (1.0, 0.2)])], "T", "x", "y",
                         hlines=[(0.593, "Betz")])
        self.assertIn("Betz", svg)
        self.assertIn("stroke-dasharray", svg)

    def test_empty_series_rejected(self):
        with self.assertRaises(ValueError):
            line_chart([("s", [])], "T", "x", "y")

    def test_html_escaping(self):
        svg = line_chart([("<b>", [(0.0, 0.0), (1.0, 1.0)])], "T<x>", "x", "y")
        self.assertNotIn("<b>", svg)
        self.assertIn("&lt;b&gt;", svg)


class TestReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = build_results(TurbineConfig(n_elements=16), step=2.0)

    def test_results_keys(self):
        for key in ("cp_max", "lambda_opt", "rated_power_W", "aep_kwh",
                    "capacity_factor", "load_envelope", "sensitivity",
                    "validation", "power_curve", "cp_curve"):
            self.assertIn(key, self.results)

    def test_headline_numbers_sane(self):
        self.assertGreater(self.results["cp_max"], 0.35)
        self.assertLess(self.results["cp_max"], 16.0 / 27.0)
        self.assertGreater(self.results["aep_kwh"], 0.0)

    def test_markdown_contains_numbers_and_disclaimer(self):
        md = render_markdown(self.results)
        self.assertIn("not a design certification", md)
        self.assertIn(f"{self.results['cp_max']:.4f}", md)
        self.assertIn("cp_curve.svg", md)

    def test_html_contains_svg(self):
        from wind_turbine_aero_lab.report import _charts
        html_text = render_html(self.results, _charts(self.results))
        self.assertIn("<svg", html_text)
        self.assertIn("Headline results", html_text)

    def test_write_report_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_report(tmp, TurbineConfig(n_elements=12), step=2.0)
            for name in ("report.md", "report.html", "summary.json",
                         "sensitivity.csv", "radial_design_point.csv"):
                self.assertTrue((Path(tmp) / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
