"""Reproduce the round-03 animation evidence (run from the repository root).

    uv run python docs/reports/round-03/make_evidence.py out/round-03

Writes animations to the given directory, decodes first/middle/last frames from the written files,
saves a montage PNG next to this script, and prints peak-RSS measurements as JSON.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from PIL import Image

HERE = Path(__file__).resolve().parent


def gif_frames(path: Path, picks: list[int]) -> list[np.ndarray]:
    """Decode selected frames from a written GIF."""
    with Image.open(path) as im:
        out = []
        for k in picks:
            im.seek(k)
            out.append(np.asarray(im.convert("RGB")))
        return out


def mp4_frames(path: Path, picks: list[int]) -> list[np.ndarray]:
    """Decode selected frames from a written MP4 with ffmpeg."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True,
    ).stdout.strip().split(",")  # fmt: skip
    w, h = int(probe[0]), int(probe[1])
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True,
    ).stdout  # fmt: skip
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w, 3)
    return [frames[k] for k in picks]


def main(outdir: Path) -> None:
    """Render, decode, montage and measure."""
    from phasepulse import animate_phase

    outdir.mkdir(parents=True, exist_ok=True)
    jobs = [
        (
            "orbit_2d.gif",
            dict(
                data="examples/phase_orbit.csv",
                axes=("x", "y"),
                trajectory="trajectory",
                time_unit="s",
                fps=10.0,
                n_frames=41,
                equal_aspect=True,
            ),
        ),
        (
            "gaps_2d.mp4",
            dict(
                data="examples/phase_with_gaps.csv",
                axes=("x", "y"),
                trajectory="trajectory",
                fps=10.0,
                n_frames=41,
            ),
        ),
        (
            "orbit_3d.gif",
            dict(
                data="examples/phase_orbit.csv",
                axes=("x", "y", "z"),
                trajectory="trajectory",
                fps=10.0,
                n_frames=41,
                trail=4.0,
            ),
        ),
    ]
    rows = []
    for name, kwargs in jobs:
        data = kwargs.pop("data")
        result = animate_phase(data, output=outdir / name, dpi=80, **kwargs)
        n = result.metadata["animation"]["n_frames"]
        picks = [0, n // 2, n - 1]
        frames = (gif_frames if name.endswith(".gif") else mp4_frames)(outdir / name, picks)
        times = [result.metadata["animation"]["frame_times"][k] for k in picks]
        rows.append((name, frames, times, result.metadata["animation"]["cursor"]))
    fig = Figure(figsize=(15, 4.2 * len(rows)), dpi=70, layout="constrained")
    axs = fig.subplots(len(rows), 3)
    for r, (name, frames, times, cursor) in enumerate(rows):
        for c, (frame, t, key) in enumerate(
            zip(frames, times, ("first", "middle", "last"), strict=True)
        ):
            axs[r, c].imshow(frame)
            axs[r, c].set_axis_off()
            axs[r, c].set_title(
                f"{name} {key} frame, t={t:.4g}, cursor={cursor[key]['cursor']}", fontsize=9
            )
    fig.savefig(HERE / "frames_first_middle_last.png")

    # Peak RSS vs frame count (separate processes; same figure size; GIF buffers frames, MP4 streams).
    rss = {}
    for fmt in ("gif", "mp4"):
        for n in (25, 100, 400):
            code = (
                "from phasepulse import animate_phase;"
                f"animate_phase('examples/phase_orbit.csv', trajectory='trajectory', output='{outdir}/rss.{fmt}',"
                f" n_frames={n}, dpi=100, metadata=False)"
            )
            # A fresh interpreter per measurement so each maxrss is its own.
            out = subprocess.run(
                [sys.executable, "-c", "import resource,subprocess,sys;"
                 f"subprocess.run([sys.executable,'-c',{code!r}],check=True);"
                 "print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)"],
                capture_output=True, text=True, check=True,
            )  # fmt: skip
            rss[f"{fmt}_{n}_frames_MiB"] = round(int(out.stdout.strip()) / 1024, 1)
    print(json.dumps(rss, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "out/round-03"))
