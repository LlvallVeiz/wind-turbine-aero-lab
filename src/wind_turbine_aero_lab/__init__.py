"""wind-turbine-aero-lab: educational steady BEM rotor aerodynamics lab.

A standard-library-only Python package that designs a small three-blade
rotor from optimum blade-element momentum (BEM) relations, solves the
steady BEM equations with Prandtl tip/hub loss and a Buhl high-thrust
correction, and derives the Cp-lambda curve, power curve, annual energy
production (Weibull), load envelope, and sensitivity cases.

This is an educational model, not a design-certification tool.
"""

__version__ = "1.0.0"

__all__ = ["__version__"]
