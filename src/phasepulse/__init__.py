"""PhasePulse: reproducible phase-space figures from precomputed trajectories."""

from importlib.metadata import PackageNotFoundError, version

from .adapters import from_jax, from_pandas, from_scipy, from_xarray
from .animation import AnimationResult, animate_phase
from .api import PlotResult, plot_phase, validate_trajectories
from .errors import (
    EncoderNotFoundError,
    InputError,
    OptionalDependencyError,
    OutputError,
    PhasePulseError,
    PhasePulseWarning,
    RenderError,
    StateSelectionError,
    TimeOrderError,
)
from .io import read_csv, read_npz
from .model import TrajectorySet

try:
    __version__ = version("phasepulse")
except PackageNotFoundError:  # pragma: no cover - only when running from an uninstalled tree
    __version__ = "0+unknown"

__all__ = [
    "AnimationResult",
    "EncoderNotFoundError",
    "InputError",
    "OptionalDependencyError",
    "OutputError",
    "PhasePulseError",
    "PhasePulseWarning",
    "PlotResult",
    "RenderError",
    "StateSelectionError",
    "TimeOrderError",
    "TrajectorySet",
    "__version__",
    "animate_phase",
    "from_jax",
    "from_pandas",
    "from_scipy",
    "from_xarray",
    "plot_phase",
    "read_csv",
    "read_npz",
    "validate_trajectories",
]
