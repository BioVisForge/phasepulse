"""Public one-call API."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .errors import InputError
from .geometry import Axis, PreparedGeometry, prepare
from .io import read_csv
from .metadata import build_metadata, sidecar_path, summary, write_metadata
from .model import TrajectorySet
from .output import OutputSet
from .render import (
    DEFAULT_AZIM,
    DEFAULT_ELEV,
    DEFAULT_TOLERANCE_PX,
    FIDELITY_RC,
    THEMES,
    PhaseScene,
    check_output,
    environment,
    save_figure,
)

DataSource = TrajectorySet | str | os.PathLike[str]


@dataclass(frozen=True)
class PlotResult:
    """What :func:`plot_phase` wrote.

    Attributes:
        output: The figure file.
        metadata_path: The ``<output>.metadata.json`` sidecar, or ``None`` if disabled.
        metadata: The metadata dictionary (also written to the sidecar).
    """

    output: Path
    metadata_path: Path | None
    metadata: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """JSON-ready summary built from :attr:`metadata` (the same source as the sidecar)."""
        return {
            "output": str(self.output),
            "metadata_path": None if self.metadata_path is None else str(self.metadata_path),
            **summary(self.metadata),
        }


def _load(
    data: DataSource,
    *,
    time: str,
    trajectory: str | None,
    states: Sequence[str] | None,
    units: Mapping[str, str] | None,
    time_unit: str | None,
) -> TrajectorySet:
    source: object = data
    if isinstance(source, TrajectorySet):
        given = {
            "time": time != "time",
            "trajectory": trajectory is not None,
            "states": states is not None,
            "units": units is not None,
            "time_unit": time_unit is not None,
        }
        used = [name for name, flag in given.items() if flag]
        if used:
            raise InputError(
                f"{', '.join(used)} only apply when reading a file; set them when building the "
                "TrajectorySet instead"
            )
        return source
    if isinstance(source, (str, os.PathLike)):
        return read_csv(
            source,
            time=time,
            trajectory=trajectory,
            states=states,
            units=units,
            time_unit=time_unit,
        )
    if isinstance(source, np.ndarray):
        raise InputError(
            "plot_phase does not guess the layout of a bare array; wrap it with "
            "TrajectorySet.from_arrays(values, time=..., states=[...]) first"
        )
    raise InputError(
        f"unsupported input type {type(source).__name__}; pass a file path or TrajectorySet"
    )


def render_info(
    out: Path,
    geom: PreparedGeometry,
    *,
    title: str | None,
    show_markers: bool,
    equal_aspect: bool,
    figsize: tuple[float, float],
    dpi: int,
    elev: float,
    azim: float,
    theme: str = "light",
) -> dict[str, Any]:
    """The ``render`` block of the metadata, shared by figures and animations."""
    three_d = len(geom.axes) == 3
    return {
        **environment(),
        "backend": "matplotlib",
        "format": out.suffix.lower().lstrip("."),
        "figsize_in": list(figsize),
        "dpi": dpi,
        "markers": "start=open circle at first finite sample, end=filled square at last "
        "finite sample"
        if show_markers
        else "none",
        "equal_aspect": equal_aspect,
        "path_simplify": bool(FIDELITY_RC["path.simplify"]),
        "theme": {"name": theme, **THEMES[theme]},
        "title": title,
        # mplot3d orders whole trajectories (one collection each) by their nearest point;
        # crossing curves can be drawn in the wrong front/back order (tests/test_render3d.py).
        "depth_sorting": "per-trajectory (approximate)" if three_d else None,
        "camera": {"elev": float(elev), "azim": float(azim), "projection": "persp"}
        if three_d
        else None,
    }


def plot_phase(
    data: DataSource,
    *,
    output: str | os.PathLike[str],
    axes: Sequence[Axis] = ("x", "y"),
    title: str | None = None,
    time: str = "time",
    trajectory: str | None = None,
    states: Sequence[str] | None = None,
    units: Mapping[str, str] | None = None,
    time_unit: str | None = None,
    show_markers: bool = True,
    equal_aspect: bool = False,
    figsize: tuple[float, float] = (6.0, 5.0),
    dpi: int = 120,
    elev: float = DEFAULT_ELEV,
    azim: float = DEFAULT_AZIM,
    decimate: str | None = None,
    tolerance_px: float = DEFAULT_TOLERANCE_PX,
    theme: str = "light",
    metadata: bool = True,
) -> PlotResult:
    """Render a 2D or 3D phase portrait of precomputed trajectories to SVG, PNG or PDF.

    Args:
        data: A :class:`TrajectorySet` or a CSV/TSV path (read with :func:`read_csv`).
        output: Figure path; the suffix selects the format.
        axes: Two or three state names (or column indices): x, y and optionally z.
        title: Optional figure title.
        time: Time column name (file input only).
        trajectory: Trajectory-id column name (file input only).
        states: State columns to read (file input only).
        units: Unit label per state (file input only); shown as ``state [unit]``.
        time_unit: Unit of time (file input only); recorded in metadata.
        show_markers: Mark the first and last drawn sample of each trajectory.
        equal_aspect: Use the same scale on both axes (only meaningful for commensurate units).
        figsize: Figure size in inches.
        dpi: Raster resolution (PNG) and nominal resolution for vector output.
        elev: 3D camera elevation in degrees (fixed; recorded in metadata).
        azim: 3D camera azimuth in degrees (fixed; recorded in metadata).
        decimate: ``None`` (default, every sample drawn) or ``"rdp"``: opt-in pixel-space
            simplification of the drawn path (2D only); recorded in metadata with its measured
            deviation. Topology is not preserved.
        tolerance_px: Largest allowed deviation of the drawn path, in pixels, with ``"rdp"``.
        theme: ``"light"`` (default) or ``"dark"``; trajectory colours are the same in both.
        metadata: Write ``<output>.metadata.json``.

    Returns:
        Paths written and the metadata describing the figure.
    """
    out = Path(output)
    check_output(out)
    ts = _load(
        data, time=time, trajectory=trajectory, states=states, units=units, time_unit=time_unit
    )
    geom = prepare(ts, axes)
    scene = PhaseScene(
        ts,
        geom,
        title=title,
        show_markers=show_markers,
        equal_aspect=equal_aspect,
        figsize=figsize,
        dpi=dpi,
        elev=elev,
        azim=azim,
        decimate=decimate,
        tolerance_px=tolerance_px,
        theme=theme,
    )
    fig = scene.figure
    meta = build_metadata(
        ts,
        geom,
        output=out,
        markers=show_markers,
        decimation=scene.decimation,
        styles=scene.styles,
        render=render_info(
            out,
            geom,
            title=title,
            show_markers=show_markers,
            equal_aspect=equal_aspect,
            figsize=figsize,
            dpi=dpi,
            elev=elev,
            azim=azim,
            theme=theme,
        ),
    )
    meta_path = sidecar_path(out) if metadata else None
    with OutputSet() as outputs:
        outputs.stage(out, lambda tmp: save_figure(fig, tmp, suffix=out.suffix), "figure")
        if meta_path is not None:
            outputs.stage(meta_path, lambda tmp: write_metadata(tmp, meta), "metadata")
        outputs.publish()
    return PlotResult(output=out, metadata_path=meta_path, metadata=meta)


def validate_trajectories(
    data: DataSource,
    *,
    time: str = "time",
    trajectory: str | None = None,
    states: Sequence[str] | None = None,
    units: Mapping[str, str] | None = None,
    time_unit: str | None = None,
) -> dict[str, Any]:
    """Load and validate input without rendering; return a JSON-serialisable report.

    Raises the same errors as :func:`plot_phase` for invalid input.
    """
    ts = _load(
        data, time=time, trajectory=trajectory, states=states, units=units, time_unit=time_unit
    )
    finite = np.isfinite(ts.values)
    trajectories = []
    for j, name in enumerate(ts.ids):
        rows = ts.trajectory_slice(j)
        dt = np.diff(ts.time[rows])
        trajectories.append(
            {
                "id": name,
                "n_samples": rows.stop - rows.start,
                "t_start": float(ts.time[rows.start]),
                "t_end": float(ts.time[rows.stop - 1]),
                "min_dt": float(np.min(dt)) if dt.size else None,
                "max_dt": float(np.max(dt)) if dt.size else None,
                "nonfinite": {s: int((~finite[rows, k]).sum()) for k, s in enumerate(ts.states)},
            }
        )
    return {
        "valid": True,
        "n_trajectories": ts.n_trajectories,
        "n_samples": ts.n_samples,
        "states": list(ts.states),
        "units": dict(ts.units),
        "time_unit": ts.time_unit,
        "input": dict(ts.provenance),
        "trajectories": trajectories,
    }


__all__ = ["PlotResult", "plot_phase", "validate_trajectories"]
