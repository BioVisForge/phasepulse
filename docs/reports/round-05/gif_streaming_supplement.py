"""Supplement to gif_streaming_measure.py (measurement only).

1. ffmpeg's own peak memory via /proc/<pid>/status VmHWM (reset at exec, so unlike ru_maxrss it does
   not include the forking Python process), sampled after every frame and just before exit.
2. Encoding fidelity against the frames PhasePulse rendered (not against another encoder).

    uv run python docs/reports/round-05/gif_streaming_supplement.py out/round-05/gif
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from phasepulse import read_csv
from phasepulse.animation import _final_frame, frame_states, plan_frames, render_frames
from phasepulse.geometry import prepare
from phasepulse.render import PhaseScene


def vmhwm_kib(pid: int) -> int:
    for line in Path(f"/proc/{pid}/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    return 0


def scene_and_plan(n: int):  # type: ignore[no-untyped-def]
    ts = read_csv("examples/phase_orbit.csv", trajectory="trajectory", time_unit="s")
    geom = prepare(ts, ("x", "y"))
    return (
        ts,
        geom,
        plan_frames(ts, fps=20.0, n_frames=n),
        PhaseScene(ts, geom, head=True, time_label=True, dpi=120),
    )


def ffmpeg_fixed_palette_vmhwm(n: int, out: Path) -> float:
    ts, geom, plan, scene = scene_and_plan(n)
    ref = _final_frame(ts, geom, plan, None, scene)
    pal = Image.fromarray(np.ascontiguousarray(ref[..., :3])).quantize(
        colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    )
    palpng = out.with_suffix(".palette.png")
    Image.fromarray(np.array(pal.getpalette()[: 256 * 3], dtype=np.uint8).reshape(16, 16, 3)).save(
        palpng
    )
    h, w = ref.shape[:2]
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}",
           "-framerate", "20", "-i", "-", "-i", str(palpng), "-lavfi", "[0:v][1:v]paletteuse=dither=none", "-loop", "0",
           "-fflags", "+bitexact", "-f", "gif", str(out)]  # fmt: skip
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    peak = 0
    for frame in render_frames(scene, frame_states(ts, geom, plan), time_unit="s"):
        proc.stdin.write(np.ascontiguousarray(frame).tobytes())  # type: ignore[union-attr]
        peak = max(peak, vmhwm_kib(proc.pid))
    proc.stdin.flush()  # type: ignore[union-attr]
    peak = max(peak, vmhwm_kib(proc.pid))
    proc.stdin.close()  # type: ignore[union-attr]
    assert proc.wait() == 0
    return peak / 1024


def fidelity(gif: Path, picks: list[int], n: int) -> dict[str, float]:
    ts, geom, plan, scene = scene_and_plan(n)
    source = {}
    for k, frame in enumerate(render_frames(scene, frame_states(ts, geom, plan), time_unit="s")):
        if k in picks:
            source[k] = frame[..., :3].astype(np.int16).copy()
    errs, exact = [], []
    with Image.open(gif) as im:
        for k in picks:
            im.seek(k)
            d = np.abs(np.asarray(im.convert("RGB"), dtype=np.int16) - source[k])
            errs.append(d)
            exact.append(float((d.max(axis=2) == 0).mean()))
    return {
        "frames_checked": picks,
        "max_abs_error": int(max(int(e.max()) for e in errs)),
        "mean_abs_error": float(np.mean([e.mean() for e in errs])),
        "fraction_pixels_exact": float(np.mean(exact)),
    }


def main(outdir: Path) -> None:
    result = {"ffmpeg_fixed_palette_vmhwm_MiB": {}, "fidelity_vs_rendered_frames_300": {}}
    for n, runs in ((100, 1), (300, 3), (600, 1)):
        result["ffmpeg_fixed_palette_vmhwm_MiB"][str(n)] = [
            round(ffmpeg_fixed_palette_vmhwm(n, outdir / f"hwm_{n}_{r}.gif"), 1)
            for r in range(runs)
        ]
        print(n, result["ffmpeg_fixed_palette_vmhwm_MiB"][str(n)], flush=True)
    for method in ("pillow", "ffmpeg_fixed_palette", "ffmpeg_palettegen"):
        result["fidelity_vs_rendered_frames_300"][method] = fidelity(
            outdir / f"{method}_300_0.gif", [0, 150, 299], 300
        )
        print(method, result["fidelity_vs_rendered_frames_300"][method], flush=True)
    (Path(__file__).parent / "gif_streaming_supplement.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "out/round-05/gif"))
