"""Command-line interface for wind-turbine-aero-lab.

Subcommands:
  analyze      single operating point with radial distribution
  cp-curve     Cp/Ct vs tip-speed ratio table
  power-curve  operating power curve table
  aep          annual energy production under a Weibull resource
  loads        steady load envelope
  sensitivity  sensitivity cases vs baseline
  validate     hand-checkable validation suite
  report       full Markdown/HTML report with SVG charts and CSVs

Examples:
  python -m wind_turbine_aero_lab analyze --wind 8
  python -m wind_turbine_aero_lab power-curve --out power_curve.csv
  python -m wind_turbine_aero_lab aep --k 2 --mean 7
  python -m wind_turbine_aero_lab report --out examples/output
"""

import argparse
import sys

from . import constants as C
from .config import TurbineConfig
from .io_utils import write_csv
from .loads import load_envelope, radial_loads
from .operation import OperationModel
from .report import write_report
from .sensitivity import run_sensitivity
from .validate import run_validation
from .weibull import Weibull


def _config_from_args(args) -> TurbineConfig:
    return TurbineConfig(
        rho=getattr(args, "rho", C.AIR_DENSITY),
        n_elements=getattr(args, "elements", C.N_ELEMENTS),
        weibull_k=getattr(args, "k", C.WEIBULL_K),
        weibull_mean=getattr(args, "mean", C.WEIBULL_MEAN),
    )


def _add_common(parser):
    parser.add_argument("--rho", type=float, default=C.AIR_DENSITY,
                        help="air density kg/m^3 (default 1.225)")
    parser.add_argument("--elements", type=int, default=C.N_ELEMENTS,
                        help="radial annuli (default 40)")


def cmd_analyze(args) -> int:
    model = OperationModel(_config_from_args(args))
    if args.omega is not None:
        omega = args.omega
    else:
        lam = args.lam if args.lam is not None else model.lambda_optimum()[0]
        omega = lam * args.wind / C.ROTOR_RADIUS
    res = model.solve(args.wind, omega, args.pitch)
    print(f"wind_speed_ms   {res.wind_speed:.2f}")
    print(f"omega_rad_s     {res.omega:.4f}  ({res.rpm:.1f} rpm)")
    print(f"lambda          {res.lam:.3f}")
    print(f"pitch_deg       {res.pitch_deg:.2f}")
    print(f"power_W         {res.power:.1f}")
    print(f"thrust_N        {res.thrust:.1f}")
    print(f"torque_Nm       {res.torque:.1f}")
    print(f"Cp              {res.cp:.4f}")
    print(f"Ct              {res.ct:.4f}")
    print(f"root_flap_Nm    {res.root_flap_moment:.1f} per blade")
    print(f"root_edge_Nm    {res.root_edge_moment:.1f} per blade")
    print(f"converged       {res.n_converged}/{res.n_elements} annuli")
    if args.radial:
        print("\nr_m    a      a'     phi    alpha  Cl     Cd     F      dT/dr    dP/dr")
        for row in radial_loads(res):
            print(f"{row['r_m']:.2f}  {row['a']:.3f}  {row['aprime']:.4f} "
                  f"{row['phi_deg']:6.2f} {row['alpha_deg']:6.2f} "
                  f"{row['cl']:.3f}  {row['cd']:.4f} {row['F']:.3f}  "
                  f"{row['dT_dr_N_per_m']:8.1f} {row['dP_dr_W_per_m']:8.1f}")
    return 0


def cmd_cp_curve(args) -> int:
    model = OperationModel(_config_from_args(args))
    lambdas = [args.lam_min + i * args.step
               for i in range(int(round((args.lam_max - args.lam_min) / args.step)) + 1)]
    rows = [{"lambda": lam, "cp": cp, "ct": ct}
            for lam, cp, ct in model.cp_curve(lambdas)]
    if args.out:
        write_csv(rows, args.out)
        print(f"wrote {args.out} ({len(rows)} rows)")
    else:
        print("lambda,Cp,Ct")
        for r in rows:
            print(f"{r['lambda']:.2f},{r['cp']:.4f},{r['ct']:.4f}")
    lam_opt, cp_max = model.lambda_optimum()
    print(f"Cp_max={cp_max:.4f} at lambda={lam_opt:.3f}")
    return 0


def _power_curve_rows(model, step):
    return [{
        "wind_speed_ms": p.wind_speed, "state": p.state,
        "omega_rad_s": p.omega, "rpm": p.rpm, "pitch_deg": p.pitch_deg,
        "power_W": p.power, "thrust_N": p.thrust, "torque_Nm": p.torque,
        "cp": p.cp, "ct": p.ct,
    } for p in model.power_curve(step=step)]


def cmd_power_curve(args) -> int:
    model = OperationModel(_config_from_args(args))
    rows = _power_curve_rows(model, args.step)
    if args.out:
        write_csv(rows, args.out)
        print(f"wrote {args.out} ({len(rows)} rows)")
    else:
        print("wind_speed_ms,state,rpm,pitch_deg,power_W,thrust_N,cp")
        for r in rows:
            print(f"{r['wind_speed_ms']:.1f},{r['state']},{r['rpm']:.1f},"
                  f"{r['pitch_deg']:.2f},{r['power_W']:.1f},{r['thrust_N']:.1f},"
                  f"{r['cp']:.4f}")
    print(f"rated_power_W={model.rated_power():.1f} at {model.config.rated_wind} m/s")
    return 0


def cmd_aep(args) -> int:
    cfg = _config_from_args(args)
    model = OperationModel(cfg)
    weibull = Weibull(cfg.weibull_k, cfg.weibull_mean)
    curve = [(p.wind_speed, p.power) for p in model.power_curve(step=args.step)]
    aep_kwh = weibull.aep(curve) / 1000.0
    cf = weibull.capacity_factor(curve, model.rated_power())
    print(f"Weibull k={cfg.weibull_k} mean={cfg.weibull_mean} m/s "
          f"scale={weibull.scale:.4f} m/s")
    print(f"rated_power_W   {model.rated_power():.1f}")
    print(f"AEP_kWh_per_yr  {aep_kwh:.1f}")
    print(f"capacity_factor {cf:.4f}")
    return 0


def cmd_loads(args) -> int:
    model = OperationModel(_config_from_args(args))
    env = load_envelope(model.power_curve(step=args.step))
    print(f"max_thrust_N          {env.max_thrust:.1f} at {env.u_at_max_thrust:.1f} m/s")
    print(f"max_torque_Nm         {env.max_torque:.1f} at {env.u_at_max_torque:.1f} m/s")
    print(f"max_root_flap_Nm      {env.max_flap_moment:.1f} per blade at {env.u_at_max_flap:.1f} m/s")
    print(f"max_root_edge_Nm      {env.max_edge_moment:.1f} per blade at {env.u_at_max_edge:.1f} m/s")
    print(f"max_power_W           {env.max_power:.1f} at {env.u_at_max_power:.1f} m/s")
    return 0


def cmd_sensitivity(args) -> int:
    cases = run_sensitivity(_config_from_args(args), step=args.step)
    print(f"{'case':<20} {'Cp_max':>8} {'lambda':>8} {'P@8m/s W':>11} "
          f"{'AEP kWh/yr':>12} {'delta':>8}")
    for s in cases:
        print(f"{s.name:<20} {s.cp_max:8.4f} {s.lambda_opt:8.3f} "
              f"{s.power_8ms:11.1f} {s.aep_kwh:12.1f} {s.aep_delta_pct:+7.2f}%")
    return 0


def cmd_validate(args) -> int:
    checks = run_validation(_config_from_args(args))
    failed = 0
    for c in checks:
        status = "PASS" if c.passed else "FAIL"
        if not c.passed:
            failed += 1
        print(f"[{status}] {c.name}: {c.detail}")
    print(f"{len(checks) - failed}/{len(checks)} checks passed")
    return 1 if failed else 0


def cmd_report(args) -> int:
    results = write_report(args.out, _config_from_args(args), step=args.step)
    print(f"report written to {args.out}")
    print(f"Cp_max={results['cp_max']:.4f} at lambda={results['lambda_opt']:.3f}")
    print(f"rated_power_W={results['rated_power_W']:.1f}")
    print(f"AEP_kWh_per_yr={results['aep_kwh']:.1f} CF={results['capacity_factor']:.4f}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wind-turbine-aero-lab",
        description="Educational steady BEM wind-turbine rotor aerodynamics lab")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("analyze", help="single operating point")
    _add_common(p)
    p.add_argument("--wind", type=float, default=8.0)
    p.add_argument("--lambda", dest="lam", type=float, default=None)
    p.add_argument("--omega", type=float, default=None, help="rad/s (overrides --lambda)")
    p.add_argument("--pitch", type=float, default=0.0)
    p.add_argument("--radial", action="store_true", help="print radial distribution")
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("cp-curve", help="Cp/Ct vs lambda")
    _add_common(p)
    p.add_argument("--lam-min", type=float, default=1.0)
    p.add_argument("--lam-max", type=float, default=12.0)
    p.add_argument("--step", type=float, default=0.25)
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_cp_curve)

    p = sub.add_parser("power-curve", help="operating power curve")
    _add_common(p)
    p.add_argument("--step", type=float, default=0.5)
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_power_curve)

    p = sub.add_parser("aep", help="annual energy production")
    _add_common(p)
    p.add_argument("--k", type=float, default=C.WEIBULL_K)
    p.add_argument("--mean", type=float, default=C.WEIBULL_MEAN)
    p.add_argument("--step", type=float, default=0.5)
    p.set_defaults(func=cmd_aep)

    p = sub.add_parser("loads", help="steady load envelope")
    _add_common(p)
    p.add_argument("--step", type=float, default=0.5)
    p.set_defaults(func=cmd_loads)

    p = sub.add_parser("sensitivity", help="sensitivity cases")
    _add_common(p)
    p.add_argument("--step", type=float, default=0.5)
    p.set_defaults(func=cmd_sensitivity)

    p = sub.add_parser("validate", help="validation suite")
    _add_common(p)
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("report", help="full report with charts")
    _add_common(p)
    p.add_argument("--out", default="examples/output")
    p.add_argument("--step", type=float, default=0.5)
    p.set_defaults(func=cmd_report)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
