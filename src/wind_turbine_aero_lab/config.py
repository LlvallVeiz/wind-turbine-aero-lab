"""Turbine configuration: one dataclass bundling every run-time choice."""

from dataclasses import dataclass

from . import constants as C


@dataclass(frozen=True)
class TurbineConfig:
    """Immutable run configuration for the aero lab.

    ``rated_power_override`` fixes the rated power (used by sensitivity
    studies, where the baseline rated power is held constant while the
    aerodynamics change). When ``None`` the rated power is computed as
    the tracking power at ``rated_wind``.
    """

    rho: float = C.AIR_DENSITY
    n_elements: int = C.N_ELEMENTS
    radius: float = C.ROTOR_RADIUS
    hub_radius: float = C.HUB_RADIUS
    design_lambda: float = C.DESIGN_LAMBDA
    design_alpha_deg: float = C.DESIGN_ALPHA_DEG
    cut_in: float = C.CUT_IN
    rated_wind: float = C.RATED_WIND
    cut_out: float = C.CUT_OUT
    pitch_offset_deg: float = 0.0
    cl_scale: float = 1.0
    cd_scale: float = 1.0
    weibull_k: float = C.WEIBULL_K
    weibull_mean: float = C.WEIBULL_MEAN
    rated_power_override: float = None

    def validate(self) -> None:
        if self.rho <= 0:
            raise ValueError("rho must be positive")
        if not (0.0 < self.cut_in < self.rated_wind < self.cut_out):
            raise ValueError("need 0 < cut_in < rated_wind < cut_out")
        if self.n_elements < 4:
            raise ValueError("n_elements must be >= 4")
        if self.cl_scale <= 0 or self.cd_scale <= 0:
            raise ValueError("polar scales must be positive")
