"""Metadata sidecars describing exactly what an output shows.

No wall-clock timestamp is stored, so identical inputs give identical sidecars.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .geometry import PreparedGeometry
from .model import TrajectorySet

TRANSFORMATIONS_NONE = {
    "interpolation": "none",
    "decimation": "none",
    "resampling": "none",
    "projection": "state selection (no coordinate transform)",
}

GAP_POLICY = (
    "lines split at samples with any nonfinite selected coordinate (NaN/inf); never bridged; "
    "finite samples isolated between gaps drawn as point markers"
)


def sidecar_path(output: Path) -> Path:
    """Return ``<output>.metadata.json`` (e.g. ``orbit.svg.metadata.json``)."""
    return output.with_name(output.name + ".metadata.json")


def _num(value: float) -> float | None:
    return None if math.isnan(value) else float(value)


def _marker(ts: TrajectorySet, trajectory: int, row: int | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "sample": row - int(ts.offsets[trajectory]),
        "time": float(ts.time[row]),
        "file_line": None if ts.source_rows is None else int(ts.source_rows[row]),
    }


def build_metadata(
    ts: TrajectorySet,
    geom: PreparedGeometry,
    *,
    output: Path,
    render: dict[str, Any],
    markers: bool = True,
) -> dict[str, Any]:
    """Describe the input, selection, gaps, transformations and rendering of one output.

    With ``markers``, each trajectory records which sample carries its start/end marker: the sample
    index within the trajectory, its time and (for file input) its 1-based file line.
    """
    from . import __version__

    trajectories = []
    for j, name in enumerate(ts.ids):
        rows = ts.trajectory_slice(j)
        segs = geom.trajectory_segments(j)
        first, last = geom.first_drawn(j), geom.last_drawn(j)
        trajectories.append(
            {
                "id": name,
                "n_samples": rows.stop - rows.start,
                "n_segments": len(segs),
                "isolated_points": sum(1 for a, b in segs if b - a == 1),
                "nan_samples": int(geom.raw.nan_samples[j]),
                "inf_samples": int(geom.raw.inf_samples[j]),
                "t_start": float(ts.time[rows.start]),
                "t_end": float(ts.time[rows.stop - 1]),
                "t_first_drawn": None if first is None else float(ts.time[first]),
                "t_last_drawn": None if last is None else float(ts.time[last]),
                "start_marker": _marker(ts, j, first) if markers else None,
                "end_marker": _marker(ts, j, last) if markers else None,
            }
        )
    bounds = {
        axis: (None if math.isnan(lo) else [float(lo), float(hi)])
        for axis, (lo, hi) in zip(geom.axes, geom.bounds.tolist(), strict=True)
    }
    return {
        "package": "phasepulse",
        "version": __version__,
        "output": output.name,
        "input": {
            **ts.provenance,
            "n_trajectories": ts.n_trajectories,
            "n_samples": ts.n_samples,
            "states": list(ts.states),
        },
        "axes": list(geom.axes),
        "units": {axis: ts.units.get(axis) for axis in geom.axes},
        "time_unit": ts.time_unit,
        "time_order": "strictly increasing per trajectory (validated); samples never reordered",
        "gap_policy": GAP_POLICY,
        "transformations": dict(TRANSFORMATIONS_NONE),
        "trajectories": trajectories,
        "bounds": bounds,
        "render": render,
    }


def write_metadata(path: Path, metadata: dict[str, Any]) -> Path:
    """Write strict JSON (no NaN literals) and return the path."""
    path.write_text(json.dumps(metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return path
