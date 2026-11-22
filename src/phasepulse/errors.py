"""Public exception hierarchy.

Every input error message says what is wrong, where (trajectory, file line, column) and how to fix it.
"""


class PhasePulseError(Exception):
    """Base class for all expected PhasePulse errors."""


class InputError(PhasePulseError, ValueError):
    """Input data cannot be interpreted as labelled trajectories."""


class TimeOrderError(InputError):
    """Time is missing, nonfinite or not strictly increasing within a trajectory."""


class StateSelectionError(InputError):
    """Requested axes do not name valid, distinct states."""


class RenderError(PhasePulseError):
    """A figure could not be rendered or written."""


class OptionalDependencyError(PhasePulseError, ImportError):
    """An optional dependency required for the requested feature is not installed."""


class PhasePulseWarning(UserWarning):
    """Something was valid but will not appear as the user may expect (e.g. nothing drawable)."""


class EncoderNotFoundError(PhasePulseError):
    """A required media encoder (e.g. the ffmpeg executable) is not available."""


class OutputError(PhasePulseError, OSError):
    """An output file could not be written; nothing partial was left behind."""
