import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection

from phasepulse import InputError, PhasePulseWarning, TrajectorySet, read_csv
from phasepulse.geometry import prepare
from phasepulse.render import axis_label, render_static


def lines(fig) -> list[LineCollection]:  # type: ignore[no-untyped-def]
    return [c for c in fig.axes[0].collections if isinstance(c, LineCollection)]


def test_axis_labels_with_and_without_units() -> None:
    assert axis_label("x", "mM") == "x [mM]"
    assert axis_label("y", None) == "y"


def test_gap_not_bridged_in_drawn_paths(gaps_csv) -> None:  # type: ignore[no-untyped-def]
    ts = read_csv(gaps_csv, trajectory="trajectory")
    fig = render_static(ts, prepare(ts, ("x", "y")))
    (collection,) = lines(fig)
    segments = collection.get_segments()
    assert [len(s) for s in segments] == [8, 10]
    # The drawn polylines are exactly rows 0-7 and 11-20 of the input, in order.
    np.testing.assert_array_equal(segments[0], ts.values[0:8])
    np.testing.assert_array_equal(segments[1], ts.values[11:21])


def test_axis_limits_cover_all_data(orbit_csv) -> None:  # type: ignore[no-untyped-def]
    ts = read_csv(orbit_csv, trajectory="trajectory")
    fig = render_static(ts, prepare(ts, ("x", "z")))
    ax = fig.axes[0]
    lo, hi = ax.get_xlim()
    assert lo < np.nanmin(ts.values[:, 0]) and hi > np.nanmax(ts.values[:, 0])
    lo, hi = ax.get_ylim()
    assert lo < np.nanmin(ts.values[:, 2]) and hi > np.nanmax(ts.values[:, 2])
    assert ax.get_xlabel() == "x" and ax.get_ylabel() == "z"


def test_one_line_collection_per_trajectory_with_distinct_colors(orbit_csv) -> None:  # type: ignore[no-untyped-def]
    ts = read_csv(orbit_csv, trajectory="trajectory")
    fig = render_static(ts, prepare(ts, ("x", "y")))
    cols = lines(fig)
    assert [c.get_label() for c in cols] == ["orbit", "spiral"]
    assert not np.allclose(cols[0].get_color(), cols[1].get_color())
    legend_texts = [t.get_text() for t in fig.axes[0].get_legend().get_texts()]
    assert legend_texts[:2] == ["orbit", "spiral"]
    assert "start (first finite sample)" in legend_texts


def test_start_and_end_markers_sit_on_first_and_last_finite_sample() -> None:
    ts = TrajectorySet(
        time=np.arange(5.0),
        values=np.array([[np.nan, 0], [1, 1], [2, 4], [3, 9], [np.nan, 0]]),
        offsets=np.array([0, 5]),
        ids=("a",),
        states=("x", "y"),
    )
    fig = render_static(ts, prepare(ts, ("x", "y")))
    ax = fig.axes[0]
    start = next(ln for ln in ax.lines if ln.get_gid() == "start:a")
    end = next(ln for ln in ax.lines if ln.get_gid() == "end:a")
    assert (start.get_xdata()[0], start.get_ydata()[0]) == (1, 1)
    assert (end.get_xdata()[0], end.get_ydata()[0]) == (3, 9)


def test_isolated_points_are_drawn_as_markers() -> None:
    ts = TrajectorySet(
        time=np.arange(5.0),
        values=np.array([[0, 0], [1, 1], [np.nan, 0], [7, 7], [np.nan, 0]]),
        offsets=np.array([0, 5]),
        ids=("a",),
        states=("x", "y"),
    )
    fig = render_static(ts, prepare(ts, ("x", "y")), show_markers=False)
    ax = fig.axes[0]
    (iso,) = [ln for ln in ax.lines if ln.get_gid() == "isolated:a"]
    assert (list(iso.get_xdata()), list(iso.get_ydata())) == ([7], [7])
    assert [len(s) for s in lines(fig)[0].get_segments()] == [2]


def test_all_nan_trajectory_warns_and_continues() -> None:
    ts = TrajectorySet(
        time=np.array([0.0, 1.0, 0.0, 1.0]),
        values=np.array([[np.nan, 0], [np.nan, 1], [0, 0], [1, 1]]),
        offsets=np.array([0, 2, 4]),
        ids=("empty", "ok"),
        states=("x", "y"),
    )
    with pytest.warns(
        PhasePulseWarning, match="trajectory 'empty' has no sample with finite x and y"
    ):
        fig = render_static(ts, prepare(ts, ("x", "y")))
    assert [c.get_label() for c in lines(fig)] == ["ok"]


def test_nothing_drawable_is_an_error() -> None:
    ts = TrajectorySet(
        time=np.array([0.0, 1.0]),
        values=np.array([[np.nan, 0], [np.nan, 1]]),
        offsets=np.array([0, 2]),
        ids=("a",),
        states=("x", "y"),
    )
    with (
        pytest.raises(InputError, match="no sample has finite x and y"),
        pytest.warns(PhasePulseWarning),
    ):
        render_static(ts, prepare(ts, ("x", "y")))


@pytest.mark.parametrize("value", [0.0, 3.0, -1e-9])
def test_constant_state_plots(value: float) -> None:
    ts = TrajectorySet.from_arrays(
        np.column_stack([np.full(4, value), np.arange(4.0)]), time=np.arange(4.0), states=["x", "y"]
    )
    fig = render_static(ts, prepare(ts, ("x", "y")))
    lo, hi = fig.axes[0].get_xlim()
    assert lo < value < hi


def test_equal_aspect_and_title() -> None:
    ts = TrajectorySet.from_arrays(np.eye(2), time=[0, 1], states=["x", "y"])
    fig = render_static(ts, prepare(ts, ("x", "y")), equal_aspect=True, title="Orbit")
    assert fig.axes[0].get_aspect() == 1.0
    assert fig.axes[0].get_title() == "Orbit"


def test_three_axes_not_yet_supported() -> None:
    ts = TrajectorySet.from_arrays(np.zeros((2, 3)), time=[0, 1], states=["x", "y", "z"])
    with pytest.raises(InputError, match="3D"):
        render_static(ts, prepare(ts, ("x", "y", "z")))


def test_legend_does_not_cover_data_area(gaps_csv) -> None:  # type: ignore[no-untyped-def]
    # A legend marker inside the axes can be mistaken for a data point.
    ts = read_csv(gaps_csv, trajectory="trajectory")
    fig = render_static(ts, prepare(ts, ("x", "y")))
    renderer = FigureCanvasAgg(fig).get_renderer()
    fig.draw(renderer)
    legend_box = fig.axes[0].get_legend().get_window_extent(renderer)
    axes_box = fig.axes[0].get_window_extent(renderer)
    assert not legend_box.overlaps(axes_box)


def test_all_text_keeps_a_margin_from_the_figure_edge(gaps_csv) -> None:  # type: ignore[no-untyped-def]
    # Text drawn within a few pixels of the edge gets clipped by some SVG renderers.
    ts = read_csv(gaps_csv, trajectory="trajectory")
    dpi = 120
    fig = render_static(ts, prepare(ts, ("x", "y")), title="t", dpi=dpi)
    renderer = FigureCanvasAgg(fig).get_renderer()
    fig.draw(renderer)
    ax = fig.axes[0]
    texts = [ax.xaxis.label, ax.yaxis.label, ax.title, *ax.get_legend().get_texts()]
    margin = 0.06 * dpi
    width, height = fig.bbox.width, fig.bbox.height
    for text in texts:
        box = text.get_window_extent(renderer)
        assert box.x0 >= margin and box.y0 >= margin, text.get_text()
        assert box.x1 <= width - margin and box.y1 <= height - margin, text.get_text()
