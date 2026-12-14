import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from PIL import Image

from phasepulse import (
    AnimationResult,
    EncoderNotFoundError,
    InputError,
    TrajectorySet,
    animate_phase,
    read_csv,
)
from phasepulse.animation import frame_states, plan_frames, render_frames
from phasepulse.geometry import prepare
from phasepulse.render import PhaseScene, render_static
from phasepulse.timeline import sample_cursor

# ----------------------------------------------------------------------------- helpers


def ragged() -> TrajectorySet:
    """a: t 0..4 (5 samples, x NaN at t=2); b starts late (t 3..6); c ends early (t 1..2)."""
    a = np.array([[0, 0], [1, 1], [np.nan, 2], [3, 3], [4, 2]], dtype=float)
    b = np.array([[5, 0], [6, 1], [7, 0], [8, 1]], dtype=float)
    c = np.array([[0, 5], [1, 6]], dtype=float)
    return TrajectorySet.from_trajectories(
        [("a", [0.0, 1.0, 2.0, 3.0, 4.0], a), ("b", [3.0, 4.0, 5.0, 6.0], b), ("c", [1.0, 2.0], c)],
        states=["x", "y"],
        time_unit="s",
    )


def naive_drawn_rows(
    ts: TrajectorySet, cols: list[int], j: int, cursor: int, lo_local: int = 0
) -> list[list[int]]:
    """Oracle: maximal runs of finite rows with lo <= local index <= cursor (>= 2 rows: polylines)."""
    rows = range(ts.trajectory_slice(j).start, ts.trajectory_slice(j).stop)
    runs: list[list[int]] = []
    run: list[int] = []
    for k, r in enumerate(rows):
        ok = lo_local <= k <= cursor and bool(np.isfinite(ts.values[r, cols]).all())
        if ok:
            run.append(r)
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    return [r for r in runs if len(r) > 1]


def drawn_polylines(scene: PhaseScene, j: int) -> list[np.ndarray]:
    art = scene.artists[j]
    if art is None or art.line is None:
        return []
    if scene.three_d:
        return [np.asarray(s) for s in art.line._segments3d]
    return [np.asarray(s) for s in art.line.get_segments()]


def rgba(fig) -> np.ndarray:  # type: ignore[no-untyped-def]
    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    return np.asarray(canvas.buffer_rgba()).copy()


def assert_same_plotting_area(static, animated) -> None:  # type: ignore[no-untyped-def]
    s_px, a_px = rgba(static), rgba(animated)
    s_box = static.axes[0].get_window_extent(static.canvas.get_renderer())
    a_box = animated.axes[0].get_window_extent(animated.canvas.get_renderer())
    assert s_box.bounds == a_box.bounds
    h = s_px.shape[0]
    rows, cols = slice(int(h - s_box.y1), int(h - s_box.y0)), slice(int(s_box.x0), int(s_box.x1))
    np.testing.assert_array_equal(s_px[rows, cols], a_px[rows, cols])


# ----------------------------------------------------------------------------- frame -> time


def test_frames_span_one_shared_time_range() -> None:
    plan = plan_frames(ragged(), fps=10.0, n_frames=7)
    assert plan.times.tolist() == pytest.approx(np.linspace(0.0, 6.0, 7).tolist())
    assert plan.times[0] == 0.0 and plan.times[-1] == 6.0  # exact endpoints
    assert (plan.n_frames, plan.fps, plan.duration_s) == (7, 10.0, 0.7)


def test_n_frames_from_duration_and_default() -> None:
    assert plan_frames(ragged(), fps=12.0, duration=2.5).n_frames == 30
    default = plan_frames(ragged(), fps=20.0)
    assert default.n_frames == 100 and default.n_frames_source == "default duration 5 s"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"fps": 10.0, "duration": 1.0, "n_frames": 5}, "either duration or n_frames"),
        ({"fps": 0.0}, "fps must be a finite number > 0"),
        ({"fps": float("nan")}, "fps must be a finite number > 0"),
        ({"fps": 10.0, "n_frames": 1}, "n_frames must be an integer >= 2"),
        ({"fps": 10.0, "duration": -1.0}, "duration must be a finite number > 0"),
    ],
)
def test_plan_option_errors(kwargs: dict[str, float], message: str) -> None:
    with pytest.raises(InputError, match=message):
        plan_frames(ragged(), **kwargs)  # type: ignore[arg-type]


def test_single_time_point_cannot_be_animated() -> None:
    ts = TrajectorySet.from_arrays(np.zeros((1, 2)), time=[3.0], states=["x", "y"])
    with pytest.raises(InputError, match="all samples share one time"):
        plan_frames(ts, fps=10.0)


# ----------------------------------------------------------------------------- per-frame state


def zigzag() -> TrajectorySet:
    """Sharp corners and single-sample spikes, irregular time, a 2-sample gap."""
    t = np.cumsum(np.r_[0.0, np.random.default_rng(3).uniform(0.01, 0.3, 149)])
    y = np.where(np.arange(150) % 2 == 0, -1.0, 1.0)
    y[[20, 90]] = [25.0, -25.0]
    y[60:62] = np.nan
    return TrajectorySet.from_arrays(
        np.column_stack([np.arange(150.0), y]), time=t, states=["x", "y"]
    )


@pytest.mark.parametrize("fixture", ["orbit", "gaps", "ragged", "zigzag"])
def test_each_frame_matches_the_rust_cursor_and_draws_exactly_up_to_it(
    fixture: str, orbit_csv: Path, gaps_csv: Path
) -> None:
    ts = {"orbit": lambda: read_csv(orbit_csv, trajectory="trajectory"),
          "gaps": lambda: read_csv(gaps_csv, trajectory="trajectory"),
          "ragged": ragged, "zigzag": zigzag}[fixture]()  # fmt: skip
    geom = prepare(ts, ("x", "y"))
    plan = plan_frames(ts, fps=10.0, n_frames=37)
    scene = PhaseScene(ts, geom, head=True)
    for state in frame_states(ts, geom, plan):
        independent = sample_cursor(ts, [state.time])[0]  # separate Rust call per frame time
        np.testing.assert_array_equal(state.cursor, independent)
        scene.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
        for j in range(ts.n_trajectories):
            want = naive_drawn_rows(ts, list(geom.columns), j, int(state.cursor[j]))
            got = drawn_polylines(scene, j)
            assert len(got) == len(want), (state.index, j)
            for poly, rows in zip(got, want, strict=True):
                np.testing.assert_array_equal(poly, ts.values[rows][:, list(geom.columns)])


def test_before_first_sample_nothing_is_drawn() -> None:
    ts = ragged()
    geom = prepare(ts, ("x", "y"))
    scene = PhaseScene(ts, geom, head=True)
    (state,) = list(frame_states(ts, geom, plan_frames(ts, fps=1.0, n_frames=2)))[:1]
    assert state.time == 0.0 and state.cursor[1] == -1
    scene.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
    b = scene.artists[1]
    assert b is not None
    assert drawn_polylines(scene, 1) == []
    assert not b.start.get_visible() and not b.end.get_visible() and not b.head.get_visible()


def test_cursor_on_gap_hides_head_and_line_stops_at_gap() -> None:
    ts = ragged()
    geom = prepare(ts, ("x", "y"))
    scene = PhaseScene(ts, geom, head=True)
    # t = 2.5: trajectory a's cursor is sample 2 (t=2), whose x is NaN.
    plan = plan_frames(ts, fps=1.0, n_frames=13)  # times 0, 0.5, ..., 6
    state = next(s for s in frame_states(ts, geom, plan) if s.time == 2.5)
    assert state.cursor[0] == 2
    scene.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
    a = scene.artists[0]
    assert a is not None and not a.head.get_visible()
    (poly,) = drawn_polylines(scene, 0)
    np.testing.assert_array_equal(poly, ts.values[0:2])


def test_running_trajectory_head_sits_on_cursor_sample() -> None:
    ts = ragged()
    geom = prepare(ts, ("x", "y"))
    scene = PhaseScene(ts, geom, head=True)
    state = next(
        s for s in frame_states(ts, geom, plan_frames(ts, fps=1.0, n_frames=13)) if s.time == 3.5
    )
    scene.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
    a = scene.artists[0]
    assert a is not None and a.head.get_visible() and not a.end.get_visible()
    assert (a.head.get_xdata()[0], a.head.get_ydata()[0]) == (3.0, 3.0)  # sample t=3, not t=3.5


def test_after_end_trajectory_is_frozen_and_marked_ended() -> None:
    ts = ragged()
    geom = prepare(ts, ("x", "y"))
    scene = PhaseScene(ts, geom, head=True)
    state = next(
        s for s in frame_states(ts, geom, plan_frames(ts, fps=1.0, n_frames=13)) if s.time == 4.5
    )
    assert state.ended.tolist() == [True, False, True]  # a ended at 4, c at 2; b runs to 6
    scene.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
    c = scene.artists[2]
    assert c is not None and c.end.get_visible() and not c.head.get_visible()
    (poly,) = drawn_polylines(scene, 2)
    np.testing.assert_array_equal(poly, ts.values[9:11])  # complete, frozen


def test_trail_keeps_only_recent_samples() -> None:
    ts = TrajectorySet.from_arrays(
        np.column_stack([np.arange(11.0), np.zeros(11)]), time=np.arange(11.0), states=["x", "y"]
    )
    geom = prepare(ts, ("x", "y"))
    scene = PhaseScene(ts, geom, head=True)
    plan = plan_frames(ts, fps=1.0, n_frames=11)
    state = list(frame_states(ts, geom, plan, trail=3.0))[7]  # t = 7: keep 4 < t <= 7
    scene.show_window(segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended)
    (poly,) = drawn_polylines(scene, 0)
    assert poly[:, 0].tolist() == [5.0, 6.0, 7.0]


@pytest.mark.parametrize("bad", [0.0, -1.0, float("inf")])
def test_trail_must_be_positive_finite(bad: float) -> None:
    ts = ragged()
    with pytest.raises(InputError, match="trail must be a finite physical-time span > 0"):
        list(
            frame_states(
                ts, prepare(ts, ("x", "y")), plan_frames(ts, fps=1.0, n_frames=3), trail=bad
            )
        )


# ----------------------------------------------------------------------------- final frame == static


@pytest.mark.parametrize("axes", [("x", "y"), ("x", "y", "z")])
def test_final_frame_equals_static_plot(orbit_csv: Path, axes: tuple[str, ...]) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    geom = prepare(ts, axes)
    static = render_static(ts, geom, figsize=(6, 5), dpi=80)
    scene = PhaseScene(ts, geom, head=True, figsize=(6, 5), dpi=80)
    last = list(frame_states(ts, geom, plan_frames(ts, fps=10.0, n_frames=9)))[-1]
    assert last.ended.all()
    scene.show_window(segments=last.segments, lo=last.lo, hi=last.hi, ended=last.ended)
    # Geometry: identical polylines, markers, limits, labels.
    for j in range(ts.n_trajectories):
        s_art = PhaseScene(ts, geom).artists[j]
        a_art = scene.artists[j]
        assert s_art is not None and a_art is not None
        for want, got in zip(
            drawn_polylines(PhaseScene(ts, geom), j), drawn_polylines(scene, j), strict=True
        ):
            np.testing.assert_array_equal(want, got)
        assert (
            a_art.end.get_visible() and a_art.start.get_visible() and not a_art.head.get_visible()
        )
    s_ax, a_ax = static.axes[0], scene.figure.axes[0]
    assert s_ax.get_xlim() == a_ax.get_xlim() and s_ax.get_ylim() == a_ax.get_ylim()
    # Pixels of the plotting area (the legend differs only by its extra 'current sample' entry).
    s_px, a_px = rgba(static), rgba(scene.figure)
    renderer = static.canvas.get_renderer()  # type: ignore[attr-defined]
    box = s_ax.get_window_extent(renderer)
    assert box.bounds == pytest.approx(
        a_ax.get_window_extent(scene.figure.canvas.get_renderer()).bounds
    )  # type: ignore[attr-defined]
    h = s_px.shape[0]
    rows = slice(int(h - box.y1), int(h - box.y0))
    cols = slice(int(box.x0), int(box.x1))
    np.testing.assert_array_equal(s_px[rows, cols], a_px[rows, cols])


# ----------------------------------------------------------------------------- determinism / fixed axes


def test_same_input_same_frames(orbit_csv: Path) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    geom = prepare(ts, ("x", "y"))
    plan = plan_frames(ts, fps=10.0, n_frames=6)
    runs = []
    for _ in range(2):
        scene = PhaseScene(ts, geom, head=True, time_label=True, dpi=60)
        runs.append(
            [f.copy() for f in render_frames(scene, frame_states(ts, geom, plan), time_unit=None)]
        )
    assert len(runs[0]) == 6
    for a, b in zip(*runs, strict=True):
        np.testing.assert_array_equal(a, b)


def test_axes_fixed_across_frames(orbit_csv: Path) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    geom = prepare(ts, ("x", "y"))
    scene = PhaseScene(ts, geom, head=True, time_label=True, dpi=60)
    positions, limits = [], []
    for _ in render_frames(
        scene, frame_states(ts, geom, plan_frames(ts, fps=10.0, n_frames=5)), time_unit="s"
    ):
        ax = scene.figure.axes[0]
        positions.append(ax.get_position().bounds)
        limits.append((ax.get_xlim(), ax.get_ylim()))
    assert len(set(positions)) == 1 and len(set(limits)) == 1


def test_render_frames_is_lazy(orbit_csv: Path) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    geom = prepare(ts, ("x", "y"))
    gen = render_frames(
        PhaseScene(ts, geom, head=True, dpi=40),
        frame_states(ts, geom, plan_frames(ts, fps=10.0, n_frames=50)),
        time_unit=None,
    )
    first = next(gen)  # one frame rendered, not fifty
    assert first.ndim == 3 and first.shape[2] == 4


def test_time_label_shows_physical_time_and_unit(orbit_csv: Path) -> None:
    ts = ragged()
    geom = prepare(ts, ("x", "y"))
    scene = PhaseScene(ts, geom, head=True, time_label=True, dpi=40)
    labels = []
    for _ in render_frames(
        scene, frame_states(ts, geom, plan_frames(ts, fps=1.0, n_frames=3)), time_unit="s"
    ):
        labels.append(scene.ax.get_title())
    assert labels == ["t = 0 s", "t = 3 s", "t = 6 s"]
    assert not [t for t in scene.figure.texts if t.get_text()]  # no separate figure-level label


# ----------------------------------------------------------------------------- end to end: GIF / MP4


def test_gif_frames_timing_and_metadata(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "orbit.gif"
    result = animate_phase(
        orbit_csv, trajectory="trajectory", output=out, fps=10.0, n_frames=12, dpi=40
    )
    assert isinstance(result, AnimationResult)
    with Image.open(out) as im:
        assert im.n_frames == 12
        assert im.size == (240, 200)
        assert im.info["duration"] == 100
        assert im.info.get("loop") == 0
    meta = json.loads((tmp_path / "orbit.gif.metadata.json").read_text())
    assert meta == result.metadata
    anim = meta["animation"]
    assert (anim["fps"], anim["n_frames"], anim["duration_s"]) == (10.0, 12, 1.2)
    assert anim["frame_times"] == pytest.approx(np.linspace(0.0, 14.0, 12).tolist())
    assert anim["time_range"] == [0.0, 14.0]
    assert [anim["cursor"][k]["frame"] for k in ("first", "middle", "last")] == [0, 6, 11]
    ts = read_csv(orbit_csv, trajectory="trajectory")
    for key in ("first", "middle", "last"):
        entry = anim["cursor"][key]
        want = sample_cursor(ts, [entry["time"]])[0]
        assert entry["cursor"] == {"orbit": int(want[0]), "spiral": int(want[1])}
    assert anim["cursor"]["last"]["cursor"] == {"orbit": 120, "spiral": 92}
    assert anim["encoder"]["format"] == "gif"
    assert anim["encoder"]["frame_delays_ms"] == [100] and anim["encoder"]["frames_in_file"] == 12
    # Everything the static plot records is present too.
    for key in (
        "input",
        "axes",
        "units",
        "time_unit",
        "gap_policy",
        "transformations",
        "trajectories",
        "bounds",
        "render",
    ):
        assert key in meta
    assert meta["render"]["path_simplify"] is False
    assert meta["trajectories"][1]["end_marker"]["sample"] == 92


def test_gif_bytes_deterministic(orbit_csv: Path, tmp_path: Path) -> None:
    a, b = tmp_path / "a.gif", tmp_path / "b.gif"
    for out in (a, b):
        animate_phase(orbit_csv, trajectory="trajectory", output=out, fps=10.0, n_frames=5, dpi=40)
    assert a.read_bytes() == b.read_bytes()


def test_gif_frame_delay_is_rounded_to_centiseconds_and_recorded(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Pillow fallback: one fixed delay, rounded to the GIF's 10 ms resolution.
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)
    r = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "o.gif", fps=30.0, n_frames=3, dpi=30
    )
    enc = r.metadata["animation"]["encoder"]
    assert enc["frame_delays_ms"] == [30]
    assert enc["effective_fps"] == pytest.approx(1000 / 30)


def test_mp4_without_ffmpeg_fails_clearly_and_writes_nothing(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)
    out = tmp_path / "o.mp4"
    with pytest.raises(EncoderNotFoundError, match=r"ffmpeg.*not found.*\.gif.*no fallback"):
        animate_phase(orbit_csv, trajectory="trajectory", output=out, n_frames=3)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="ffmpeg not installed"
)
def test_mp4_frames_fps_size(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "o.mp4"
    result = animate_phase(
        orbit_csv, trajectory="trajectory", output=out, fps=12.0, n_frames=10, dpi=41
    )
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
         "stream=nb_read_frames,r_frame_rate,width,height,codec_name,pix_fmt", "-of", "json", str(out)],
        capture_output=True, text=True, check=True,
    ).stdout)["streams"][0]  # fmt: skip
    assert int(probe["nb_read_frames"]) == 10
    assert probe["r_frame_rate"] == "12/1"
    assert (probe["width"], probe["height"]) == (246, 206)  # 246x205 padded to even height
    assert (probe["codec_name"], probe["pix_fmt"]) == ("h264", "yuv420p")
    enc = result.metadata["animation"]["encoder"]
    assert enc["format"] == "mp4" and enc["codec"] == "libx264" and enc["padded_size"] == [246, 206]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_mp4_bytes_deterministic(orbit_csv: Path, tmp_path: Path) -> None:
    a, b = tmp_path / "a.mp4", tmp_path / "b.mp4"
    for out in (a, b):
        animate_phase(orbit_csv, trajectory="trajectory", output=out, n_frames=6, dpi=40)
    assert a.read_bytes() == b.read_bytes()


def test_unsupported_animation_format(orbit_csv: Path, tmp_path: Path) -> None:
    with pytest.raises(InputError, match=r"unsupported animation format '\.svg'.*\.gif, \.mp4"):
        animate_phase(orbit_csv, trajectory="trajectory", output=tmp_path / "o.svg")


def test_3d_animation_gif(orbit_csv: Path, tmp_path: Path) -> None:
    result = animate_phase(
        orbit_csv,
        axes=("x", "y", "z"),
        trajectory="trajectory",
        output=tmp_path / "o3.gif",
        n_frames=4,
        dpi=40,
    )
    assert result.metadata["render"]["depth_sorting"] == "per-trajectory (approximate)"
    with Image.open(tmp_path / "o3.gif") as im:
        assert im.n_frames == 4


def test_final_frame_equals_static_plot_without_markers(orbit_csv: Path) -> None:
    # The head legend entry must never change the legend's width, or the axes would shrink.
    ts = read_csv(orbit_csv, trajectory="trajectory")
    geom = prepare(ts, ("x", "y"))
    static = render_static(ts, geom, show_markers=False, figsize=(6, 5), dpi=80)
    scene = PhaseScene(ts, geom, head=True, show_markers=False, figsize=(6, 5), dpi=80)
    last = list(frame_states(ts, geom, plan_frames(ts, fps=10.0, n_frames=4)))[-1]
    scene.show_window(
        segments=last.segments, lo=last.lo, hi=last.hi, ended=last.ended, time_text="t = 14"
    )
    assert_same_plotting_area(static, scene.figure)


def test_ended_trajectory_with_trail_stays_frozen() -> None:
    # 'short' ends at t=4; with trail 2 it must keep showing 2 < t <= 4 for every later frame,
    # not keep sliding its window (which would make an ended trajectory shrink and vanish).
    short = np.column_stack([np.arange(5.0), np.zeros(5)])
    long = np.column_stack([np.arange(11.0), np.ones(11)])
    ts = TrajectorySet.from_trajectories(
        [("short", np.arange(5.0), short), ("long", np.arange(11.0), long)], states=["x", "y"]
    )
    geom = prepare(ts, ("x", "y"))
    states = list(frame_states(ts, geom, plan_frames(ts, fps=1.0, n_frames=11), trail=2.0))
    at_end = states[4]
    assert at_end.segments[0] == [(3, 5)]
    for later in states[5:]:
        assert later.ended[0]
        assert later.segments[0] == at_end.segments[0]
        assert later.lo[0] == at_end.lo[0] and later.hi[0] == at_end.hi[0]
    assert states[10].segments[1] == [(14, 16)]  # the running trajectory still slides: 8 < t <= 10


# ----------------------------------------------------------------------------- GIF frame cap (300)


def test_gif_exactly_300_frames_is_allowed_and_cap_recorded(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)  # Pillow fallback
    result = animate_phase(
        orbit_csv,
        trajectory="trajectory",
        output=tmp_path / "cap.gif",
        n_frames=300,
        dpi=12,
        time_label=True,
    )
    with Image.open(tmp_path / "cap.gif") as im:
        assert im.n_frames == 300
    enc = result.metadata["animation"]["encoder"]
    assert enc["max_frames"] == 300
    assert enc["frames_in_file"] == 300


@pytest.mark.parametrize(
    "frames_kwargs",
    [
        {"n_frames": 301},
        {"fps": 20.0, "duration": 15.05},
        {"fps": 61.0},
    ],  # 301, 301, default 5 s -> 305
)
def test_gif_over_300_frames_is_rejected_before_rendering(
    orbit_csv: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    frames_kwargs: dict[str, float],
) -> None:
    def no_work(*args: object, **kwargs: object) -> None:
        raise AssertionError("data was read or rendering started before the frame cap was checked")

    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)  # Pillow fallback
    monkeypatch.setattr("phasepulse.animation._load", no_work)
    monkeypatch.setattr("phasepulse.animation.PhaseScene", no_work)
    with pytest.raises(
        InputError,
        match=r"GIF output is limited to 300 frames \(requested 30[15], from [a-z_ 5]+\).*\.mp4",
    ):
        animate_phase(
            orbit_csv, trajectory="trajectory", output=tmp_path / "big.gif", **frames_kwargs
        )  # type: ignore[arg-type]
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_mp4_is_not_capped(orbit_csv: Path, tmp_path: Path) -> None:
    result = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "long.mp4", n_frames=301, dpi=12
    )
    assert result.metadata["animation"]["n_frames"] == 301
    assert "max_frames" not in result.metadata["animation"]["encoder"]


def test_gif_reproducibility_is_qualified_by_pillow_version(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import PIL

    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)  # Pillow fallback
    enc = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "r.gif", n_frames=2, dpi=20
    ).metadata["animation"]["encoder"]
    assert enc["library"] == f"Pillow {PIL.__version__}"
    assert "same Pillow version" in enc["reproducible"]


def test_animation_default_dpi_is_120_like_the_siblings(orbit_csv: Path, tmp_path: Path) -> None:
    result = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "d.gif", n_frames=2
    )
    assert result.metadata["render"]["dpi"] == 120
    with Image.open(tmp_path / "d.gif") as im:
        assert im.size == (720, 600)  # 6 x 5 in at 120 dpi


@pytest.mark.parametrize("title", [None, "Orbit"])
@pytest.mark.parametrize("axes", [("x", "y"), ("x", "y", "z")])
def test_time_label_in_title_keeps_axes_identical_to_static(
    orbit_csv: Path, title: str | None, axes: tuple[str, ...]
) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    geom = prepare(ts, axes)
    # The static plot rendered with the animation's frozen layout (title line reserved).
    static = render_static(ts, geom, title=title, figsize=(6, 5), dpi=60, reserve_title_line=True)
    scene = PhaseScene(ts, geom, head=True, time_label=True, title=title, figsize=(6, 5), dpi=60)
    positions = set()
    titles = []
    for _ in render_frames(
        scene, frame_states(ts, geom, plan_frames(ts, fps=10.0, n_frames=5)), time_unit="s"
    ):
        positions.add(scene.ax.get_position().bounds)
        titles.append(scene.ax.get_title())
    assert positions == {static.axes[0].get_position().bounds}  # every frame == static layout
    prefix = "Orbit — " if title else ""
    assert titles[0] == f"{prefix}t = 0 s" and titles[-1] == f"{prefix}t = 14 s"
    assert static.axes[0].get_title() == (title or "")
    assert_same_plotting_area(static, scene.figure)  # final frame vs static, pixel for pixel


def test_static_plot_without_title_reserves_no_title_band(orbit_csv: Path) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    geom = prepare(ts, ("x", "y"))
    plain = render_static(ts, geom, figsize=(6, 5), dpi=60).axes[0].get_position()
    animated = PhaseScene(ts, geom, time_label=True, figsize=(6, 5), dpi=60).ax.get_position()
    assert plain.height > animated.height  # the band exists only where a time label needs it
    assert plain.y0 == pytest.approx(animated.y0)
    titled = render_static(ts, geom, title="T", figsize=(6, 5), dpi=60).axes[0].get_position()
    assert titled.height == pytest.approx(animated.height, abs=0.01)  # a real title takes the line
