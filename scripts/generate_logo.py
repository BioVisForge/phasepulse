"""Generate the PhasePulse logo set (deterministic; stdlib only + Inkscape for PNGs).

    python3 scripts/generate_logo.py

Original, flat mark: an inward spiral settling onto a tilted limit-cycle orbit, drawn
as one indigo trajectory whose trail becomes more opaque toward a teal "now" dot; faint state-space axis ticks;
rounded-square frame. No grid (MatriPulse) and no nodes/edges (TopoPulse).
"""

from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "assets"
# BioVisForge suite palette: indigo and teal (TopoPulse docs theme). Not the data palette.
DARK_INK = "#3949ab"  # indigo, for light backgrounds
DARK_ACCENT = "#00796b"  # teal, for light backgrounds
LIGHT_INK = "#9fa8da"  # indigo, for dark backgrounds
LIGHT_ACCENT = "#4db6ac"  # teal, for dark backgrounds
TILE = "#283593"  # favicon tile


def trajectory(n: int = 220) -> list[tuple[float, float]]:
    """Points of a spiral relaxing onto a tilted ellipse (closed form; no ODE)."""
    cx, cy, a, b, tilt = 532.0, 500.0, 250.0, 175.0, math.radians(-22)
    pts = []
    total = 4.6 * math.pi
    for k in range(n):
        th = total * k / (n - 1)
        r = 1.0 + 0.62 * math.exp(-0.42 * th)
        x, y = a * r * math.cos(th + 2.4), b * r * math.sin(th + 2.4)
        pts.append(
            (
                cx + x * math.cos(tilt) - y * math.sin(tilt),
                cy + x * math.sin(tilt) + y * math.cos(tilt),
            )
        )
    return pts


def smooth_path(points: list[tuple[float, float]]) -> str:
    """Catmull-Rom spline through ``points`` as SVG cubic Bezier commands."""
    p = [points[0], *points, points[-1]]
    cmds = [f"M{points[0][0]:.1f} {points[0][1]:.1f}"]
    for i in range(1, len(p) - 2):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (x1 + (x2 - x0) / 6, y1 + (y2 - y0) / 6)
        c2 = (x2 - (x3 - x1) / 6, y2 - (y3 - y1) / 6)
        cmds.append(f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {x2:.1f} {y2:.1f}")
    return "".join(cmds)


def logo_svg(ink: str, accent: str, *, title: str) -> str:
    pts = trajectory()
    step = 5
    sampled = [*pts[::step], pts[-1]]
    thirds = len(sampled) // 3
    parts = [sampled[: thirds + 1], sampled[thirds : 2 * thirds + 1], sampled[2 * thirds :]]
    trail = "".join(
        f'<path d="{smooth_path(seg)}" stroke-opacity="{op}"/>'
        for seg, op in zip(parts, (0.3, 0.6, 1.0), strict=True)
    )
    hx, hy = pts[-1]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">A phase-space trajectory spiralling onto an orbit, with a dot marking the current state.</desc>
<rect x="72" y="72" width="880" height="880" rx="150" fill="none" stroke="{ink}" stroke-width="44"/>
<path d="M190 724V834H300" fill="none" stroke="{ink}" stroke-width="28" stroke-opacity="0.45" stroke-linecap="round" stroke-linejoin="round"/>
<g fill="none" stroke="{ink}" stroke-width="52" stroke-linecap="butt" stroke-linejoin="round">{trail}</g>
<circle cx="{hx:.1f}" cy="{hy:.1f}" r="62" fill="{accent}"/>
</svg>
"""


def favicon_svg() -> str:
    """Bold two-tone variant for 16-32 px: filled tile, last ~1.5 turns, haloed head dot."""
    pts = trajectory(200)
    tail = pts[95:]  # only the approach to the orbit: arms no longer merge at small sizes
    path = smooth_path([*tail[::5], tail[-1]])
    hx, hy = pts[-1]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" role="img" aria-labelledby="t">
<title id="t">PhasePulse icon</title>
<rect x="32" y="32" width="960" height="960" rx="200" fill="{TILE}"/>
<path d="{path}" fill="none" stroke="#ffffff" stroke-width="72" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="{hx:.1f}" cy="{hy:.1f}" r="150" fill="{TILE}"/>
<circle cx="{hx:.1f}" cy="{hy:.1f}" r="98" fill="{LIGHT_ACCENT}"/>
</svg>
"""


def export(svg: Path, png: Path, size: int) -> None:
    subprocess.run(
        ["inkscape", str(svg), "--export-type=png", f"--export-filename={png}", f"--export-width={size}", f"--export-height={size}", "--export-background-opacity=0"],
        check=True, capture_output=True,
    )  # fmt: skip


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    master = ASSETS / "logo.svg"
    master.write_text(logo_svg(DARK_INK, DARK_ACCENT, title="PhasePulse logo"))
    dark = ASSETS / "logo-dark.svg"
    dark.write_text(logo_svg(LIGHT_INK, LIGHT_ACCENT, title="PhasePulse logo for dark backgrounds"))
    fav = ASSETS / "favicon.svg"
    fav.write_text(favicon_svg())
    if shutil.which("inkscape") is None:
        raise SystemExit("Inkscape is needed to export PNGs; the SVG masters were written")
    export(master, ASSETS / "logo-light.png", 1024)  # dark ink, for light backgrounds
    export(dark, ASSETS / "logo-dark.png", 1024)  # light ink, for dark backgrounds
    export(master, ASSETS / "logo-small.png", 256)  # README size (MatriPulse naming)
    export(fav, ASSETS / "favicon-32.png", 32)
    export(fav, ASSETS / "favicon-180.png", 180)
    print(
        "\n".join(
            str(p.relative_to(ROOT))
            for p in sorted(ASSETS.glob("*logo*")) + sorted(ASSETS.glob("favicon*"))
        )
    )


if __name__ == "__main__":
    main()
