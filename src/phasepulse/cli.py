"""Command-line interface: ``phasepulse plot``, ``phasepulse animate`` and ``phasepulse validate``.

Exit codes: 0 success; 2 invalid input, usage, or an operating-system error reading input or writing
output (one-line message on stderr, no traceback).
Unexpected internal errors propagate with a traceback so they can be reported.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .animation import animate_phase
from .api import plot_phase, validate_trajectories
from .errors import PhasePulseError


def _unit(text: str) -> tuple[str, str]:
    name, sep, unit = text.partition("=")
    if not sep or not name.strip() or not unit.strip():
        raise argparse.ArgumentTypeError(f"expected NAME=UNIT (e.g. x=mM), got {text!r}")
    return name.strip(), unit.strip()


def _add_input_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("input", type=Path, help="CSV/TSV file with a header row")
    parser.add_argument("--time", default="time", help="time column (default: %(default)s)")
    parser.add_argument(
        "--trajectory-id",
        dest="trajectory",
        metavar="COLUMN",
        help="column identifying trajectories (default: whole file is one trajectory)",
    )
    parser.add_argument(
        "--states",
        type=lambda s: [p.strip() for p in s.split(",") if p.strip()],
        help="comma-separated state columns to read (default: all other columns)",
    )
    parser.add_argument(
        "--unit",
        type=_unit,
        action="append",
        default=[],
        metavar="NAME=UNIT",
        help="unit label for a state, repeatable; never inferred from headers",
    )
    parser.add_argument("--time-unit", help="unit label of the time column")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="phasepulse",
        description="Phase-space figures from precomputed, labelled trajectories. "
        "PhasePulse never integrates, interpolates or reorders data.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    plot = commands.add_parser("plot", help="render a 2D or 3D phase portrait (SVG, PNG or PDF)")
    _add_input_options(plot)
    plot.add_argument(
        "--x", default="x", help="state on the horizontal axis (default: %(default)s)"
    )
    plot.add_argument("--y", default="y", help="state on the vertical axis (default: %(default)s)")
    plot.add_argument("--z", help="optional third state; renders a 3D portrait")
    plot.add_argument("--elev", type=float, default=25.0, help="3D camera elevation, degrees")
    plot.add_argument("--azim", type=float, default=-60.0, help="3D camera azimuth, degrees")
    plot.add_argument("--output", "-o", type=Path, required=True, help=".svg, .png or .pdf")
    plot.add_argument("--title")
    plot.add_argument("--equal-aspect", action="store_true", help="same scale on both axes")
    plot.add_argument("--no-markers", action="store_true", help="omit start/end markers")
    plot.add_argument("--width", type=float, default=6.0, help="inches (default: %(default)s)")
    plot.add_argument("--height", type=float, default=5.0, help="inches (default: %(default)s)")
    plot.add_argument("--dpi", type=int, default=120, help="(default: %(default)s)")
    plot.add_argument(
        "--no-metadata", action="store_true", help="do not write <output>.metadata.json"
    )
    plot.add_argument(
        "--theme", choices=["light", "dark"], default="light", help="figure theme (default: light)"
    )
    plot.add_argument(
        "--decimate",
        choices=["rdp"],
        help="opt-in: simplify the drawn path in display pixels (2D only; default: every sample)",
    )
    plot.add_argument(
        "--tolerance-px",
        type=float,
        default=0.5,
        help="largest drawn-path deviation with --decimate",
    )

    animate = commands.add_parser(
        "animate", help="animate trajectories growing in physical time (GIF, or MP4 via ffmpeg)"
    )
    _add_input_options(animate)
    animate.add_argument(
        "--x", default="x", help="state on the horizontal axis (default: %(default)s)"
    )
    animate.add_argument(
        "--y", default="y", help="state on the vertical axis (default: %(default)s)"
    )
    animate.add_argument("--z", help="optional third state; animates in 3D")
    animate.add_argument("--output", "-o", type=Path, required=True, help=".gif or .mp4")
    animate.add_argument(
        "--fps", type=float, default=20.0, help="video frames per second (default: %(default)s)"
    )
    length = animate.add_mutually_exclusive_group()
    length.add_argument(
        "--duration", type=float, help="video seconds (default: 5 s worth of frames)"
    )
    length.add_argument("--n-frames", type=int, help="number of frames")
    animate.add_argument(
        "--trail", type=float, help="show only samples newer than this physical-time span"
    )
    animate.add_argument("--no-head", action="store_true", help="no current-sample marker")
    animate.add_argument("--no-time-label", action="store_true", help="no physical-time label")
    animate.add_argument("--no-markers", action="store_true", help="omit start/end markers")
    animate.add_argument("--title")
    animate.add_argument("--equal-aspect", action="store_true", help="same scale on both axes")
    animate.add_argument("--elev", type=float, default=25.0, help="3D camera elevation, degrees")
    animate.add_argument("--azim", type=float, default=-60.0, help="3D camera azimuth, degrees")
    animate.add_argument("--width", type=float, default=6.0, help="inches (default: %(default)s)")
    animate.add_argument("--height", type=float, default=5.0, help="inches (default: %(default)s)")
    animate.add_argument("--dpi", type=int, default=120, help="(default: %(default)s)")
    animate.add_argument(
        "--no-metadata", action="store_true", help="do not write <output>.metadata.json"
    )
    animate.add_argument(
        "--theme", choices=["light", "dark"], default="light", help="figure theme (default: light)"
    )
    animate.add_argument(
        "--decimate",
        choices=["rdp"],
        help="opt-in: simplify the drawn path in display pixels (2D only; default: every sample)",
    )
    animate.add_argument(
        "--tolerance-px",
        type=float,
        default=0.5,
        help="largest drawn-path deviation with --decimate",
    )

    validate = commands.add_parser("validate", help="check input and print a JSON report")
    _add_input_options(validate)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return the process exit code."""
    args = _parser().parse_args(argv)
    common = {
        "time": args.time,
        "trajectory": args.trajectory,
        "states": args.states,
        "units": dict(args.unit) or None,
        "time_unit": args.time_unit,
    }
    try:
        if args.command == "plot":
            result = plot_phase(
                args.input,
                output=args.output,
                axes=(args.x, args.y) if args.z is None else (args.x, args.y, args.z),
                elev=args.elev,
                azim=args.azim,
                title=args.title,
                show_markers=not args.no_markers,
                equal_aspect=args.equal_aspect,
                figsize=(args.width, args.height),
                dpi=args.dpi,
                decimate=args.decimate,
                theme=args.theme,
                tolerance_px=args.tolerance_px,
                metadata=not args.no_metadata,
                **common,
            )
            print(json.dumps(result.to_dict(), indent=2, allow_nan=False))
        elif args.command == "animate":
            anim = animate_phase(
                args.input,
                output=args.output,
                axes=(args.x, args.y) if args.z is None else (args.x, args.y, args.z),
                fps=args.fps,
                duration=args.duration,
                n_frames=args.n_frames,
                trail=args.trail,
                head=not args.no_head,
                time_label=not args.no_time_label,
                show_markers=not args.no_markers,
                title=args.title,
                equal_aspect=args.equal_aspect,
                figsize=(args.width, args.height),
                dpi=args.dpi,
                elev=args.elev,
                azim=args.azim,
                decimate=args.decimate,
                theme=args.theme,
                tolerance_px=args.tolerance_px,
                metadata=not args.no_metadata,
                **common,
            )
            print(json.dumps(anim.to_dict(), indent=2, allow_nan=False))
        else:
            print(json.dumps(validate_trajectories(args.input, **common), indent=2))
    except (PhasePulseError, OSError) as error:
        print(f"phasepulse: error: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    return 0
