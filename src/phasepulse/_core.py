"""Typed wrappers around the native ``phasepulse._rust`` extension.

Callers pass C-contiguous ``float64``/``int64`` arrays; the native side borrows them without copying.
"""

from __future__ import annotations

from collections.abc import Sequence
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


@dataclass(frozen=True)
class RawGeometry:
    """Native segmentation result for a column selection.

    Segment ``i`` covers global rows ``start[i]:stop[i]`` of trajectory ``trajectory[i]``.
    ``bounds`` has shape ``(k, 2)``: ``(min, max)`` per selected column over samples whose selected
    coordinates are all finite; NaN if there are none.
    """

    start: NDArray[np.int64]
    stop: NDArray[np.int64]
    trajectory: NDArray[np.int64]
    nan_samples: NDArray[np.int64]
    inf_samples: NDArray[np.int64]
    bounds: NDArray[np.float64]


def prepare_geometry(
    values: NDArray[np.float64], offsets: NDArray[np.int64], columns: Sequence[int]
) -> RawGeometry:
    """Split trajectories at nonfinite selected coordinates and scan finite bounds (one native call)."""
    return RawGeometry(*_rust.prepare_geometry(values, offsets, [int(c) for c in columns]))


def time_cursor(
    time: NDArray[np.float64], offsets: NDArray[np.int64], taus: NDArray[np.float64]
) -> NDArray[np.int64]:
    """Local index of the last sample with ``t <= tau`` per ``(tau, trajectory)``; -1 before start.

    ``taus`` must already be finite (callers validate it to produce a user-facing error).
    """
    return _rust.time_cursor(time, offsets, taus)


@dataclass(frozen=True)
class ClippedSegments:
    """Segments shortened/dropped to per-trajectory row windows; order preserved."""

    start: NDArray[np.int64]
    stop: NDArray[np.int64]
    trajectory: NDArray[np.int64]


def clip_segments(
    start: NDArray[np.int64],
    stop: NDArray[np.int64],
    trajectory: NDArray[np.int64],
    lo: NDArray[np.int64],
    hi: NDArray[np.int64],
) -> ClippedSegments:
    """Clip segments to global row windows ``[lo[j], hi[j])`` per trajectory (one native call)."""
    return ClippedSegments(*_rust.clip_segments(start, stop, trajectory, lo, hi))


@dataclass(frozen=True)
class Decimation:
    """Result of :func:`decimate`: kept global rows (ascending) and measured fidelity."""

    kept: NDArray[np.int64]
    vertices_before: int
    vertices_after: int
    max_deviation_px: float


def decimate(
    values: NDArray[np.float64],
    seg_start: NDArray[np.int64],
    seg_stop: NDArray[np.int64],
    columns: tuple[int, int],
    affine: Sequence[float],
    tolerance_px: float,
) -> Decimation:
    """RDP in display pixels per run, keeping run ends and x/y extrema (one native call)."""
    return Decimation(
        *_rust.decimate(
            values, seg_start, seg_stop, columns, [float(a) for a in affine], tolerance_px
        )
    )


def borrowed_address(array: NDArray[np.float64]) -> int:
    """Data address the native core sees for ``array`` (equal to NumPy's when nothing is copied)."""
    return _rust._borrowed_address(array)
