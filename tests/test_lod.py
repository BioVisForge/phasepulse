"""Opt-in decimation: fidelity bound, preserved features, raw-sample timing, honest metadata."""

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from phasepulse import InputError, TrajectorySet, animate_phase, plot_phase
from phasepulse.animation import frame_states, plan_frames, render_frames
from phasepulse.geometry import prepare
from phasepulse.render import PhaseScene

SVG = "{http://www.w3.org/2000/svg}"


def smooth_with_gap() -> TrajectorySet:
    t = np.linspace(0.0, 20.0, 5_000)
    v = np.column_stack([np.cos(t) * (1 + 0.02 * t), np.sin(t) * (1 + 0.02 * t)])
    v[2_000:2_010, 0] = np.nan  # gap: two runs
    v[3_000, 1] = 1.9  # single-sample spike (extremum of its run)
    return TrajectorySet.from_arrays(v, time=t, states=["x", "y"])


def seg_dist(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    d = b - a
    n2 = float(d @ d)
    t = 0.0 if n2 == 0 else float(np.clip((p - a) @ d / n2, 0.0, 1.0))
    return float(np.hypot(*(p - a - t * d)))


def independent_max_deviation(
    scene: PhaseScene, raw_rows: list[int], drawn_rows: list[int]
) -> float:
    """Pixel distance of every raw sample to the drawn chord around it (Python, not Rust)."""
    to_px = scene.ax.transData.transform
    pts = to_px(scene.ts.values[:, list(scene.columns)])
    worst = 0.0
    k = 0
    for r in raw_rows:
        while k + 1 < len(drawn_rows) and drawn_rows[k + 1] < r:
            k += 1
        if r in (drawn_rows[k], drawn_rows[min(k + 1, len(drawn_rows) - 1)]):
            continue
        worst = max(worst, seg_dist(pts[r], pts[drawn_rows[k]], pts[drawn_rows[k + 1]]))
    return worst


def drawn_rows_per_run(scene: PhaseScene, j: int = 0) -> list[list[int]]:
    """Rows of the drawn polylines, recovered by matching drawn vertices to input rows."""
    art = scene.artists[j]
    assert art is not None and art.line is not None
    rows = []
    for poly in art.line.get_segments():
        idx = [
            int(np.flatnonzero((scene.ts.values[:, list(scene.columns)] == v).all(axis=1))[0])
            for v in poly
        ]
        rows.append(idx)
    return rows


# ----------------------------------------------------------------------------- off by default


def test_decimation_is_off_by_default_and_metadata_says_none(tmp_path: Path) -> None:
    meta = plot_phase(smooth_with_gap(), output=tmp_path / "o.svg").metadata
    assert meta["transformations"]["decimation"] == "none"


# ----------------------------------------------------------------------------- on: bound and features


def test_rdp_respects_tolerance_measured_independently(tmp_path: Path) -> None:
    ts = smooth_with_gap()
    scene = PhaseScene(ts, prepare(ts, ("x", "y")), decimate="rdp", tolerance_px=0.5)
    info = scene.decimation
    assert info is not None
    assert info["vertices_after"] < info["vertices_before"] == 4_990
    worst = 0.0
    for (a, b), drawn in zip(
        scene.geom.trajectory_segments(0), drawn_rows_per_run(scene), strict=True
    ):
        worst = max(worst, independent_max_deviation(scene, list(range(a, b)), drawn))
    assert worst <= 0.5 + 1e-9
    assert worst == pytest.approx(info["max_deviation_px"], abs=1e-6)


def test_rdp_keeps_endpoints_run_boundaries_order_and_extrema() -> None:
    ts = smooth_with_gap()
    scene = PhaseScene(ts, prepare(ts, ("x", "y")), decimate="rdp", tolerance_px=2.0)
    runs = scene.geom.trajectory_segments(0)
    drawn = drawn_rows_per_run(scene)
    assert len(drawn) == len(runs) == 2
    for (a, b), rows in zip(runs, drawn, strict=True):
        assert rows[0] == a and rows[-1] == b - 1  # run boundaries (and path endpoints)
        assert rows == sorted(rows)  # time order
        block = ts.values[a:b]
        for c in (0, 1):
            assert (
                a + int(np.argmax(block[:, c])) in rows and a + int(np.argmin(block[:, c])) in rows
            )
    assert 3_000 in drawn[1]  # the spike


def test_svg_contains_exactly_the_kept_vertices(tmp_path: Path) -> None:
    out = tmp_path / "d.svg"
    meta = plot_phase(smooth_with_gap(), output=out, decimate="rdp", tolerance_px=0.5).metadata
    group = next(
        g for g in ET.parse(out).getroot().iter(f"{SVG}g") if g.get("id") == "line:trajectory"
    )
    counts = [len(re.findall(r"[ML]\s", p.get("d", ""))) for p in group.iter(f"{SVG}path")]
    assert sum(counts) == meta["transformations"]["decimation"]["vertices_after"]


def test_metadata_records_method_counts_deviation_and_viewport(tmp_path: Path) -> None:
    meta = plot_phase(
        smooth_with_gap(), output=tmp_path / "d.png", decimate="rdp", tolerance_px=0.75, dpi=100
    ).metadata
    dec = meta["transformations"]["decimation"]
    assert dec["method"].startswith("rdp")
    assert dec["tolerance_px"] == 0.75
    assert dec["vertices_before"] == 4_990 and 0 < dec["vertices_after"] < 4_990
    assert 0 <= dec["max_deviation_px"] <= 0.75
    vp = dec["viewport"]
    assert vp["dpi"] == 100 and vp["figsize_in"] == [6.0, 5.0] and len(vp["axes_px"]) == 2
    assert len(vp["xlim"]) == 2 and len(vp["ylim"]) == 2
    assert "not preserved" in dec["topology"]
    assert '"decimation": "none"' not in json.dumps(meta)  # the no-decimation statement is absent


# ----------------------------------------------------------------------------- raw samples drive time


def test_cursor_head_and_frame_times_use_raw_samples(tmp_path: Path) -> None:
    ts = smooth_with_gap()
    geom = prepare(ts, ("x", "y"))
    plan = plan_frames(ts, fps=10.0, n_frames=9)
    raw = PhaseScene(ts, geom, head=True, time_label=True, dpi=40)
    dec = PhaseScene(ts, geom, head=True, time_label=True, dpi=40, decimate="rdp", tolerance_px=1.0)
    for state, _ in zip(
        frame_states(ts, geom, plan),
        render_frames(raw, frame_states(ts, geom, plan), time_unit=None),
        strict=True,
    ):
        dec.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
        raw.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
        a, b = raw.artists[0], dec.artists[0]
        assert a is not None and b is not None
        assert a.head.get_visible() == b.head.get_visible()
        assert a.head.get_xydata().tolist() == b.head.get_xydata().tolist()
        # The drawn path still ends exactly at the cursor sample (window end is forced).
        if state.segments[0] and state.segments[0][-1][1] - state.segments[0][-1][0] > 1:
            last = state.segments[0][-1][1] - 1
            assert b.line.get_segments()[-1][-1].tolist() == ts.values[last].tolist()
    r1 = animate_phase(ts, output=tmp_path / "raw.gif", n_frames=5, dpi=20)
    r2 = animate_phase(ts, output=tmp_path / "dec.gif", n_frames=5, dpi=20, decimate="rdp")
    assert r1.metadata["animation"]["frame_times"] == r2.metadata["animation"]["frame_times"]
    assert r1.metadata["animation"]["cursor"] == r2.metadata["animation"]["cursor"]


def test_partial_frame_paths_stay_within_twice_the_tolerance() -> None:
    ts = smooth_with_gap()
    geom = prepare(ts, ("x", "y"))
    scene = PhaseScene(ts, geom, head=True, dpi=60, decimate="rdp", tolerance_px=0.5)
    for state in frame_states(ts, geom, plan_frames(ts, fps=10.0, n_frames=23)):
        scene.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
        for (a, b), rows in zip(
            [s for s in state.segments[0] if s[1] - s[0] > 1],
            drawn_rows_per_run(scene),
            strict=True,
        ):
            assert rows[0] == a and rows[-1] == b - 1
            assert independent_max_deviation(scene, list(range(a, b)), rows) <= 2 * 0.5 + 1e-9


# ----------------------------------------------------------------------------- topology counterexamples


def self_crossings(points: np.ndarray) -> int:
    """Number of proper crossings between non-adjacent edges of a polyline."""

    def cross(o: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
        return float((a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]))

    n = 0
    for i in range(len(points) - 1):
        for k in range(i + 2, len(points) - 1):
            p, q, r, s = points[i], points[i + 1], points[k], points[k + 1]
            if cross(p, q, r) * cross(p, q, s) < 0 and cross(r, s, p) * cross(r, s, q) < 0:
                n += 1
    return n


def loop_example() -> TrajectorySet:
    """Straight path with one tiny, genuinely self-crossing loop.

    Prolate cycloid x = 1 + c*theta - r*sin(theta), y = r*(1 - cos(theta)) with r > c, over
    theta in [-pi, pi]: it crosses itself where r*sin(theta0) = c*theta0 (one loop around
    theta = 0). The loop is ~0.3 px across at the ~100-200 px per unit of the test axes.
    """
    theta = np.linspace(-np.pi, np.pi, 41)
    c, r = 0.0004, 0.0015
    loop_x, loop_y = 1 + c * theta - r * np.sin(theta), r * (1 - np.cos(theta))
    x = np.r_[
        np.linspace(0, loop_x[0], 50, endpoint=False),
        loop_x,
        np.linspace(loop_x[-1], 2, 50)[1:],
        2.0,
    ]
    y = np.r_[np.full(50, 2 * r), loop_y, np.full(49, 2 * r), 1.0]  # last sample sets the y range
    return TrajectorySet.from_arrays(
        np.column_stack([x, y]), time=np.arange(len(x), dtype=float), states=["x", "y"]
    )


def test_counterexample_rdp_can_remove_a_small_loop() -> None:
    ts = loop_example()
    geom = prepare(ts, ("x", "y"))
    raw = PhaseScene(ts, geom, dpi=100, figsize=(4, 3))
    dec = PhaseScene(ts, geom, dpi=100, figsize=(4, 3), decimate="rdp", tolerance_px=0.5)
    raw_px = raw.ax.transData.transform(ts.values)
    (rows,) = drawn_rows_per_run(dec)
    assert self_crossings(raw_px) >= 1  # the data really loop and cross themselves
    assert self_crossings(raw_px[rows]) == 0  # the simplified path does not: topology changed
    assert dec.decimation is not None and "not preserved" in dec.decimation["topology"]


def test_counterexample_rdp_can_remove_a_crossing() -> None:
    # Outbound leg with a 0.4 px dip crosses the return leg 0.3 px below the baseline; at a 0.5 px
    # tolerance the dip is simplified away and so is the crossing.
    s = 100.0  # data units are scaled below so 1 unit ~ 1 px on a 4 in x 3 in, 100 dpi axes
    out_x = np.linspace(0, 200, 201) / s
    out_y = np.zeros(201)
    out_y[90:111] = -0.4 * np.sin(np.linspace(0, np.pi, 21)) / s
    back_x = np.linspace(200, 0, 201) / s
    back_y = np.full(201, -0.3) / s
    v = np.column_stack([np.r_[out_x, back_x], np.r_[out_y, back_y]])
    v = np.r_[v, [[0.0, 3.0]]]  # widen the y range so the scale is ~1 px per 0.01 unit
    ts = TrajectorySet.from_arrays(v, time=np.arange(len(v), dtype=float), states=["x", "y"])
    geom = prepare(ts, ("x", "y"))
    raw = PhaseScene(ts, geom, dpi=100, figsize=(4, 3))
    dec = PhaseScene(ts, geom, dpi=100, figsize=(4, 3), decimate="rdp", tolerance_px=0.5)
    raw_px = raw.ax.transData.transform(ts.values)
    (rows,) = drawn_rows_per_run(dec)
    assert self_crossings(raw_px) >= 1
    assert self_crossings(raw_px[rows]) < self_crossings(raw_px)


# ----------------------------------------------------------------------------- errors


def test_decimation_errors(tmp_path: Path) -> None:
    ts = smooth_with_gap()
    with pytest.raises(InputError, match="unknown decimation method 'fast'"):
        plot_phase(ts, output=tmp_path / "a.svg", decimate="fast")
    with pytest.raises(InputError, match="tolerance_px must be a finite number > 0"):
        plot_phase(ts, output=tmp_path / "a.svg", decimate="rdp", tolerance_px=0.0)
    ts3 = TrajectorySet.from_arrays(
        np.column_stack([ts.values, ts.values[:, 0]]), time=ts.time, states=["x", "y", "z"]
    )
    with pytest.raises(InputError, match="2D"):
        plot_phase(ts3, axes=("x", "y", "z"), output=tmp_path / "a.svg", decimate="rdp")
