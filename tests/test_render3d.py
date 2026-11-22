import json
from pathlib import Path

import numpy as np
import pytest
from mpl_toolkits.mplot3d.art3d import Line3DCollection

from phasepulse import TrajectorySet, plot_phase, read_csv
from phasepulse.geometry import prepare
from phasepulse.render import render_static


def helix_with_gap() -> TrajectorySet:
    t = np.linspace(0, 4 * np.pi, 40)
    values = np.column_stack([np.cos(t), np.sin(t), t / 10])
    values[15:18, 2] = np.nan  # z missing: 3D line must split, even though x, y are finite
    return TrajectorySet.from_arrays(values, time=t, states=["x", "y", "z"], units={"z": "mm"})


def test_3d_segments_follow_gaps() -> None:
    ts = helix_with_gap()
    fig = render_static(ts, prepare(ts, ("x", "y", "z")))
    (collection,) = [c for c in fig.axes[0].collections if isinstance(c, Line3DCollection)]
    segs = collection._segments3d  # the data-space polylines (pre-projection)
    assert [len(s) for s in segs] == [15, 22]
    np.testing.assert_array_equal(np.asarray(segs[0]), ts.values[0:15])
    np.testing.assert_array_equal(np.asarray(segs[1]), ts.values[18:40])


def test_3d_projection_of_2d_selection_ignores_unselected_gap() -> None:
    ts = helix_with_gap()
    fig = render_static(ts, prepare(ts, ("x", "y")))
    (collection,) = fig.axes[0].collections[:1]
    assert [len(s) for s in collection.get_segments()] == [40]


def test_3d_labels_units_and_limits() -> None:
    ts = helix_with_gap()
    fig = render_static(ts, prepare(ts, ("x", "y", "z")))
    ax = fig.axes[0]
    assert (ax.get_xlabel(), ax.get_ylabel(), ax.get_zlabel()) == ("x", "y", "z [mm]")
    zlo, zhi = ax.get_zlim()
    z = ts.values[:, 2]
    assert zlo < np.nanmin(z) and zhi > np.nanmax(z)


def test_3d_camera_fixed_and_recorded(tmp_path: Path) -> None:
    ts = helix_with_gap()
    fig = render_static(ts, prepare(ts, ("x", "y", "z")), elev=10.0, azim=45.0)
    assert (fig.axes[0].elev, fig.axes[0].azim) == (10.0, 45.0)
    result = plot_phase(ts, axes=("x", "y", "z"), output=tmp_path / "h.svg", elev=10.0, azim=45.0)
    assert result.metadata["render"]["camera"] == {
        "elev": 10.0,
        "azim": 45.0,
        "projection": "persp",
    }


def test_2d_metadata_has_no_camera(tmp_path: Path) -> None:
    ts = helix_with_gap()
    result = plot_phase(ts, axes=("x", "y"), output=tmp_path / "h.svg")
    assert result.metadata["render"]["camera"] is None


def test_3d_svg_deterministic(orbit_csv: Path, tmp_path: Path) -> None:
    a, b = tmp_path / "a.svg", tmp_path / "b.svg"
    for out in (a, b):
        plot_phase(orbit_csv, axes=("x", "y", "z"), trajectory="trajectory", output=out)
    assert a.read_bytes() == b.read_bytes()


def test_3d_start_end_markers(orbit_csv: Path) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    fig = render_static(ts, prepare(ts, ("x", "y", "z")))
    start = next(ln for ln in fig.axes[0].lines if ln.get_gid() == "start:spiral")
    x, y, z = start.get_data_3d()
    row = ts.trajectory_slice(1).start
    assert (x[0], y[0], z[0]) == tuple(ts.values[row])


def test_3d_metadata_bounds(tmp_path: Path) -> None:
    ts = helix_with_gap()
    result = plot_phase(ts, axes=("x", "y", "z"), output=tmp_path / "h.png")
    meta = json.loads(result.metadata_path.read_text())  # type: ignore[union-attr]
    assert list(meta["bounds"]) == ["x", "y", "z"]
    assert meta["trajectories"][0]["nan_samples"] == 3


@pytest.mark.parametrize("bad", [{"elev": float("nan")}, {"azim": float("inf")}])
def test_camera_must_be_finite(bad: dict[str, float], tmp_path: Path) -> None:
    from phasepulse import InputError

    with pytest.raises(InputError, match="camera"):
        plot_phase(helix_with_gap(), axes=("x", "y", "z"), output=tmp_path / "h.svg", **bad)


def test_3d_tick_labels_are_sparse_enough_to_read(orbit_csv: Path) -> None:
    # Default mplot3d locators produced 9 overlapping x tick labels at 7x5 in.
    ts = read_csv(orbit_csv, trajectory="trajectory")
    fig = render_static(ts, prepare(ts, ("x", "y", "z")), figsize=(7, 5))
    ax = fig.axes[0]
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        lo, hi = axis.get_view_interval()
        ticks = [t for t in axis.get_major_locator()() if lo <= t <= hi]
        assert len(ticks) <= 6, ticks


def crossing_pair() -> TrajectorySet:
    # Camera elev=0, azim=-90 looks along +y (smaller y is nearer); screen x = x, screen y = z.
    # A (y=-1) is in front of B (y=0) where they cross, but B's ends (y=-3) are the nearest points.
    s = np.linspace(-1.0, 1.0, 201)
    a = np.column_stack([s, np.full_like(s, -1.0), np.zeros_like(s)])
    b = np.column_stack([np.zeros_like(s), -3.0 * s**2, s])
    return TrajectorySet.from_trajectories(
        [("A", s, a), ("B", s + 10.0, b)], states=["x", "y", "z"]
    )


def crossing_pixel_rgb(ts: TrajectorySet) -> np.ndarray:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from mpl_toolkits.mplot3d import proj3d

    fig = render_static(
        ts,
        prepare(ts, ("x", "y", "z")),
        elev=0.0,
        azim=-90.0,
        show_markers=False,
        figsize=(4, 4),
        dpi=100,
    )
    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    ax = fig.axes[0]
    x2, y2, _ = proj3d.proj_transform(0.0, -1.0, 0.0, ax.get_proj())
    px, py = ax.transData.transform((x2, y2))
    img = np.asarray(canvas.buffer_rgba())[..., :3] / 255.0
    return img[round(img.shape[0] - py), round(px)]


def test_3d_crossing_curves_are_both_drawn_whole() -> None:
    ts = crossing_pair()
    fig = render_static(ts, prepare(ts, ("x", "y", "z")), elev=0.0, azim=-90.0)
    lines = [c for c in fig.axes[0].collections if isinstance(c, Line3DCollection)]
    assert [c.get_gid() for c in lines] == ["line:A", "line:B"]
    assert [len(c._segments3d[0]) for c in lines] == [201, 201]


@pytest.mark.xfail(
    strict=True,
    reason="known limitation: mplot3d depth-sorts whole trajectories by their nearest point, so "
    "B (nearest at its ends) is drawn over A where A is actually in front",
)
def test_3d_crossing_shows_the_nearer_curve() -> None:
    from matplotlib.colors import to_rgb

    from phasepulse.render import TRAJECTORY_COLORS

    np.testing.assert_allclose(
        crossing_pixel_rgb(crossing_pair()), to_rgb(TRAJECTORY_COLORS[0]), atol=0.08
    )


def test_3d_metadata_declares_approximate_depth_sorting(tmp_path: Path) -> None:
    r3 = plot_phase(crossing_pair(), axes=("x", "y", "z"), output=tmp_path / "c.svg")
    assert r3.metadata["render"]["depth_sorting"] == "per-trajectory (approximate)"
    r2 = plot_phase(crossing_pair(), axes=("x", "z"), output=tmp_path / "c2.svg")
    assert r2.metadata["render"]["depth_sorting"] is None
