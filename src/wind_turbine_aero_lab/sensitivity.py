"""Sensitivity studies around the baseline turbine.

Cases (baseline rated power is held fixed in every case, so AEP changes
reflect aerodynamics and the shifted regulation point, not a resized
generator):

* ``air_density_1.00`` - thinner air (rho = 1.00 kg/m^3)
* ``cd_x1.5_rough``   - drag x1.5, a crude blade-roughness/soiling proxy
* ``pitch_offset_+1`` - constant +1 deg pitch offset (mis-pitch)
* ``pitch_offset_-1`` - constant -1 deg pitch offset
* ``cl_x0.90_derate`` - lift derated to 90% (e.g. degraded sections)

Each case re-optimises lambda for tracking (the controller adapts), but
the pitch offset cases keep their offset at the re-optimised lambda.
Metrics: Cp_max, lambda_opt, power at 8 m/s (tracking), AEP, and the
AEP change versus baseline.
"""

from dataclasses import dataclass, replace

from .config import TurbineConfig
from .operation import OperationModel
from .weibull import Weibull


@dataclass
class SensitivityCase:
    name: str
    description: str
    cp_max: float
    lambda_opt: float
    power_8ms: float
    aep_kwh: float
    aep_delta_pct: float  # vs baseline; 0 for the baseline itself


def _case_metrics(model: OperationModel, weibull: Weibull, step: float = 0.5):
    lam_opt, cp_max = model.lambda_optimum()
    p8 = model.operating_point(8.0).power
    curve = [(p.wind_speed, p.power) for p in model.power_curve(step=step)]
    aep_kwh = weibull.aep(curve) / 1000.0
    return lam_opt, cp_max, p8, aep_kwh


def run_sensitivity(base_config: TurbineConfig = TurbineConfig(),
                    step: float = 0.5):
    """Run baseline + sensitivity cases; returns list[SensitivityCase]."""
    weibull = Weibull(base_config.weibull_k, base_config.weibull_mean)
    base_model = OperationModel(base_config)
    rated = base_model.rated_power()
    lam0, cp0, p8_0, aep0 = _case_metrics(base_model, weibull, step)
    cases = [SensitivityCase("baseline", "Baseline turbine", cp0, lam0,
                             p8_0, aep0, 0.0)]
    variants = [
        ("air_density_1.00", "Air density 1.00 kg/m^3",
         replace(base_config, rho=1.00, rated_power_override=rated)),
        ("cd_x1.5_rough", "Drag x1.5 (roughness proxy)",
         replace(base_config, cd_scale=1.5, rated_power_override=rated)),
        ("pitch_offset_+1", "Pitch offset +1 deg",
         replace(base_config, pitch_offset_deg=1.0, rated_power_override=rated)),
        ("pitch_offset_-1", "Pitch offset -1 deg",
         replace(base_config, pitch_offset_deg=-1.0, rated_power_override=rated)),
        ("cl_x0.90_derate", "Lift derated to 90%",
         replace(base_config, cl_scale=0.90, rated_power_override=rated)),
    ]
    for name, desc, cfg in variants:
        model = OperationModel(cfg)
        lam, cp, p8, aep = _case_metrics(model, weibull, step)
        delta = 100.0 * (aep - aep0) / aep0 if aep0 else 0.0
        cases.append(SensitivityCase(name, desc, cp, lam, p8, aep, delta))
    return cases
