"""Self-validation suite: hand-checkable physics and numerics checks.

Every check compares the implementation against an independently
computable value (textbook actuator-disk results, measured polar nodes,
analytic Weibull moments, momentum/blade-element thrust consistency).
``run_validation`` returns a list of CheckResult; the CLI ``validate``
command prints them and exits non-zero if any fail.
"""

import math
from dataclasses import dataclass

from . import constants as C
from .config import TurbineConfig
from .losses import (actuator_disk_cp, actuator_disk_ct, hub_loss,
                     momentum_ct, tip_loss)
from .operation import OperationModel
from .polar import S809_POINTS, AirfoilPolar
from .weibull import Weibull


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


def _close(a, b, tol):
    return abs(a - b) <= tol


def run_validation(config: TurbineConfig = TurbineConfig()):
    """Run all checks; returns list[CheckResult]."""
    checks = []
    polar = AirfoilPolar()
    model = OperationModel(config)
    geom = model.geometry

    # 1. Actuator disk at the Betz point a = 1/3 (hand values).
    cp_disk = actuator_disk_cp(1.0 / 3.0)
    ct_disk = actuator_disk_ct(1.0 / 3.0)
    checks.append(CheckResult(
        "actuator-disk Betz point",
        _close(cp_disk, 16.0 / 27.0, 1e-12) and _close(ct_disk, 8.0 / 9.0, 1e-12),
        f"Cp(a=1/3)={cp_disk:.6f} (16/27={16/27:.6f}), CT={ct_disk:.6f} (8/9={8/9:.6f})"))

    # 2. Buhl branch continuity at a = 0.4, F = 1: CT = 0.96 both sides.
    ct_low = momentum_ct(0.4, 1.0)
    ct_high = momentum_ct(0.4 + 1e-9, 1.0)
    checks.append(CheckResult(
        "Buhl correction continuity at a=0.4",
        _close(ct_low, 0.96, 1e-9) and _close(ct_high, 0.96, 1e-6),
        f"CT(0.4)={ct_low:.6f}, CT(0.4+)={ct_high:.6f}, expected 0.96"))

    # 3. Prandtl factors vanish at tip/hub and approach 1 mid-span.
    f_tip_edge = tip_loss(C.ROTOR_RADIUS, math.radians(8.0))
    f_hub_edge = hub_loss(C.HUB_RADIUS, math.radians(20.0))
    f_tip_mid = tip_loss(2.5, math.radians(12.0))
    checks.append(CheckResult(
        "Prandtl tip/hub loss limits",
        f_tip_edge == 0.0 and f_hub_edge == 0.0 and f_tip_mid > 0.99,
        f"F_tip(R)={f_tip_edge}, F_hub(R_hub)={f_hub_edge}, F_tip(2.5m)={f_tip_mid:.4f}"))

    # 4. S809 interpolation is exact at every measured node.
    node_ok = all(
        _close(polar.lookup(a).cl, cl, 1e-12) and _close(polar.lookup(a).cd, cd, 1e-12)
        for a, cl, cd in S809_POINTS)
    checks.append(CheckResult(
        "S809 nodes reproduced exactly", node_ok,
        f"{len(S809_POINTS)} measured nodes checked"))

    # 5. Hand interpolation midpoint: alpha=3.035 between 1.99 and 4.08.
    mid = polar.lookup(3.035)
    checks.append(CheckResult(
        "S809 linear interpolation (hand value)",
        _close(mid.cl, 0.426, 1e-9) and _close(mid.cd, 0.01275, 1e-9),
        f"Cl(3.035)={mid.cl:.5f} (hand 0.426), Cd={mid.cd:.5f} (hand 0.01275)"))

    # 6. Geometry: twist decreases outward; tip chord < mid chord.
    twists = [e.twist_deg for e in geom.elements]
    chords = [e.chord for e in geom.elements]
    mono = all(t2 < t1 for t1, t2 in zip(twists, twists[1:]))
    checks.append(CheckResult(
        "blade twist monotonic, tip chord < mid chord",
        mono and chords[-1] < chords[len(chords) // 2],
        f"twist {twists[0]:.2f} -> {twists[-1]:.2f} deg, "
        f"chord mid {chords[len(chords)//2]:.3f} m, tip {chords[-1]:.3f} m"))

    # 7. Design-point recovery: at lambda_design, mid-span alpha ~ 6.11 deg.
    res_design = model.solve(8.0, C.DESIGN_LAMBDA * 8.0 / C.ROTOR_RADIUS)
    mid_alphas = [x.alpha_deg for x in res_design.annuli
                  if 0.4 <= x.r / C.ROTOR_RADIUS <= 0.8]
    alpha_ok = all(abs(a - C.DESIGN_ALPHA_DEG) < 0.6 for a in mid_alphas)
    checks.append(CheckResult(
        "design alpha recovered at lambda_design",
        alpha_ok and res_design.all_converged,
        f"mid-span alpha {min(mid_alphas):.2f}..{max(mid_alphas):.2f} deg "
        f"(design {C.DESIGN_ALPHA_DEG}), converged "
        f"{res_design.n_converged}/{res_design.n_elements}"))

    # 8. Momentum thrust vs blade-element thrust at the design point.
    u = 8.0
    t_mom = sum(4.0 * math.pi * x.r * config.rho * u * u
                * (momentum_ct(x.a, x.F) / 4.0) * x.dr
                for x in res_design.annuli)
    rel = abs(t_mom - res_design.thrust) / res_design.thrust
    checks.append(CheckResult(
        "momentum vs blade-element thrust consistency",
        rel < 0.02,
        f"momentum {t_mom:.1f} N vs blade {res_design.thrust:.1f} N "
        f"(rel. diff {rel*100:.3f}%)"))

    # 9. Cp maximum respects Betz and is in the realistic band.
    lam_opt, cp_max = model.lambda_optimum()
    checks.append(CheckResult(
        "Cp_max below Betz limit and realistic",
        cp_max < C.BETZ_LIMIT and 0.35 <= cp_max <= 0.50,
        f"Cp_max={cp_max:.4f} at lambda={lam_opt:.3f} (Betz {C.BETZ_LIMIT:.4f})"))

    # 10. Pitch regulation holds rated power at 20 m/s.
    rated = model.rated_power()
    op20 = model.operating_point(20.0)
    rel20 = abs(op20.power - rated) / rated
    checks.append(CheckResult(
        "pitch regulation holds rated power (20 m/s)",
        rel20 < 0.01,
        f"P(20)={op20.power:.1f} W vs rated {rated:.1f} W "
        f"(rel. diff {rel20*100:.3f}%), pitch {op20.pitch_deg:.2f} deg"))

    # 11. Parked outside the operating window.
    p_low = model.operating_point(2.0).power
    p_high = model.operating_point(26.0).power
    checks.append(CheckResult(
        "zero power below cut-in / above cut-out",
        p_low == 0.0 and p_high == 0.0,
        f"P(2 m/s)={p_low}, P(26 m/s)={p_high}"))

    # 12. Weibull normalisation and mean recovery.
    w = Weibull(config.weibull_k, config.weibull_mean)
    norm = w.normalisation_check()
    mean_num = w.numeric_mean()
    checks.append(CheckResult(
        "Weibull pdf normalisation and mean",
        _close(norm, 1.0, 2e-3) and _close(mean_num, config.weibull_mean, 0.02),
        f"integral={norm:.5f}, numeric mean={mean_num:.4f} m/s "
        f"(prescribed {config.weibull_mean})"))

    # 13. AEP sanity: 0 < AEP < rated*8760, capacity factor in (0,1).
    curve = [(p.wind_speed, p.power) for p in model.power_curve(step=1.0)]
    aep = w.aep(curve)
    cf = w.capacity_factor(curve, rated)
    checks.append(CheckResult(
        "AEP and capacity factor sane",
        0.0 < aep < rated * C.HOURS_PER_YEAR and 0.0 < cf < 1.0,
        f"AEP={aep/1000:.1f} kWh/yr, CF={cf:.4f} "
        f"(k={config.weibull_k}, mean={config.weibull_mean} m/s)"))

    return checks
