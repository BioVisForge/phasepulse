"""Adapters from common scientific containers to :class:`~phasepulse.model.TrajectorySet`.

Optional libraries are imported only when their adapter is called. No adapter runs a solver,
evaluates dense output, interpolates or reorders samples.
"""

from __future__ import annotations

import importlib
import warnings
from collections.abc import Mapping, Sequence
from dataclasses import replace
from types import ModuleType
from typing import Any

import numpy as np

from .errors import InputError, OptionalDependencyError, PhasePulseWarning
from .model import TrajectorySet, group_long_form


def _require(module: str, extra: str) -> ModuleType:
    try:
        return importlib.import_module(module)
    except ImportError as error:
        raise OptionalDependencyError(
            f"this adapter needs the optional dependency {module!r}; install it with: "
            f"pip install 'phasepulse[{extra}]'"
        ) from error


def _column(columns: Sequence[str], name: str, role: str) -> str:
    if name not in columns:
        raise InputError(f"no {role} column {name!r}; available columns: {', '.join(columns)}")
    return name


def from_pandas(
    df: Any,
    *,
    time: str = "time",
    trajectory: str | None = None,
    states: Sequence[str] | None = None,
    units: Mapping[str, str] | None = None,
    time_unit: str | None = None,
    trajectory_id: str = "trajectory",
) -> TrajectorySet:
    """Read a long-form ``pandas.DataFrame`` (one row per sample).

    Grouping follows :func:`phasepulse.read_csv`: trajectories in order of first appearance, rows in
    DataFrame order. ``None``/``NaN``/``pd.NA`` state values become NaN (gaps).
    """
    pd = _require("pandas", "pandas")
    if not isinstance(df, pd.DataFrame):
        raise InputError(f"from_pandas expects a pandas.DataFrame, got {type(df).__name__}")
    columns = [str(c) for c in df.columns]
    _column(columns, time, "time")
    if trajectory is not None:
        _column(columns, trajectory, "trajectory")
    names = (
        [c for c in columns if c not in (time, trajectory)]
        if states is None
        else [_column(columns, s, "state") for s in states]
    )
    blocks = []
    for name in [time, *names]:
        try:
            blocks.append(df[name].to_numpy(dtype=np.float64, na_value=np.nan))
        except (TypeError, ValueError) as error:
            raise InputError(
                f"column {name!r} is not numeric ({df[name].dtype}); select numeric state columns "
                "with states=[...] or pass trajectory=... for an id column"
            ) from error
    t, values = blocks[0], np.column_stack(blocks[1:])
    if trajectory is None:
        ids: tuple[str, ...] = (trajectory_id,)
        offsets = np.array([0, len(t)], dtype=np.int64)
    else:
        labels_raw = df[trajectory]
        if labels_raw.isna().any():
            row = int(np.flatnonzero(labels_raw.isna().to_numpy())[0])
            raise InputError(
                f"missing trajectory id in column {trajectory!r} at row position {row}"
            )
        ids, perm, offsets = group_long_form([str(v) for v in labels_raw.tolist()])
        t, values = t[perm], values[perm]
    return TrajectorySet(
        time=t,
        values=values,
        offsets=offsets,
        ids=ids,
        states=tuple(names),
        units=dict(units or {}),
        time_unit=time_unit,
        provenance={"source": "pandas", "time_column": time, "trajectory_column": trajectory},
    )


def from_xarray(
    da: Any,
    *,
    time_dim: str = "time",
    state_dim: str = "state",
    trajectory_dim: str | None = None,
    units: Mapping[str, str] | None = None,
    time_unit: str | None = None,
    trajectory_id: str = "trajectory",
) -> TrajectorySet:
    """Read an ``xarray.DataArray`` whose dimensions are identified **by name**.

    Dimensions may be in any order; no other dimensions are allowed. State and trajectory labels
    come from their coordinates. The time unit defaults to ``da[time_dim].attrs["units"]``; state
    units default to ``da.attrs["units"]`` (applied to every state, as that attribute describes the
    whole array). Explicit ``units``/``time_unit`` take precedence.
    """
    xr = _require("xarray", "xarray")
    if not isinstance(da, xr.DataArray):
        raise InputError(f"from_xarray expects an xarray.DataArray, got {type(da).__name__}")
    dims = [str(d) for d in da.dims]
    wanted = [d for d in (trajectory_dim, time_dim, state_dim) if d is not None]
    for d in wanted:
        if d not in dims:
            raise InputError(f"no dimension {d!r}; the DataArray dims are: {', '.join(dims)}")
    for d in dims:
        if d not in wanted:
            raise InputError(
                f"unexpected dimension {d!r}; select or reduce it first (e.g. da.isel({d}=0)), or "
                "pass it as trajectory_dim"
            )
    for d in [state_dim] + ([trajectory_dim] if trajectory_dim else []):
        if d not in da.coords:
            raise InputError(
                f"dimension {d!r} has no coordinate labels; add them with "
                f"da.assign_coords({d}=[...])"
            )
    t_values = np.asarray(da[time_dim].values)
    if t_values.dtype.kind in "mM":
        raise InputError(
            "datetime/timedelta time coordinates are not supported yet; convert to numeric time "
            "with an explicit unit, e.g. (t - t0) / np.timedelta64(1, 's'), and pass time_unit='s'"
        )
    states = [str(s) for s in da[state_dim].values.tolist()]
    t_unit = time_unit if time_unit is not None else da[time_dim].attrs.get("units")
    array_unit = da.attrs.get("units")
    if units is not None:
        state_units, unit_source = dict(units), "explicit units argument"
    elif array_unit:
        state_units = dict.fromkeys(states, str(array_unit))
        unit_source = "DataArray.attrs['units']"
    else:
        state_units, unit_source = {}, "none"
    if trajectory_dim is None:
        values = np.asarray(da.transpose(time_dim, state_dim).values)
        ts = TrajectorySet.from_arrays(
            values, time=t_values, states=states, trajectory_id=trajectory_id,
            units=state_units, time_unit=t_unit,
        )  # fmt: skip
    else:
        values = np.asarray(da.transpose(trajectory_dim, time_dim, state_dim).values)
        ids = [str(i) for i in da[trajectory_dim].values.tolist()]
        ts = TrajectorySet.from_dense(
            values, time=t_values, states=states, ids=ids, units=state_units, time_unit=t_unit
        )
    return replace(
        ts,
        provenance={
            "source": "xarray",
            "dims": dims,
            "time_dim": time_dim,
            "state_dim": state_dim,
            "trajectory_dim": trajectory_dim,
            "state_units_from": unit_source,
        },
    )


def from_scipy(
    result: Any,
    *,
    states: Sequence[str],
    trajectory_id: str = "solve_ivp",
    units: Mapping[str, str] | None = None,
    time_unit: str | None = None,
) -> TrajectorySet:
    """Read a SciPy ``solve_ivp`` result (``OdeResult``) without importing SciPy.

    Uses only the stored samples ``result.t[n_time]`` and ``result.y[n_states, n_time]``
    (transposed to one row per time). Dense output (``result.sol``) is never evaluated and event
    arrays are ignored. A result with ``success == False`` is accepted with a warning.
    """
    if not (hasattr(result, "t") and hasattr(result, "y")):
        raise InputError(
            f"from_scipy needs attributes t and y (a solve_ivp result); got {type(result).__name__}"
        )
    t = np.asarray(result.t, dtype=np.float64)
    y = np.asarray(result.y, dtype=np.float64)
    expected = (len(states), len(t))
    if y.shape != expected:
        raise InputError(
            f"y has shape {y.shape}; expected (n_states={expected[0]}, n_time={expected[1]}) as "
            "returned by solve_ivp. Check that states lists every state in order."
        )
    success = bool(getattr(result, "success", True))
    message = str(getattr(result, "message", ""))
    if not success:
        warnings.warn(
            f"solve_ivp reported failure ({message}); plotting the samples it returned",
            PhasePulseWarning,
            stacklevel=2,
        )
    ts = TrajectorySet.from_arrays(
        y.T, time=t, states=states, trajectory_id=trajectory_id, units=units, time_unit=time_unit
    )
    return replace(
        ts,
        provenance={
            "source": "scipy",
            "layout": "OdeResult.y transposed to (n_time, n_states)",
            "success": success,
            "solver_message": message,
            "dense_output_used": False,
        },
    )


def from_jax(
    values: Any,
    *,
    time: Any,
    states: Sequence[str],
    trajectory_id: str = "trajectory",
    units: Mapping[str, str] | None = None,
    time_unit: str | None = None,
) -> TrajectorySet:
    """Copy JAX arrays to host memory with ``jax.device_get`` and read them like NumPy arrays.

    ``device_get`` blocks until pending computations producing the arrays finish and copies the data
    from the accelerator to host RAM; for large arrays this costs time and memory. Layout is the
    same as :meth:`TrajectorySet.from_arrays`: ``values[n_time, n_state]``, ``time[n_time]``.
    """
    jax = _require("jax", "jax")
    host_values, host_time = jax.device_get((values, time))
    ts = TrajectorySet.from_arrays(
        np.asarray(host_values),
        time=np.asarray(host_time),
        states=states,
        trajectory_id=trajectory_id,
        units=units,
        time_unit=time_unit,
        copy=False,
    )
    return replace(
        ts,
        provenance={
            "source": "jax",
            "transfer": "explicit jax.device_get (device-to-host copy, blocks until computed)",
        },
    )


__all__ = ["from_jax", "from_pandas", "from_scipy", "from_xarray"]
