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
from .io import read_csv
from .model import TrajectorySet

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
    "TrajectorySet",
    "__version__",
    "read_csv",
]
