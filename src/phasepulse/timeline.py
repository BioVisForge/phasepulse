"""Physical-time queries on trajectories (the basis of animation frames).

Physical (model or measurement) time is the ``time`` stored in a :class:`TrajectorySet`. It is
distinct from an animation's frame index and from video seconds; those mappings are chosen
explicitly by the animation API (Milestone 2) and recorded in metadata.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray

from . import _core
from .errors import InputError
from .model import TrajectorySet


def sample_cursor(ts: TrajectorySet, times: ArrayLike) -> NDArray[np.int64]:
    """Which samples exist at each requested physical time.

    For each requested time ``tau`` and trajectory ``j``, the result holds the local index of the
    **last sample with** ``t <= tau`` (exact comparison, no tolerance), or ``-1`` if ``tau`` precedes
    that trajectory's first sample. After a trajectory ends, the cursor stays on its last sample.
    Nothing is interpolated: a time between two samples selects the earlier sample.

    Args:
        ts: Validated trajectories (time strictly increasing per trajectory).
        times: Finite physical times, in any order; a scalar is treated as one time.

    Returns:
        ``int64`` array of shape ``(len(times), ts.n_trajectories)``.

    Raises:
        InputError: A requested time is NaN, infinite or not numeric.
    """
    try:
        taus = np.ascontiguousarray(np.atleast_1d(np.asarray(times, dtype=np.float64)))
    except (TypeError, ValueError) as error:
        raise InputError(f"requested times must be numeric: {error}") from error
    if taus.ndim != 1:
        raise InputError(f"requested times must be 1D, got shape {taus.shape}")
    bad = np.flatnonzero(~np.isfinite(taus))
    if bad.size:
        raise InputError(
            f"requested time {int(bad[0])} is not finite ({taus[bad[0]]}); use finite physical times"
        )
    return _core.time_cursor(ts.time, ts.offsets, taus)
