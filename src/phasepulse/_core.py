"""Typed wrappers around the native ``phasepulse._rust`` extension.

Callers pass C-contiguous ``float64``/``int64`` arrays; the native side borrows them without copying.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from . import _rust


@dataclass(frozen=True)
class TimeIssue:
    """First time-validation failure reported by the native core.

    Attributes:
        kind: ``"non_finite"``, ``"not_increasing"`` or ``"bad_offsets"``.
        trajectory: Trajectory index (for ``bad_offsets``: index into ``offsets``).
        sample: Global sample index of the offending value.
        previous: Previous time in the same trajectory, NaN if none.
        value: Offending time value, NaN if not applicable.
    """

    kind: str
    trajectory: int
    sample: int
    previous: float
    value: float



def validate_time(time: NDArray[np.float64], offsets: NDArray[np.int64]) -> TimeIssue | None:
    """Return the first time violation, or ``None`` if every trajectory's time is valid."""
    issue = _rust.validate_time(time, offsets)
    return None if issue is None else TimeIssue(*issue)
