"""PhasePulse: reproducible phase-space figures from precomputed trajectories."""

from importlib.metadata import PackageNotFoundError, version

from .errors import (
    InputError,
    OptionalDependencyError,
    PhasePulseError,
    RenderError,
    StateSelectionError,
    TimeOrderError,
)

try:
    __version__ = version("phasepulse")
except PackageNotFoundError:  # pragma: no cover - only when running from an uninstalled tree
    __version__ = "0+unknown"

__all__ = [
    "InputError",
    "OptionalDependencyError",
    "PhasePulseError",
    "RenderError",
    "StateSelectionError",
    "TimeOrderError",
    "__version__",
]
