"""Matplotlib static renderer (no pyplot, no GUI backend, no FFmpeg).

Draws exactly the segments computed by :mod:`phasepulse.geometry`: lines never cross a nonfinite
sample or a trajectory boundary, and isolated finite samples are drawn as point markers.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib as mpl
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from .errors import InputError, PhasePulseWarning
from .geometry import PreparedGeometry
from .model import TrajectorySet

#: Okabe-Ito colour-blind-safe palette (black omitted), reordered so yellow comes last.
#: Neutral placeholder pending the suite palette decision (docs/decisions/brand-audit.md section 4).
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
MAX_LEGEND_TRAJECTORIES = 10
FORMATS = (".svg", ".png", ".pdf")
#: Fixed SVG id salt (see ``save_figure``) and stripped dates make vector output byte-reproducible.
_SAVE_METADATA = {
    ".svg": {"Date": None},
    ".pdf": {"CreationDate": None, "ModDate": None},
    ".png": {"Software": None},
}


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
) -> Figure:
    """Build a 2D phase-portrait figure from prepared geometry (not saved)."""
    if len(geom.axes) != 2:
        raise InputError(
            "3D phase portraits are not implemented yet (planned for Milestone 1, slice S2); "
            "select two axes"
        )
    cx, cy = geom.columns
    fig = Figure(figsize=figsize, dpi=dpi, layout="constrained")
    # Default constrained-layout pads (3 pt) leave text ~4 px from the edge, which some SVG
    # renderers clip; 0.1 in keeps labels and legend safely inside.
    fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)  # type: ignore[union-attr, call-arg]
    ax = fig.add_subplot()
    selection = " and ".join(geom.axes)

    drew_any = False
    for j, name in enumerate(ts.ids):
        color = TRAJECTORY_COLORS[j % len(TRAJECTORY_COLORS)]
        segs = geom.trajectory_segments(j)
        if not segs:
            warnings.warn(
                f"trajectory {name!r} has no sample with finite {selection}; nothing is drawn "
                "for it",
                PhasePulseWarning,
                stacklevel=2,
            )
            continue
        drew_any = True
        polylines = [ts.values[a:b][:, [cx, cy]] for a, b in segs if b - a > 1]
        if polylines:
            ax.add_collection(
                LineCollection(polylines, colors=color, linewidths=1.4, label=name, zorder=2)
            )
        isolated = [a for a, b in segs if b - a == 1]
        if isolated:
            ax.plot(
                ts.values[isolated, cx],
                ts.values[isolated, cy],
                linestyle="none",
                marker="o",
                markersize=3.5,
                color=color,
                gid=f"isolated:{name}",
                label=name if not polylines else "_nolegend_",
                zorder=3,
            )
        if show_markers:
            first, last = geom.first_drawn(j), geom.last_drawn(j)
            for row, kind, face in ((first, "start", "white"), (last, "end", color)):
                ax.plot(
                    [ts.values[row, cx]],
                    [ts.values[row, cy]],
                    linestyle="none",
                    marker="o" if kind == "start" else "s",
                    markersize=6,
                    markerfacecolor=face,
                    markeredgecolor=color,
                    markeredgewidth=1.4,
                    gid=f"{kind}:{name}",
                    label="_nolegend_",
                    zorder=4,
                )

    if not drew_any:
        raise InputError(
            f"no sample has finite {selection} in any trajectory; check the selected axes and the "
            "missing-value tokens of the input"
        )

    (xlo, xhi), (ylo, yhi) = geom.bounds.tolist()
    ax.set_xlim(*_limits(xlo, xhi))
    ax.set_ylim(*_limits(ylo, yhi))
    if equal_aspect:
        ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel(axis_label(geom.axes[0], ts.units.get(geom.axes[0])), color=TEXT_COLOR)
    ax.set_ylabel(axis_label(geom.axes[1], ts.units.get(geom.axes[1])), color=TEXT_COLOR)
    if title:
        ax.set_title(title, color=TEXT_COLOR)
    ax.grid(True, color="#d0d7de", linewidth=0.6, alpha=0.7, zorder=0)

    handles, labels = ax.get_legend_handles_labels()
    if 0 < ts.n_trajectories <= MAX_LEGEND_TRAJECTORIES:
        if show_markers:
            handles += [
                Line2D(
                    [],
                    [],
                    linestyle="none",
                    marker="o",
                    markerfacecolor="white",
                    markeredgecolor=TEXT_COLOR,
                    markersize=6,
                ),
                Line2D(
                    [],
                    [],
                    linestyle="none",
                    marker="s",
                    markerfacecolor=TEXT_COLOR,
                    markeredgecolor=TEXT_COLOR,
                    markersize=6,
                ),
            ]
            labels += ["start (first finite sample)", "end (last finite sample)"]
        # Outside the axes so legend markers can never be mistaken for data points.
        ax.legend(
            handles,
            labels,
            loc="upper left",
            bbox_to_anchor=(1.02, 1.0),
            borderaxespad=0.0,
            fontsize=8,
            frameon=False,
        )
    return fig


def save_figure(fig: Figure, output: Path) -> None:
    """Save deterministically; format follows the suffix (``.svg``, ``.png`` or ``.pdf``)."""
    with mpl.rc_context({"svg.hashsalt": "phasepulse", "svg.fonttype": "path"}):
        fig.savefig(output, metadata=_SAVE_METADATA[output.suffix.lower()])


def check_output(output: Path) -> None:
    """Fail early, before rendering, on an unusable output path."""
    if output.suffix.lower() not in FORMATS:
        raise InputError(
            f"unsupported output format {output.suffix or '(none)'!r} for {str(output)!r}; "
            f"use one of {', '.join(FORMATS)}"
        )
    if not output.parent.is_dir():
        raise InputError(f"output directory {str(output.parent)!r} does not exist; create it first")


__all__ = ["axis_label", "check_output", "render_static", "save_figure"]
