"""Matplotlib static renderer (no pyplot, no GUI backend, no FFmpeg).

Draws exactly the segments computed by :mod:`phasepulse.geometry`: lines never cross a nonfinite
sample or a trajectory boundary, and isolated finite samples are drawn as point markers.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib as mpl
import numpy as np
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from numpy.typing import NDArray

from . import _core
from .errors import InputError, PhasePulseWarning
from .geometry import PreparedGeometry
from .model import TrajectorySet

#: Okabe-Ito colour-blind-safe palette (black omitted), reordered so yellow comes last.
#: This is the *data* palette and is deliberately independent of the brand palette
#: (docs/decisions/brand-audit.md section 4).
TRAJECTORY_COLORS = (
    "#0072B2",
    "#D55E00",
    "#009E73",
    "#CC79A7",
    "#E69F00",
    "#56B4E9",
    "#F0E442",
)
TEXT_COLOR = "#1f2328"
#: Minimum WCAG 2.x contrast of a default line colour against the theme background.
MIN_LINE_CONTRAST = 3.0
#: Line styles used once the colours that pass MIN_LINE_CONTRAST are used up.
LINE_STYLES: tuple[tuple[str, Any], ...] = (
    ("solid", "-"),
    ("dashed", (0, (5.0, 2.0))),
    ("dotted", (0, (1.0, 1.6))),
    ("dashdot", (0, (6.0, 2.0, 1.0, 2.0))),
)
#: Figure themes. Only non-data elements change; trajectory colours (TRAJECTORY_COLORS) are the
#: same in both themes. Neutral values pending the suite brand palette (brand-audit.md section 4).
THEMES: dict[str, dict[str, str]] = {
    "light": {"background": "#ffffff", "text": "#1f2328", "grid": "#d0d7de", "spine": "#57606a"},
    "dark": {"background": "#0d1117", "text": "#e6edf3", "grid": "#30363d", "spine": "#8b949e"},
}
#: Invisible title that reserves the title line when there is no user title (no-break space).
LAYOUT_PLACEHOLDER = "\u00a0"
#: Default 3D camera (degrees); always recorded in metadata.
DEFAULT_ELEV = 25.0
DEFAULT_AZIM = -60.0
MAX_LEGEND_TRAJECTORIES = 10
FORMATS = (".svg", ".png", ".pdf")
#: Fixed SVG id salt (see ``save_figure``) and stripped dates make vector output byte-reproducible.
_SAVE_METADATA = {
    ".svg": {"Date": None},
    ".pdf": {"CreationDate": None, "ModDate": None},
    ".png": {"Software": None},
}


#: Rendering settings active whenever PhasePulse builds or saves a figure (see ``_fidelity_rc``).
#: The metadata reports ``path.simplify`` from here, so the record cannot drift from what ran.
FIDELITY_RC: dict[str, Any] = {
    "path.simplify": False,
    "svg.hashsalt": "phasepulse",
    "svg.fonttype": "path",
}


def _fidelity_rc() -> Any:
    """Rendering settings that must hold whenever PhasePulse builds or saves a figure.

    ``path.simplify=False``: Matplotlib otherwise merges nearly collinear vertices of paths with at
    least 128 vertices (threshold 1/9 px), silently dropping samples. The flag is captured when a
    ``Path`` is created, so it must be active while artists are built, not only while saving.
    ``svg.hashsalt``/``svg.fonttype``: byte-reproducible SVG with glyphs embedded as paths.
    """
    rc: Any = dict(FIDELITY_RC)  # keys are rcParams names; Matplotlib's stubs want Literals
    return mpl.rc_context(rc)


def environment() -> dict[str, Any]:
    """Matplotlib version and the font actually resolved for figure text (file name only)."""
    with _fidelity_rc():
        props = font_manager.FontProperties(family=mpl.rcParams["font.family"])
        path = Path(font_manager.findfont(props, fallback_to_default=True))
        return {
            "matplotlib_version": mpl.__version__,
            "font": {
                "family": font_manager.get_font(path).family_name,
                "file": path.name,
                "size_pt": float(mpl.rcParams["font.size"]),
            },
        }


DEFAULT_TOLERANCE_PX = 0.5
DECIMATION_METHODS = ("rdp",)


def check_decimation(method: str | None, tolerance_px: float, *, n_axes: int) -> None:
    """Validate opt-in decimation options."""
    if method is None:
        return
    if method not in DECIMATION_METHODS:
        raise InputError(
            f"unknown decimation method {method!r}; use one of {', '.join(DECIMATION_METHODS)} "
            "or None for full resolution"
        )
    if isinstance(tolerance_px, bool) or not np.isfinite(tolerance_px) or tolerance_px <= 0:
        raise InputError(f"tolerance_px must be a finite number > 0, got {tolerance_px!r}")
    if n_axes != 2:
        raise InputError(
            "decimation is available for 2D portraits only (3D projection is not linear); "
            "use full resolution for 3D"
        )


def contrast_ratio(a: str, b: str) -> float:
    """WCAG 2.x contrast ratio between two ``#rrggbb`` colours."""

    def luminance(h: str) -> float:
        c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def trajectory_style(index: int, theme: str = "light") -> tuple[str, str, Any]:
    """Default ``(colour, style name, Matplotlib dash)`` of trajectory ``index`` in ``theme``.

    Only Okabe-Ito colours reaching :data:`MIN_LINE_CONTRAST` against the theme background are used
    (light: 4 of 7, dark: 7 of 7); after they are used up, the line style changes instead of reusing
    a colour that fails. Combinations repeat after ``colours x 4 styles`` trajectories.
    """
    background = THEMES[theme]["background"]
    passing = [c for c in TRAJECTORY_COLORS if contrast_ratio(c, background) >= MIN_LINE_CONTRAST]
    colour = passing[index % len(passing)]
    name, dash = LINE_STYLES[(index // len(passing)) % len(LINE_STYLES)]
    return colour, name, dash


def axis_label(state: str, unit: str | None) -> str:
    """Axis label from the selected state name and its unit, if one was supplied."""
    return f"{state} [{unit}]" if unit else state


def _limits(lo: float, hi: float) -> tuple[float, float]:
    span = hi - lo
    # A constant coordinate still gets a visible, non-singular range.
    pad = 0.05 * span if span > 0 else (0.05 * abs(lo) or 1.0)
    return lo - pad, hi + pad


def render_static(
    ts: TrajectorySet,
    geom: PreparedGeometry,
    *,
    title: str | None = None,
    show_markers: bool = True,
    equal_aspect: bool = False,
    figsize: tuple[float, float] = (6.0, 5.0),
    dpi: int = 120,
    elev: float = DEFAULT_ELEV,
    azim: float = DEFAULT_AZIM,
    reserve_title_line: bool = False,
) -> Figure:
    """Build a 2D or 3D phase-portrait figure from prepared geometry (not saved).

    Three axes use Matplotlib's ``mplot3d`` with a fixed perspective camera (``elev``/``azim`` in
    degrees). ``mplot3d`` orders whole collections (one per trajectory) by their nearest point, not
    individual segments, so crossing trajectories may be drawn in the wrong front/back order
    (metadata ``render.depth_sorting = "per-trajectory (approximate)"``). 2D output is exact.
    """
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
        reserve_title_line=reserve_title_line,
    )
    return scene.figure


@dataclass
class _Artists:
    """Artists of one drawable trajectory (``None`` when not applicable)."""

    line: Any
    isolated: Any
    start: Any
    end: Any
    head: Any
    isolated_rows: NDArray[np.intp]


class PhaseScene:
    """A phase-portrait figure whose per-trajectory artists can be re-windowed.

    After construction the scene shows the complete static portrait. Animations call
    :meth:`show_window` once per frame; the figure, axes, limits, camera and legend never change,
    and the final window (every trajectory ended) restores exactly the static state.
    """

    def __init__(
        self,
        ts: TrajectorySet,
        geom: PreparedGeometry,
        *,
        title: str | None = None,
        show_markers: bool = True,
        equal_aspect: bool = False,
        figsize: tuple[float, float] = (6.0, 5.0),
        dpi: int = 120,
        elev: float = DEFAULT_ELEV,
        azim: float = DEFAULT_AZIM,
        head: bool = False,
        time_label: bool = False,
        decimate: str | None = None,
        tolerance_px: float = DEFAULT_TOLERANCE_PX,
        theme: str = "light",
        reserve_title_line: bool | None = None,
    ) -> None:
        # The title line is reserved where a time label will use it (animations), or on request
        # (to render a static figure with an animation's layout); static plots do not reserve it.
        self.reserve_title_line = time_label if reserve_title_line is None else reserve_title_line
        if theme not in THEMES:
            raise InputError(f"unknown theme {theme!r}; use {' or '.join(THEMES)}")
        self.theme_name, self.theme = theme, THEMES[theme]
        check_decimation(decimate, tolerance_px, n_axes=len(geom.axes))
        self.decimate, self.tolerance_px = decimate, float(tolerance_px)
        self.kept_rows: NDArray[np.int64] | None = None
        self.decimation: dict[str, Any] | None = None
        with _fidelity_rc():
            self._build(
                ts,
                geom,
                title=title,
                show_markers=show_markers,
                equal_aspect=equal_aspect,
                figsize=figsize,
                dpi=dpi,
                elev=elev,
                azim=azim,
                head=head,
                time_label=time_label,
            )

    def _build(
        self,
        ts: TrajectorySet,
        geom: PreparedGeometry,
        *,
        title: str | None,
        show_markers: bool,
        equal_aspect: bool,
        figsize: tuple[float, float],
        dpi: int,
        elev: float,
        azim: float,
        head: bool,
        time_label: bool,
    ) -> None:
        self.ts, self.geom = ts, geom
        self.three_d = three_d = len(geom.axes) == 3
        if three_d and not (np.isfinite(elev) and np.isfinite(azim)):
            raise InputError(f"camera elev and azim must be finite degrees, got {elev}, {azim}")
        self.columns = list(geom.columns)
        fig = Figure(figsize=figsize, dpi=dpi, layout="constrained")
        # Default constrained-layout pads (3 pt) leave text ~4 px from the edge, which some SVG
        # renderers clip; 0.1 in keeps labels and legend safely inside.
        fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)  # type: ignore[union-attr, call-arg]
        theme = self.theme
        fig.set_facecolor(theme["background"])
        ax: Any = fig.add_subplot(projection="3d") if three_d else fig.add_subplot()
        ax.set_facecolor(theme["background"])
        ax.tick_params(colors=theme["text"], which="both")
        if three_d:
            for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
                axis.set_pane_color(theme["background"])
                axis.line.set_color(theme["spine"])
                axis._axinfo["grid"]["color"] = theme["grid"]
        else:
            for spine in ax.spines.values():
                spine.set_color(theme["spine"])
        if three_d:
            ax.view_init(elev=elev, azim=azim)
        self.figure, self.ax = fig, ax
        selection = " and ".join(geom.axes)

        self.artists: list[_Artists | None] = []
        self.styles: list[dict[str, str]] = []
        for j, name in enumerate(ts.ids):
            color, style_name, dash = trajectory_style(j, self.theme_name)
            self.styles.append({"color": color, "linestyle": style_name})
            segs = geom.trajectory_segments(j)
            if not segs:
                warnings.warn(
                    f"trajectory {name!r} has no sample with finite {selection}; nothing is drawn "
                    "for it",
                    PhasePulseWarning,
                    stacklevel=4,
                )
                self.artists.append(None)
                continue
            has_polyline = any(b - a > 1 for a, b in segs)
            line = None
            if has_polyline:
                style: dict[str, Any] = {
                    "colors": color,
                    "linewidths": 1.4,
                    "linestyles": dash,
                    "label": name,
                    "zorder": 2,
                    "gid": f"line:{name}",
                }
                # Created empty: polylines are set once the layout (and thus the data-to-pixel
                # transform needed for decimation) is frozen.
                if three_d:
                    # autolim=False: limits come from the global bounds; empty segments would
                    # break mplot3d's autoscaling.
                    line = ax.add_collection3d(Line3DCollection([], **style), autolim=False)
                else:
                    line = ax.add_collection(LineCollection([], **style))
            isolated_rows = np.array([a for a, b in segs if b - a == 1], dtype=np.intp)
            isolated = None
            if isolated_rows.size:
                (isolated,) = ax.plot(
                    *self._coords(isolated_rows),
                    linestyle="none",
                    marker="o",
                    markersize=3.5,
                    color=color,
                    gid=f"isolated:{name}",
                    label=name if not has_polyline else "_nolegend_",
                    zorder=3,
                )
            start = end = head_artist = None
            if show_markers:
                first, last = geom.first_drawn(j), geom.last_drawn(j)
                assert first is not None and last is not None  # segs is non-empty
                start = self._marker(first, "o", theme["background"], color, f"start:{name}")
                end = self._marker(last, "s", color, color, f"end:{name}")
            if head:
                head_artist = self._marker(
                    geom.first_drawn(j) or 0,
                    "o",
                    color,
                    theme["background"],
                    f"head:{name}",
                    size=7.5,
                )
                head_artist.set_visible(False)
            self.artists.append(_Artists(line, isolated, start, end, head_artist, isolated_rows))

        if all(a is None for a in self.artists):
            raise InputError(
                f"no sample has finite {selection} in any trajectory; check the selected axes and "
                "the missing-value tokens of the input"
            )

        setters = [ax.set_xlim, ax.set_ylim] + ([ax.set_zlim] if three_d else [])
        labelers = [ax.set_xlabel, ax.set_ylabel] + ([ax.set_zlabel] if three_d else [])
        for (lo, hi), set_lim, set_label, axis in zip(
            geom.bounds.tolist(), setters, labelers, geom.axes, strict=True
        ):
            set_lim(*_limits(lo, hi))
            set_label(axis_label(axis, ts.units.get(axis)), color=theme["text"])
        if equal_aspect:
            ax.set_aspect("equal", adjustable="box")
        # Layout title: the user's title, or (animations) an invisible placeholder reserving the
        # line the time label will use, so per-frame titles never change the axes layout.
        self.title, self.time_label = title, time_label
        layout_title = title or (LAYOUT_PLACEHOLDER if self.reserve_title_line else "")
        ax.set_title(layout_title, color=theme["text"])
        if three_d:
            # mplot3d's default locators crowd overlapping tick labels on the receding axes.
            for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
                axis.set_major_locator(MaxNLocator(nbins=5))
        else:
            ax.grid(True, color=theme["grid"], linewidth=0.6, alpha=0.7, zorder=0)
        _legend(
            ax, n_trajectories=ts.n_trajectories, show_markers=show_markers, head=head, theme=theme
        )
        # Compute the layout once (collections clipped to the axes do not take part, so this is
        # cheap even for large data), then freeze it: nothing drawn later can move the axes.
        layout = fig.get_layout_engine()
        assert layout is not None
        layout.execute(fig)
        fig.set_layout_engine("none")
        ax.set_title(title or "", color=theme["text"])
        if self.decimate is not None:
            self._decimate(figsize=figsize, dpi=dpi)
        for j, art in enumerate(self.artists):
            if art is not None and art.line is not None:
                art.line.set_segments(self._polylines(geom.trajectory_segments(j)))

    def _decimate(self, *, figsize: tuple[float, float], dpi: int) -> None:
        """Decimate every run in display pixels of the frozen layout (2D only)."""
        raw = self.geom.raw
        matrix = self.ax.transData.get_affine().get_matrix()
        affine = [
            matrix[0, 0],
            matrix[1, 0],
            matrix[0, 1],
            matrix[1, 1],
            matrix[0, 2],
            matrix[1, 2],
        ]
        cx, cy = self.columns
        result = _core.decimate(
            self.ts.values, raw.start, raw.stop, (cx, cy), affine, self.tolerance_px
        )
        self.kept_rows = result.kept
        bbox = self.ax.get_window_extent()
        self.decimation = {
            "method": "rdp-pixel",
            "description": (
                "Ramer-Douglas-Peucker in display pixels, per gap-free run; always keeps both "
                "ends of every run and each run's first minimum and maximum of x and y; kept "
                "samples stay in time order"
            ),
            "tolerance_px": self.tolerance_px,
            "vertices_before": result.vertices_before,
            "vertices_after": result.vertices_after,
            "max_deviation_px": result.max_deviation_px,
            "deviation_measure": (
                "largest distance from a dropped sample to the drawn chord replacing it, in "
                "pixels of this viewport (measured, not estimated)"
            ),
            "viewport": {
                "axes_px": [round(bbox.width, 3), round(bbox.height, 3)],
                "xlim": [float(v) for v in self.ax.get_xlim()],
                "ylim": [float(v) for v in self.ax.get_ylim()],
                "figsize_in": [float(v) for v in figsize],
                "dpi": dpi,
            },
            "topology": (
                "not preserved: loops or crossings smaller than the tolerance can disappear; the "
                "simplified path is not claimed to be topologically equivalent"
            ),
            "animation_frames": (
                "partial paths force the frame window's first and cursor samples, so their "
                "deviation is at most 2 x tolerance_px; cursor, head marker and frame times use "
                "the raw samples"
            ),
        }

    def _coords(self, rows: NDArray[np.intp] | list[int]) -> list[NDArray[np.float64]]:
        return [self.ts.values[rows, c] for c in self.columns]

    def _polylines(self, segs: list[tuple[int, int]]) -> list[NDArray[np.float64]]:
        """Drawn polylines for row runs ``[a, b)``: every sample, or the kept ones plus the ends."""
        if self.kept_rows is None:
            return [self.ts.values[a:b][:, self.columns] for a, b in segs if b - a > 1]
        kept = self.kept_rows
        out = []
        for a, b in segs:
            if b - a < 2:
                continue
            inner = kept[np.searchsorted(kept, a) : np.searchsorted(kept, b)]
            rows = np.unique(np.concatenate([[a], inner, [b - 1]]))
            out.append(self.ts.values[rows][:, self.columns])
        return out

    def _marker(
        self, row: int, marker: str, face: str, edge: str, gid: str, size: float = 6.0
    ) -> Any:
        (artist,) = self.ax.plot(
            *self._coords([row]),
            linestyle="none",
            marker=marker,
            markersize=size,
            markerfacecolor=face,
            markeredgecolor=edge,
            markeredgewidth=1.4,
            gid=gid,
            label="_nolegend_",
            zorder=4,
        )
        return artist

    def _move(self, artist: Any, rows: NDArray[np.intp] | list[int]) -> None:
        coords = self._coords(rows)
        if self.three_d:
            artist.set_data_3d(*coords)
        else:
            artist.set_data(*coords)

    def show_window(
        self,
        *,
        segments: list[list[tuple[int, int]]],
        lo: NDArray[np.int64],
        hi: NDArray[np.int64],
        ended: NDArray[np.bool_],
        time_text: str | None = None,
    ) -> None:
        """Show each trajectory's samples in global rows ``[lo[j], hi[j])``.

        ``segments[j]`` are the already clipped drawable runs of trajectory ``j``. The start marker
        shows when the first drawable sample is in the window; the end marker shows once the
        trajectory has ``ended``; the head marker sits on the cursor sample ``hi[j] - 1`` while
        the trajectory is running, and is hidden if that sample is in a gap.
        """
        with _fidelity_rc():
            for j, art in enumerate(self.artists):
                if art is None:
                    continue
                w_lo, w_hi = int(lo[j]), int(hi[j])
                if art.line is not None:
                    art.line.set_segments(self._polylines(segments[j]))
                if art.isolated is not None:
                    rows = art.isolated_rows
                    shown = rows[(rows >= w_lo) & (rows < w_hi)]
                    self._move(art.isolated, shown)
                if art.start is not None:
                    first = self.geom.first_drawn(j)
                    art.start.set_visible(first is not None and w_lo <= first < w_hi)
                if art.end is not None:
                    art.end.set_visible(bool(ended[j]))
                if art.head is not None:
                    cursor = w_hi - 1
                    started = cursor >= int(self.ts.offsets[j])
                    visible = (
                        started
                        and not ended[j]
                        and bool(np.isfinite(self.ts.values[cursor, self.columns]).all())
                    )
                    if visible:
                        self._move(art.head, [cursor])
                    art.head.set_visible(visible)
            if self.time_label:
                label = time_text or ""
                self.ax.set_title(f"{self.title} — {label}" if self.title else label)


def _legend(
    ax: Any,
    *,
    n_trajectories: int,
    show_markers: bool,
    head: bool = False,
    theme: dict[str, str] = THEMES["light"],
) -> None:
    if not 0 < n_trajectories <= MAX_LEGEND_TRAJECTORIES:
        return
    handles, labels = ax.get_legend_handles_labels()
    if show_markers:
        for marker, face, label in (
            ("o", theme["background"], "start (first finite sample)"),
            ("s", theme["text"], "end (last finite sample)"),
        ):
            handles.append(
                Line2D(
                    [],
                    [],
                    linestyle="none",
                    marker=marker,
                    markerfacecolor=face,
                    markeredgecolor=theme["text"],
                    markersize=6,
                )
            )
            labels.append(label)
    if head and show_markers:
        # Only next to the start/end entries, which are wider: the legend width (and therefore the
        # axes layout) is then identical to the static plot's, so the final frame matches it.
        handles.append(
            Line2D(
                [],
                [],
                linestyle="none",
                marker="o",
                markerfacecolor=theme["text"],
                markeredgecolor=theme["background"],
                markersize=7.5,
            )
        )
        labels.append("current sample")
    # Outside the axes so legend markers can never be mistaken for data points.
    ax.legend(
        handles,
        labels,
        loc="upper left",
        bbox_to_anchor=(1.02, 1.0),
        borderaxespad=0.0,
        fontsize=8,
        frameon=False,
        labelcolor=theme["text"],
    )


def save_figure(fig: Figure, output: Path, *, suffix: str | None = None) -> None:
    """Save deterministically; format from ``suffix`` (default: the path's own suffix)."""
    ext = (suffix or output.suffix).lower()
    with _fidelity_rc():
        fig.savefig(output, format=ext.lstrip("."), metadata=_SAVE_METADATA[ext])


def check_output(output: Path) -> None:
    """Fail early, before rendering, on an unusable output path."""
    if output.suffix.lower() not in FORMATS:
        raise InputError(
            f"unsupported output format {output.suffix or '(none)'!r} for {str(output)!r}; "
            f"use one of {', '.join(FORMATS)}"
        )
    if not output.parent.is_dir():
        raise InputError(f"output directory {str(output.parent)!r} does not exist; create it first")


__all__ = ["PhaseScene", "axis_label", "check_output", "render_static", "save_figure"]
