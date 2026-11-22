"""Canonical trajectory data model (no rendering).

Ragged trajectories are concatenated, never padded: trajectory ``j`` owns global rows
``offsets[j]:offsets[j + 1]`` of ``time`` and ``values``. Samples keep their observed order.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

from . import _core
from .errors import InputError, StateSelectionError, TimeOrderError


def _fmt(value: float) -> str:
    """Format a time value compactly for messages."""
    return f"{value:.12g}"


def _readonly(array: ArrayLike, dtype: type, name: str, ndim: int) -> NDArray[Any]:
    try:
        out = np.require(array, dtype=dtype, requirements="C")
    except (TypeError, ValueError) as error:
        raise InputError(f"{name} must be numeric: {error}") from error
    if out.ndim != ndim:
        raise InputError(f"{name} must be {ndim}D, got shape {out.shape}")
    view = out.view()
    view.flags.writeable = False
    return view


@dataclass(frozen=True)
class TrajectorySet:
    """One or more labelled trajectories with independent, strictly increasing time.

    Arrays are stored as read-only views. Arrays that are already C-contiguous with the right
    dtype are **not copied**; mutating them afterwards bypasses validation. Use
    :meth:`from_arrays` (which copies by default) when that matters.

    Attributes:
        time: ``float64[N]`` sample times, trajectory-major, in observed order.
        values: ``float64[N, S]`` state values; NaN/inf mark missing or nonfinite samples.
        offsets: ``int64[T + 1]`` row partition; every trajectory has at least one sample.
        ids: Unique trajectory identifiers, length ``T``.
        states: Unique state names, length ``S``.
        units: State name to unit label, only for states whose unit is known.
        time_unit: Unit label of ``time``, if known.
        source_rows: Optional 1-based input file line per sample, used in error messages.
        provenance: Where the data came from and how it was read.
    """

    time: NDArray[np.float64]
    values: NDArray[np.float64]
    offsets: NDArray[np.int64]
    ids: tuple[str, ...]
    states: tuple[str, ...]
    units: Mapping[str, str] = field(default_factory=dict)
    time_unit: str | None = None
    source_rows: NDArray[np.int64] | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        set_ = object.__setattr__
        set_(self, "time", _readonly(self.time, np.float64, "time", 1))
        set_(self, "values", _readonly(self.values, np.float64, "values", 2))
        set_(self, "offsets", _readonly(self.offsets, np.int64, "offsets", 1))
        set_(self, "ids", tuple(str(i) for i in self.ids))
        set_(self, "states", tuple(str(s) for s in self.states))
        set_(self, "units", {str(k): str(v) for k, v in dict(self.units).items()})
        set_(self, "provenance", dict(self.provenance))
        if self.source_rows is not None:
            set_(self, "source_rows", _readonly(self.source_rows, np.int64, "source_rows", 1))
        self._check_structure()
        self._check_time()

    def _check_structure(self) -> None:
        n_rows, n_cols = self.values.shape
        if len(self.time) != n_rows:
            raise InputError(f"time has {len(self.time)} samples but values has {n_rows} rows")
        if n_cols != len(self.states):
            raise InputError(
                f"values has {n_cols} columns but {len(self.states)} state names were given; "
                "pass exactly one name per column"
            )
        if n_cols == 0:
            raise InputError("at least one state is required")
        if len(set(self.ids)) != len(self.ids):
            raise InputError(f"trajectory ids must be unique, got {list(self.ids)}")
        if len(set(self.states)) != len(self.states):
            raise InputError(f"state names must be unique, got {list(self.states)}")
        for name in self.units:
            if name not in self.states:
                raise InputError(
                    f"units given for unknown state {name!r}; states are {', '.join(self.states)}"
                )
        if len(self.offsets) - 1 != len(self.ids):
            raise InputError(
                f"{len(self.ids)} trajectory ids but offsets describe {len(self.offsets) - 1} "
                "trajectories"
            )
        if self.source_rows is not None and len(self.source_rows) != n_rows:
            raise InputError("source_rows must have one entry per sample")

    def _where(self, sample: int) -> str:
        if self.source_rows is not None:
            return f" (file line {int(self.source_rows[sample])})"
        return ""

    def _check_time(self) -> None:
        issue = _core.validate_time(self.time, self.offsets)
        if issue is None:
            return
        if issue.kind == "bad_offsets":
            raise InputError(
                "offsets must start at 0, increase strictly (no empty trajectory) and end at the "
                f"number of samples ({self.n_samples}); got {self.offsets.tolist()}"
            )
        name = self.ids[issue.trajectory]
        local = issue.sample - int(self.offsets[issue.trajectory])
        where = f"trajectory {name!r}: sample {local}{self._where(issue.sample)}"
        if issue.kind == "non_finite":
            raise TimeOrderError(
                f"{where}: time is missing or not finite ({_fmt(issue.value)}). Every sample needs "
                "a finite time; remove the row or supply its time."
            )
        relation = (
            f"t={_fmt(issue.value)} repeats the previous time"
            if issue.value == issue.previous
            else f"t={_fmt(issue.value)} follows t={_fmt(issue.previous)}"
        )
        raise TimeOrderError(
            f"{where}: time is not strictly increasing: {relation}. PhasePulse never reorders "
            "samples; sort the trajectory by time yourself or remove the duplicate/out-of-order row."
        )

    @property
    def n_trajectories(self) -> int:
        """Number of trajectories."""
        return len(self.ids)

    @property
    def n_samples(self) -> int:
        """Total number of samples over all trajectories."""
        return len(self.time)

    @property
    def n_states(self) -> int:
        """Number of state variables."""
        return len(self.states)

    def trajectory_slice(self, index: int) -> slice:
        """Global row slice of trajectory ``index``."""
        return slice(int(self.offsets[index]), int(self.offsets[index + 1]))

    def state_index(self, state: str | int) -> int:
        """Resolve a state name or column index to a column index."""
        if isinstance(state, (int, np.integer)) and not isinstance(state, bool):
            if 0 <= state < self.n_states:
                return int(state)
            raise StateSelectionError(
                f"state index {state} is out of range for {self.n_states} states "
                f"({', '.join(self.states)})"
            )
        if state in self.states:
            return self.states.index(str(state))
        raise StateSelectionError(f"unknown state {state!r}; available: {', '.join(self.states)}")

    @classmethod
    def from_arrays(
        cls,
        values: ArrayLike,
        *,
        time: ArrayLike,
        states: Sequence[str],
        trajectory_id: str = "trajectory",
        units: Mapping[str, str] | None = None,
        time_unit: str | None = None,
        copy: bool = True,
    ) -> TrajectorySet:
        """Build a single-trajectory set from ``values[n_time, n_state]`` and ``time[n_time]``.

        No axis is guessed: ``values`` must have one row per time and one column per state name.
        """
        try:
            array = np.array(values, dtype=np.float64, copy=copy)
        except (TypeError, ValueError) as error:
            raise InputError(f"values must be numeric: {error}") from error
        t = np.array(time, dtype=np.float64, copy=copy)
        if array.ndim != 2:
            raise InputError(
                f"values must be 2D with shape (n_time, n_state), got shape {array.shape}"
            )
        n_states = len(states)
        if (
            array.shape[1] != n_states
            and array.shape[0] == n_states
            and t.ndim == 1
            and array.shape[1] == len(t)
        ):
            raise InputError(
                f"values has shape {array.shape}, which looks transposed (states x time); pass "
                "values.T. SciPy's solve_ivp returns y with shape (n_states, n_time)."
            )
        return cls(
            time=t,
            values=array,
            offsets=np.array([0, array.shape[0]], dtype=np.int64),
            ids=(trajectory_id,),
            states=tuple(states),
            units=dict(units or {}),
            time_unit=time_unit,
            provenance={"source": "arrays"},
        )
