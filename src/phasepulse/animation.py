"""Growing-trajectory animations with a physical-time cursor.

Frame ``k`` of ``n`` shows physical time ``t_k = t_min + k (t_max - t_min) / (n - 1)``, where
``[t_min, t_max]`` is the time range shared by **all** trajectories (never rescaled per
trajectory). In each frame a trajectory shows its samples up to and including its cursor sample
(the last sample with ``t <= t_k``); nothing is interpolated to ``t_k``. Before its first sample a
trajectory is not drawn; after its last sample it is frozen and marked as ended.
"""

from __future__ import annotations

import math
import os
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from numpy.typing import NDArray

from . import _core
from .api import DataSource, _load, render_info
from .encode import (
    ANIMATION_FORMATS,
    GIF_MAX_FRAMES,
    FfmpegGifSink,
    FrameSink,
    GifSink,
    Mp4Sink,
    ffmpeg_available,
    fixed_palette,
    require_ffmpeg,
)
from .errors import InputError
from .geometry import Axis, PreparedGeometry, prepare
from .metadata import build_metadata, sidecar_path, summary, write_metadata
from .model import TrajectorySet
from .output import OutputSet, output_error, staged_path
from .render import DEFAULT_AZIM, DEFAULT_ELEV, DEFAULT_TOLERANCE_PX, PhaseScene, _fidelity_rc
from .timeline import sample_cursor

DEFAULT_DURATION_S = 5.0


@dataclass(frozen=True)
class FramePlan:
    """Physical time of every frame and the playback rate."""

    times: NDArray[np.float64]
    fps: float
    n_frames: int
    n_frames_source: str

    @property
    def duration_s(self) -> float:
        """Playback duration: ``n_frames / fps`` seconds."""
        return self.n_frames / self.fps


@dataclass(frozen=True)
class FrameState:
    """What one frame shows.

    Attributes:
        index: Frame number.
        time: Physical time of the frame.
        cursor: Per trajectory, local index of the last sample with ``t <= time`` (-1: not started).
        lo: Per trajectory, first global row shown (trajectory start, or trail start).
        hi: Per trajectory, one past the last global row shown (cursor row + 1).
        ended: Per trajectory, ``time >= `` its last sample time.
        segments: Per trajectory, clipped drawable ``(start, stop)`` row runs.
    """

    index: int
    time: float
    cursor: NDArray[np.int64]
    lo: NDArray[np.int64]
    hi: NDArray[np.int64]
    ended: NDArray[np.bool_]
    segments: list[list[tuple[int, int]]]


def _positive(value: float, name: str, what: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise InputError(f"{name} must be a finite number > 0 ({what}), got {value!r}")
    return float(value)


def frame_count(
    *, fps: float, duration: float | None, n_frames: int | None
) -> tuple[float, int, str]:
    """Validate the frame options and return ``(fps, n_frames, source)`` (needs no data)."""
    rate = _positive(fps, "fps", "frames per second of video")
    if duration is not None and n_frames is not None:
        raise InputError("pass either duration or n_frames, not both")
    if n_frames is not None:
        if (
            isinstance(n_frames, bool)
            or not isinstance(n_frames, (int, np.integer))
            or n_frames < 2
        ):
            raise InputError(f"n_frames must be an integer >= 2, got {n_frames!r}")
        return rate, int(n_frames), "n_frames"
    seconds = (
        DEFAULT_DURATION_S
        if duration is None
        else _positive(duration, "duration", "seconds of video")
    )
    source = "duration" if duration is not None else "default duration 5 s"
    return rate, max(2, round(rate * seconds)), source


def check_gif_frames(count: int, source: str) -> None:
    """Refuse Pillow-fallback GIFs above :data:`GIF_MAX_FRAMES` (Pillow buffers every frame)."""
    if count > GIF_MAX_FRAMES:
        raise InputError(
            f"GIF output is limited to {GIF_MAX_FRAMES} frames (requested {count}, from {source}) "
            "when ffmpeg is not installed: the Pillow fallback keeps every GIF frame in memory. "
            "Install ffmpeg (GIF output then streams, with no limit), write .mp4 instead, or "
            "lower n_frames / duration / fps."
        )


def plan_frames(
    ts: TrajectorySet,
    *,
    fps: float = 20.0,
    duration: float | None = None,
    n_frames: int | None = None,
) -> FramePlan:
    """Spread frames evenly over the shared physical time range of all trajectories.

    Give ``fps`` plus either ``duration`` (seconds of video; ``n_frames = round(fps * duration)``)
    or ``n_frames``. With neither, the duration defaults to 5 s.
    """
    rate, count, source = frame_count(fps=fps, duration=duration, n_frames=n_frames)
    t_min = float(np.min(ts.time[ts.offsets[:-1]]))
    t_max = float(np.max(ts.time[ts.offsets[1:] - 1]))
    if not t_max > t_min:
        raise InputError(
            f"cannot animate: all samples share one time (t={t_min:g}); an animation needs a time "
            "range. Use plot_phase for a static figure."
        )
    return FramePlan(np.linspace(t_min, t_max, count), rate, count, source)


def _check_trail(trail: float | None) -> float | None:
    if trail is None:
        return None
    if (
        isinstance(trail, bool)
        or not isinstance(trail, (int, float))
        or not math.isfinite(trail)
        or trail <= 0
    ):
        raise InputError(f"trail must be a finite physical-time span > 0, got {trail!r}")
    return float(trail)


def frame_states(
    ts: TrajectorySet,
    geom: PreparedGeometry,
    plan: FramePlan,
    *,
    trail: float | None = None,
) -> Iterator[FrameState]:
    """Yield the state of every frame (lazily; one native clip call per frame).

    The cursors of all frames come from one native call. With ``trail``, a running trajectory shows
    only samples with ``time - trail < t <= time``; an ended trajectory stays frozen with the window
    it had at its last sample.
    """
    span = _check_trail(trail)
    cursors = sample_cursor(ts, plan.times)
    starts = ts.offsets[:-1]
    t_last = ts.time[ts.offsets[1:] - 1]
    lowers = frozen_lowers = None
    if span is not None:
        lowers = sample_cursor(ts, plan.times - span) + 1
        # An ended trajectory keeps the trail window it had at its own last sample (frozen).
        frozen_lowers = np.array(
            [
                np.searchsorted(ts.time[ts.trajectory_slice(j)], t_last[j] - span, side="right")
                for j in range(ts.n_trajectories)
            ],
            dtype=np.int64,
        )
    raw = geom.raw
    n_traj = ts.n_trajectories
    for f, time in enumerate(plan.times.tolist()):
        cursor = cursors[f]
        ended = time >= t_last
        hi = (starts + cursor + 1).astype(np.int64)
        lower: NDArray[np.int64] | int = 0
        if lowers is not None and frozen_lowers is not None:
            lower = np.where(ended, frozen_lowers, lowers[f])
        lo = (starts + lower).astype(np.int64)
        clipped = _core.clip_segments(raw.start, raw.stop, raw.trajectory, lo, hi)
        bounds = np.searchsorted(clipped.trajectory, np.arange(n_traj + 1))
        a_list, b_list = clipped.start.tolist(), clipped.stop.tolist()
        segments = [
            list(
                zip(
                    a_list[bounds[j] : bounds[j + 1]],
                    b_list[bounds[j] : bounds[j + 1]],
                    strict=True,
                )
            )
            for j in range(n_traj)
        ]
        yield FrameState(f, time, cursor, lo, hi, ended, segments)


def time_text(time: float, unit: str | None) -> str:
    """Frame label: physical time with its unit, if known."""
    return f"t = {time:.6g}" + (f" {unit}" if unit else "")


def render_frames(
    scene: PhaseScene, states: Iterable[FrameState], *, time_unit: str | None
) -> Iterator[NDArray[np.uint8]]:
    """Render frames one at a time and yield each RGBA buffer.

    The yielded array is the canvas buffer and is overwritten by the next frame: consume or copy it
    before advancing. The scene's layout was frozen when it was built, so axes never move.
    """
    canvas = FigureCanvasAgg(scene.figure)
    for state in states:
        scene.show_window(
            segments=state.segments, lo=state.lo, hi=state.hi, ended=state.ended,
            time_text=time_text(state.time, time_unit),
        )  # fmt: skip
        with _fidelity_rc():
            canvas.draw()  # type: ignore[no-untyped-call]
        yield np.asarray(canvas.buffer_rgba())  # type: ignore[no-untyped-call]


@dataclass(frozen=True)
class AnimationResult:
    """What :func:`animate_phase` wrote."""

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


def check_animation_output(output: Path) -> None:
    """Fail early on an unusable output path or a missing encoder."""
    if output.suffix.lower() not in ANIMATION_FORMATS:
        raise InputError(
            f"unsupported animation format {output.suffix or '(none)'!r} for {str(output)!r}; "
            f"use one of {', '.join(ANIMATION_FORMATS)}"
        )
    if not output.parent.is_dir():
        raise InputError(f"output directory {str(output.parent)!r} does not exist; create it first")
    if output.suffix.lower() == ".mp4":
        require_ffmpeg()


def animate_phase(
    data: DataSource,
    *,
    output: str | os.PathLike[str],
    axes: Sequence[Axis] = ("x", "y"),
    fps: float = 20.0,
    duration: float | None = None,
    n_frames: int | None = None,
    trail: float | None = None,
    head: bool = True,
    time_label: bool = True,
    show_markers: bool = True,
    title: str | None = None,
    time: str = "time",
    trajectory: str | None = None,
    states: Sequence[str] | None = None,
    units: Mapping[str, str] | None = None,
    time_unit: str | None = None,
    equal_aspect: bool = False,
    figsize: tuple[float, float] = (6.0, 5.0),
    dpi: int = 120,
    elev: float = DEFAULT_ELEV,
    azim: float = DEFAULT_AZIM,
    decimate: str | None = None,
    tolerance_px: float = DEFAULT_TOLERANCE_PX,
    theme: str = "light",
    metadata: bool = True,
) -> AnimationResult:
    """Animate trajectories growing in physical time and write a GIF or MP4.

    Args:
        data: A :class:`TrajectorySet` or CSV/TSV path (file options as in ``plot_phase``).
        output: ``.gif`` (Pillow) or ``.mp4`` (needs the ffmpeg executable; no fallback).
        axes: Two or three state names.
        fps: Video frames per second (playback speed only; not a model time step).
        duration: Video seconds; ``n_frames = round(fps * duration)``. Exclusive with ``n_frames``.
        n_frames: Number of frames. Default when neither is given: 5 s of video.
        trail: Optional physical-time span; only samples with ``t > frame_time - trail`` are shown.
        head: Mark each running trajectory's current (cursor) sample.
        time_label: Print the frame's physical time.
        show_markers: Start/end markers, as in the static plot.
        title: Optional figure title; the frame time is appended to it.
        time: Time column name (file input only).
        trajectory: Trajectory-id column name (file input only).
        states: State columns to read (file input only).
        units: Unit label per state (file input only); shown as ``state [unit]``.
        time_unit: Unit of time (file input only); shown with the frame time.
        equal_aspect: Use the same scale on both axes.
        figsize: Figure size in inches.
        elev: 3D camera elevation in degrees (fixed for all frames).
        azim: 3D camera azimuth in degrees (fixed for all frames).
        dpi: Pixels per inch of the frames.
        decimate: ``None`` (default) or ``"rdp"``: opt-in drawn-path simplification as in
            ``plot_phase``; the cursor, head marker and frame times always use the raw samples.
        tolerance_px: Largest allowed drawn-path deviation in pixels with ``"rdp"``.
        theme: ``"light"`` (default) or ``"dark"``.
        metadata: Write ``<output>.metadata.json``.

    Returns:
        Paths written and the metadata describing the animation.
    """
    out = Path(output)
    check_animation_output(out)
    _check_trail(trail)
    _, count, source = frame_count(fps=fps, duration=duration, n_frames=n_frames)
    if out.suffix.lower() == ".gif" and not ffmpeg_available():
        # Pillow fallback buffers frames: cap it before any data is read or rendered.
        check_gif_frames(count, source)
    ts = _load(
        data, time=time, trajectory=trajectory, states=states, units=units, time_unit=time_unit
    )
    geom = prepare(ts, axes)
    plan = plan_frames(ts, fps=fps, duration=duration, n_frames=n_frames)
    scene = PhaseScene(
        ts, geom, title=title, show_markers=show_markers, equal_aspect=equal_aspect,
        figsize=figsize, dpi=dpi, elev=elev, azim=azim, head=head, time_label=time_label,
        decimate=decimate, tolerance_px=tolerance_px, theme=theme,
    )  # fmt: skip
    media = staged_path(out)
    try:
        media.touch()  # fail with OutputError now, not inside an encoder process later
    except OSError as error:
        raise output_error("animation", out, error) from error
    sink: FrameSink | None = None
    try:
        if out.suffix.lower() == ".gif":
            # One fixed palette for all frames, taken from the final (most complete) frame.
            reference = _final_frame(ts, geom, plan, trail, scene)
            palette = fixed_palette(reference)
            height, width = reference.shape[:2]
            if ffmpeg_available():
                sink = FfmpegGifSink(media, plan.fps, width, height, palette)
            else:
                sink = GifSink(media, plan.fps, palette)
        states_iter = frame_states(ts, geom, plan, trail=trail)
        for frame in render_frames(scene, states_iter, time_unit=ts.time_unit):
            if sink is None:
                sink = Mp4Sink(media, plan.fps, frame.shape[1], frame.shape[0])
            sink.write(frame)
        assert sink is not None
        encoder = sink.close()
    except OSError as error:
        if sink is not None:
            sink.abort()
        media.unlink(missing_ok=True)
        raise output_error("animation", out, error) from error
    except BaseException:
        if sink is not None:
            sink.abort()
        media.unlink(missing_ok=True)
        raise

    meta = build_metadata(
        ts,
        geom,
        output=out,
        markers=show_markers,
        decimation=scene.decimation,
        styles=scene.styles,
        render=render_info(
            out, geom, title=title, show_markers=show_markers, equal_aspect=equal_aspect,
            figsize=figsize, dpi=dpi, elev=elev, azim=azim, theme=theme,
        ),
    )  # fmt: skip
    meta["animation"] = _animation_metadata(ts, plan, trail=trail, head=head, encoder=encoder)
    meta_path = sidecar_path(out) if metadata else None
    with OutputSet() as outputs:
        outputs.adopt(media, out, "animation")
        if meta_path is not None:
            outputs.stage(meta_path, lambda tmp: write_metadata(tmp, meta), "metadata")
        outputs.publish()
    return AnimationResult(output=out, metadata_path=meta_path, metadata=meta)


def _final_frame(
    ts: TrajectorySet,
    geom: PreparedGeometry,
    plan: FramePlan,
    trail: float | None,
    scene: PhaseScene,
) -> NDArray[np.uint8]:
    last = FramePlan(plan.times[-1:], plan.fps, 1, plan.n_frames_source)
    state = next(frame_states(ts, geom, last, trail=trail))
    return next(render_frames(scene, [state], time_unit=ts.time_unit)).copy()


def _animation_metadata(
    ts: TrajectorySet, plan: FramePlan, *, trail: float | None, head: bool, encoder: dict[str, Any]
) -> dict[str, Any]:
    picks = {"first": 0, "middle": plan.n_frames // 2, "last": plan.n_frames - 1}
    cursors = sample_cursor(ts, plan.times[list(picks.values())])
    return {
        "fps": plan.fps,
        "n_frames": plan.n_frames,
        "n_frames_source": plan.n_frames_source,
        "duration_s": plan.duration_s,
        "time_range": [float(plan.times[0]), float(plan.times[-1])],
        "frame_time_mapping": (
            "linear and shared by all trajectories: frame k shows t_min + k*(t_max - t_min)/"
            "(n_frames - 1); time is never rescaled per trajectory"
        ),
        "frame_times": plan.times.tolist(),
        "cursor_rule": (
            "per trajectory, the last sample with t <= frame time (exact comparison); samples are "
            "drawn up to and including it; nothing is interpolated to the frame time; -1 = not "
            "started (nothing drawn)"
        ),
        "ended_rule": "frame time >= the trajectory's last sample time: frozen, end marker shown",
        "head_marker": (
            "filled circle on the cursor sample of running trajectories; hidden when that sample "
            "has a nonfinite selected coordinate"
            if head
            else None
        ),
        "trail": trail,
        "cursor": {
            key: {
                "frame": frame,
                "time": float(plan.times[frame]),
                "cursor": {
                    name: int(c) for name, c in zip(ts.ids, cursors[i].tolist(), strict=True)
                },
            }
            for i, (key, frame) in enumerate(picks.items())
        },
        "encoder": encoder,
    }
