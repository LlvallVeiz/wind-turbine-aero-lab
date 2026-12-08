"""Report generation: Markdown + HTML with SVG charts.

``build_results`` runs the full pipeline once (geometry, Cp curve,
power curve, AEP, load envelope, sensitivity, validation) and returns a
plain dict; ``write_report`` renders it to report.md / report.html plus
CSV and SVG artifacts in the output directory. All numbers come from
the live computation - nothing is hard-coded.
"""

import html
from pathlib import Path

from . import constants as C
from .config import TurbineConfig
from .io_utils import write_csv, write_json
from .loads import load_envelope, radial_loads
from .operation import OperationModel
from .sensitivity import run_sensitivity
from .svgplot import line_chart
from .validate import run_validation
from .weibull import Weibull

DISCLAIMER = (
    "Educational steady-state BEM model. Results are for learning and "
    "back-of-envelope analysis only - not a design certification, not a "
    "structural verification, and not a substitute for validated "
    "aeroelastic tools or wind-tunnel data."
)


def build_results(config: TurbineConfig = TurbineConfig(), step: float = 0.5,
                  include_sensitivity: bool = True) -> dict:
    """Run the full pipeline and collect every reported quantity."""
    model = OperationModel(config)
    weibull = Weibull(config.weibull_k, config.weibull_mean)
    lam_opt, cp_max = model.lambda_optimum()
    rated = model.rated_power()

    lambdas = [1.0 + 0.25 * i for i in range(45)]  # 1.00 .. 12.00
    cp_rows = [{"lambda": lam, "cp": cp, "ct": ct}
               for lam, cp, ct in model.cp_curve(lambdas)]

    points = model.power_curve(step=step)
    pc_rows = [{
        "wind_speed_ms": p.wind_speed, "state": p.state,
        "omega_rad_s": p.omega, "rpm": p.rpm, "pitch_deg": p.pitch_deg,
        "power_W": p.power, "thrust_N": p.thrust, "torque_Nm": p.torque,
        "cp": p.cp, "ct": p.ct,
    } for p in points]
    curve = [(p.wind_speed, p.power) for p in points]
    aep_kwh = weibull.aep(curve) / 1000.0
    cf = weibull.capacity_factor(curve, rated)

    envelope = load_envelope(points)
    design_point = model.solve(8.0, C.DESIGN_LAMBDA * 8.0 / C.ROTOR_RADIUS)
    radial = radial_loads(design_point)
    rated_point = model.operating_point(config.rated_wind)

    sensitivity = []
    if include_sensitivity:
        sensitivity = [{
            "case": s.name, "description": s.description,
            "cp_max": s.cp_max, "lambda_opt": s.lambda_opt,
            "power_8ms_W": s.power_8ms, "aep_kwh": s.aep_kwh,
            "aep_delta_pct": s.aep_delta_pct,
        } for s in run_sensitivity(config, step=step)]

    checks = run_validation(config)
    return {
        "geometry": model.geometry.summary(),
        "lambda_opt": lam_opt, "cp_max": cp_max,
        "rated_power_W": rated, "rated_wind_ms": config.rated_wind,
        "omega_rated_rad_s": model.omega_rated,
        "rpm_rated": model.omega_rated * 60.0 / (2.0 * 3.141592653589793),
        "cp_curve": cp_rows, "power_curve": pc_rows,
        "aep_kwh": aep_kwh, "capacity_factor": cf,
        "weibull": {"k": config.weibull_k, "mean_ms": config.weibull_mean,
                    "scale_ms": weibull.scale},
        "load_envelope": envelope.as_dict(),
        "radial_design_point": radial,
        "rated_point": {
            "power_W": rated_point.power, "thrust_N": rated_point.thrust,
            "torque_Nm": rated_point.torque,
            "root_flap_moment_Nm": rated_point.rotor.root_flap_moment,
            "root_edge_moment_Nm": rated_point.rotor.root_edge_moment,
        },
        "sensitivity": sensitivity,
        "validation": [{"check": c.name, "passed": c.passed, "detail": c.detail}
                       for c in checks],
        "config": {
            "rho": config.rho, "n_elements": config.n_elements,
            "cut_in": config.cut_in, "rated_wind": config.rated_wind,
            "cut_out": config.cut_out,
        },
    }


def _charts(results: dict):
    cp_chart = line_chart(
        [("Cp (S809 BEM)", [(r["lambda"], r["cp"]) for r in results["cp_curve"]])],
        "Power coefficient vs tip-speed ratio", "lambda (-)", "Cp (-)",
        hlines=[(C.BETZ_LIMIT, "Betz limit 16/27")], y_max=0.62)
    pc_chart = line_chart(
        [("Power", [(r["wind_speed_ms"], r["power_W"] / 1000.0)
                    for r in results["power_curve"]])],
        "Power curve", "Wind speed (m/s)", "Power (kW)")
    radial = results["radial_design_point"]
    load_chart = line_chart(
        [("dT/dr (N/m)", [(r["r_m"], r["dT_dr_N_per_m"]) for r in radial]),
         ("dP/dr (W/m)", [(r["r_m"], r["dP_dr_W_per_m"]) for r in radial])],
        "Radial load distribution at design point (8 m/s, lambda=6)",
        "Radius (m)", "Load per metre")
    return cp_chart, pc_chart, load_chart


def _md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


def render_markdown(results: dict) -> str:
    g = results["geometry"]
    env = results["load_envelope"]
    lines = [
        "# Wind Turbine Aero Lab - Analysis Report",
        "",
        f"> {DISCLAIMER}",
        "",
        "## Rotor and headline results",
        "",
        _md_table(["Quantity", "Value"], [
            ["Rotor radius / hub radius", f"{g['radius_m']:.1f} m / {g['hub_radius_m']:.1f} m"],
            ["Blades / radial elements", f"{g['n_blades']} / {g['n_elements']}"],
            ["Design lambda / alpha", f"{g['design_lambda']:.1f} / {g['design_alpha_deg']:.2f} deg"],
            ["Chord root (capped) / tip", f"{g['chord_root_m']:.3f} m / {g['chord_tip_m']:.3f} m"],
            ["Twist root / tip", f"{g['twist_root_deg']:.2f} / {g['twist_tip_deg']:.2f} deg"],
            ["Cp_max", f"{results['cp_max']:.4f} at lambda = {results['lambda_opt']:.3f}"],
            ["Rated power (computed at 11 m/s)", f"{results['rated_power_W']:.1f} W"],
            ["Rated rotor speed", f"{results['rpm_rated']:.1f} rpm"],
            ["AEP (Weibull k=2, mean 7 m/s)", f"{results['aep_kwh']:.1f} kWh/yr"],
            ["Capacity factor", f"{results['capacity_factor']:.4f}"],
        ]),
        "",
        "## Charts",
        "",
        "![Cp-lambda curve](cp_curve.svg)",
        "",
        "![Power curve](power_curve.svg)",
        "",
        "![Radial loads](radial_loads.svg)",
        "",
        "## Load envelope (steady operating points)",
        "",
        _md_table(["Quantity", "Value", "At wind speed"], [
            ["Max thrust", f"{env['max_thrust_N']:.1f} N", f"{env['u_at_max_thrust_ms']:.1f} m/s"],
            ["Max torque", f"{env['max_torque_Nm']:.1f} N*m", f"{env['u_at_max_torque_ms']:.1f} m/s"],
            ["Max root flap moment / blade", f"{env['max_root_flap_moment_Nm_per_blade']:.1f} N*m", f"{env['u_at_max_flap_ms']:.1f} m/s"],
            ["Max root edge moment / blade", f"{env['max_root_edge_moment_Nm_per_blade']:.1f} N*m", f"{env['u_at_max_edge_ms']:.1f} m/s"],
            ["Max power", f"{env['max_power_W']:.1f} W", f"{env['u_at_max_power_ms']:.1f} m/s"],
        ]),
        "",
        "## Sensitivity (baseline rated power held fixed)",
        "",
        _md_table(["Case", "Cp_max", "lambda_opt", "P @ 8 m/s (W)", "AEP (kWh/yr)", "AEP delta"],
                  [[s["case"], f"{s['cp_max']:.4f}", f"{s['lambda_opt']:.3f}",
                    f"{s['power_8ms_W']:.1f}", f"{s['aep_kwh']:.1f}",
                    f"{s['aep_delta_pct']:+.2f}%"] for s in results["sensitivity"]]),
        "",
        "## Validation",
        "",
        _md_table(["Check", "Result", "Detail"],
                  [[v["check"], "PASS" if v["passed"] else "FAIL", v["detail"]]
                   for v in results["validation"]]),
        "",
        "## Notes",
        "",
        "- Airfoil data: measured S809 polar at Re = 300,000 "
        "(data/s809_polar.csv); negative-alpha values are a documented "
        "linear extrapolation, not measurements.",
        "- Rated power is the computed tracking power at 11 m/s, not a "
        "prescribed nameplate value.",
        "- The load envelope covers steady operating points only (no "
        "gusts, turbulence, fatigue, or parked storm loads).",
    ]
    return "\n".join(lines) + "\n"


def render_html(results: dict, charts) -> str:
    cp_chart, pc_chart, load_chart = charts
    g = results["geometry"]
    env = results["load_envelope"]

    def table(headers, rows):
        head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>"
                                        for c in row) + "</tr>" for row in rows)
        return f"<table><tr>{head}</tr>{body}</table>"

    sens_rows = [[s["case"], f"{s['cp_max']:.4f}", f"{s['lambda_opt']:.3f}",
                  f"{s['power_8ms_W']:.1f}", f"{s['aep_kwh']:.1f}",
                  f"{s['aep_delta_pct']:+.2f}%"] for s in results["sensitivity"]]
    val_rows = [[v["check"], "PASS" if v["passed"] else "FAIL", v["detail"]]
                for v in results["validation"]]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Wind Turbine Aero Lab - Analysis Report</title>
<style>
body {{ font-family: sans-serif; margin: 2rem auto; max-width: 860px; color: #1D2A32; }}
table {{ border-collapse: collapse; margin: 1rem 0; }}
th, td {{ border: 1px solid #c9d2d8; padding: 0.35rem 0.6rem; text-align: left; }}
th {{ background: #eef3f1; }}
.note {{ background: #fdf6ec; border-left: 4px solid #B3541E; padding: 0.6rem 1rem; }}
</style>
</head>
<body>
<h1>Wind Turbine Aero Lab - Analysis Report</h1>
<p class="note">{html.escape(DISCLAIMER)}</p>
<h2>Headline results</h2>
{table(["Quantity", "Value"], [
    ["Rotor radius / hub radius", f"{g['radius_m']:.1f} m / {g['hub_radius_m']:.1f} m"],
    ["Cp_max", f"{results['cp_max']:.4f} at lambda = {results['lambda_opt']:.3f}"],
    ["Rated power (computed at 11 m/s)", f"{results['rated_power_W']:.1f} W"],
    ["AEP (Weibull k=2, mean 7 m/s)", f"{results['aep_kwh']:.1f} kWh/yr"],
    ["Capacity factor", f"{results['capacity_factor']:.4f}"],
    ["Max thrust", f"{env['max_thrust_N']:.1f} N at {env['u_at_max_thrust_ms']:.1f} m/s"],
    ["Max root flap moment / blade", f"{env['max_root_flap_moment_Nm_per_blade']:.1f} N*m at {env['u_at_max_flap_ms']:.1f} m/s"],
])}
<h2>Charts</h2>
{cp_chart}
{pc_chart}
{load_chart}
<h2>Sensitivity (baseline rated power held fixed)</h2>
{table(["Case", "Cp_max", "lambda_opt", "P @ 8 m/s (W)", "AEP (kWh/yr)", "AEP delta"], sens_rows)}
<h2>Validation</h2>
{table(["Check", "Result", "Detail"], val_rows)}
</body>
</html>
"""


def write_report(out_dir, config: TurbineConfig = TurbineConfig(),
                 step: float = 0.5) -> dict:
    """Build results and write report.md/html + CSV/SVG/JSON artifacts."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    results = build_results(config, step=step)
    charts = _charts(results)
    (out / "cp_curve.svg").write_text(charts[0], encoding="utf-8")
    (out / "power_curve.svg").write_text(charts[1], encoding="utf-8")
    (out / "radial_loads.svg").write_text(charts[2], encoding="utf-8")
    write_csv(results["cp_curve"], out / "cp_curve.csv")
    write_csv(results["power_curve"], out / "power_curve.csv")
    write_csv(results["radial_design_point"], out / "radial_design_point.csv")
    if results["sensitivity"]:
        write_csv(results["sensitivity"], out / "sensitivity.csv")
    summary = {k: results[k] for k in
               ("geometry", "lambda_opt", "cp_max", "rated_power_W",
                "aep_kwh", "capacity_factor", "weibull", "load_envelope",
                "rated_point", "config")}
    write_json(summary, out / "summary.json")
    (out / "report.md").write_text(render_markdown(results), encoding="utf-8")
    (out / "report.html").write_text(render_html(results, charts), encoding="utf-8")
    return results
