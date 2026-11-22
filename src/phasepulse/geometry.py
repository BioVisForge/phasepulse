"""Drawable geometry for a selection of 2 or 3 states (rendering-independent)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from . import _core
from .errors import StateSelectionError
from .model import TrajectorySet

Axis = str | int


@dataclass(frozen=True)
class PreparedGeometry:
    """Gap-split segments and global bounds for selected axes.

    Segments are ``(start, stop)`` row ranges into the original :class:`TrajectorySet` arrays; the
    geometry itself holds no coordinate copies. (Renderers copy the selected columns when they build
    Matplotlib artists.)
    """

    axes: tuple[str, ...]
    columns: tuple[int, ...]
    raw: _core.RawGeometry
    _per_trajectory: tuple[tuple[tuple[int, int], ...], ...]

    @property
    def bounds(self) -> NDArray[np.float64]:
        """``(min, max)`` per axis over all drawn samples, shape ``(k, 2)``; NaN if nothing is drawn."""
        return self.raw.bounds

    def trajectory_segments(self, index: int) -> list[tuple[int, int]]:
        """``(start, stop)`` global row ranges of trajectory ``index``, in sample order."""
        return list(self._per_trajectory[index])

    def first_drawn(self, index: int) -> int | None:
        """Global row of the first sample with all selected coordinates finite, if any."""
        segs = self._per_trajectory[index]
        return segs[0][0] if segs else None

    def last_drawn(self, index: int) -> int | None:
        """Global row of the last sample with all selected coordinates finite, if any."""
        segs = self._per_trajectory[index]
        return segs[-1][1] - 1 if segs else None


def resolve_axes(
    ts: TrajectorySet, axes: Sequence[Axis]
) -> tuple[tuple[str, ...], tuple[int, ...]]:
    """Validate an explicit 2- or 3-state selection; return names and column indices."""
    if len(axes) not in (2, 3):
        raise StateSelectionError(
            f"select 2 or 3 axes (state names), got {len(axes)}: {list(axes)}; "
            f"available states: {', '.join(ts.states)}"
        )
    columns = tuple(ts.state_index(a) for a in axes)
    if len(set(columns)) != len(columns):
        raise StateSelectionError(
            f"axes must be distinct states, got {[ts.states[c] for c in columns]}"
        )
    return tuple(ts.states[c] for c in columns), columns


def prepare(ts: TrajectorySet, axes: Sequence[Axis]) -> PreparedGeometry:
    """Resolve axes and compute gap-aware segments and bounds in one native call."""
    names, columns = resolve_axes(ts, axes)
    raw = _core.prepare_geometry(ts.values, ts.offsets, columns)
    per: list[list[tuple[int, int]]] = [[] for _ in range(ts.n_trajectories)]
    for j, a, b in zip(raw.trajectory.tolist(), raw.start.tolist(), raw.stop.tolist(), strict=True):
        per[j].append((a, b))
    return PreparedGeometry(names, columns, raw, tuple(tuple(p) for p in per))
