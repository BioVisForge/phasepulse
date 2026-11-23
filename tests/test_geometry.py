import json
from pathlib import Path

import numpy as np
import pytest

from phasepulse import StateSelectionError, TrajectorySet, read_csv
from phasepulse.geometry import prepare
from phasepulse.metadata import build_metadata, write_metadata


def gapped() -> TrajectorySet:
    nan = np.nan
    values = np.array(
        [
            [nan, 0.0],
            [1.0, 1.0],
            [2.0, 2.0],
            [nan, 3.0],
            [4.0, 4.0],
            [nan, 5.0],  # traj a
            [0.0, 0.0],
            [1.0, -1.0],
        ],  # traj b
    )
    return TrajectorySet(
        time=np.array([0.0, 0.5, 1.5, 2.0, 2.2, 3.0, 10.0, 11.0]),
        values=values,
        offsets=np.array([0, 6, 8]),
        ids=("a", "b"),
        states=("x", "y"),
        units={"x": "mM"},
        time_unit="s",
    )


def test_unknown_state_lists_available() -> None:
    with pytest.raises(StateSelectionError, match=r"unknown state 'q'; available: x, y"):
        prepare(gapped(), ("x", "q"))


def test_axes_must_be_distinct() -> None:
    with pytest.raises(StateSelectionError, match="distinct"):
        prepare(gapped(), ("x", 0))


@pytest.mark.parametrize("axes", [("x",), ("x", "y", "x", "y")])
def test_axes_count(axes: tuple[str, ...]) -> None:
    with pytest.raises(StateSelectionError, match="2 or 3 axes"):
        prepare(gapped(), axes)


def test_integer_axes_resolve_to_names() -> None:
    geom = prepare(gapped(), (1, 0))
    assert geom.axes == ("y", "x")
    assert geom.columns == (1, 0)


def test_segments_per_trajectory() -> None:
    geom = prepare(gapped(), ("x", "y"))
    assert geom.trajectory_segments(0) == [(1, 3), (4, 5)]
    assert geom.trajectory_segments(1) == [(6, 8)]


def test_start_end_are_first_last_finite() -> None:
    geom = prepare(gapped(), ("x", "y"))
    assert geom.first_drawn(0) == 1 and geom.last_drawn(0) == 4
    assert geom.first_drawn(1) == 6 and geom.last_drawn(1) == 7


def test_bounds_over_all_trajectories() -> None:
    geom = prepare(gapped(), ("x", "y"))
    assert geom.bounds.tolist() == [[0.0, 4.0], [-1.0, 4.0]]


def test_all_nan_trajectory_has_no_drawn_samples() -> None:
    ts = TrajectorySet(
        time=np.array([0.0, 1.0, 0.0]),
        values=np.array([[np.nan, 1.0], [np.nan, 2.0], [1.0, 1.0]]),
        offsets=np.array([0, 2, 3]),
        ids=("empty", "ok"),
        states=("x", "y"),
    )
    geom = prepare(ts, ("x", "y"))
    assert geom.trajectory_segments(0) == []
    assert geom.first_drawn(0) is None and geom.last_drawn(0) is None


def test_metadata_reports_gaps(tmp_path: Path) -> None:
    ts = gapped()
    meta = build_metadata(ts, prepare(ts, ("x", "y")), output=tmp_path / "o.svg", render={})
    a, b = meta["trajectories"]
    assert a == {
        "id": "a",
        "n_samples": 6,
        "n_segments": 2,
        "isolated_points": 1,
        "nan_samples": 3,
        "inf_samples": 0,
        "t_start": 0.0,
        "t_end": 3.0,
        "t_first_drawn": 0.5,
        "t_last_drawn": 2.2,
        "start_marker": {"sample": 1, "time": 0.5, "file_line": None},
        "end_marker": {"sample": 4, "time": 2.2, "file_line": None},
        "style": None,  # set by plot_phase/animate_phase from the drawn scene
    }
    assert b["n_segments"] == 1 and b["isolated_points"] == 0
    assert meta["axes"] == ["x", "y"]
    assert meta["units"] == {"x": "mM", "y": None}
    assert meta["time_unit"] == "s"
    assert meta["bounds"] == {"x": [0.0, 4.0], "y": [-1.0, 4.0]}


def test_metadata_declares_no_transformations(tmp_path: Path) -> None:
    ts = gapped()
    meta = build_metadata(ts, prepare(ts, ("x", "y")), output=tmp_path / "o.svg", render={})
    assert meta["transformations"] == {
        "interpolation": "none",
        "decimation": "none",
        "resampling": "none",
        "projection": "state selection (no coordinate transform)",
    }
    assert meta["package"] == "phasepulse"
    assert "version" in meta


def test_metadata_is_strict_json_with_null_for_missing_bounds(tmp_path: Path) -> None:
    ts = TrajectorySet(
        time=np.array([0.0, 1.0]),
        values=np.array([[np.nan, 1.0], [np.nan, 2.0]]),
        offsets=np.array([0, 2]),
        ids=("a",),
        states=("x", "y"),
    )
    meta = build_metadata(ts, prepare(ts, ("x", "y")), output=tmp_path / "o.svg", render={})
    path = write_metadata(tmp_path / "o.svg.metadata.json", meta)
    loaded = json.loads(path.read_text())
    assert loaded["bounds"]["x"] is None
    assert loaded["trajectories"][0]["t_first_drawn"] is None


def test_metadata_includes_csv_provenance(orbit_csv: Path, tmp_path: Path) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    meta = build_metadata(ts, prepare(ts, ("x", "y")), output=tmp_path / "o.svg", render={"dpi": 1})
    assert meta["input"]["source"] == "csv"
    assert meta["input"]["n_trajectories"] == 2
    assert meta["input"]["n_samples"] == 214
    assert meta["render"] == {"dpi": 1}
