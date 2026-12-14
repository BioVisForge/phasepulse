"""Measure GIF encoding paths on identical PhasePulse frames (measurement only; no product change).

    uv run python docs/reports/round-05/gif_streaming_measure.py out/round-05/gif

A  Pillow (current product path; the 300-frame cap is bypassed here by calling GifSink directly)
B  ffmpeg GIF, streaming: one fixed palette (from the final frame, as Pillow uses) via paletteuse
C  ffmpeg palettegen+paletteuse in one command (common recipe; palettegen needs the whole stream)

Each case runs in a fresh process. Python peak RSS = RUSAGE_SELF; ffmpeg peak RSS = RUSAGE_CHILDREN
of that process after ffmpeg exits.
"""

from __future__ import annotations

import hashlib
import json
import platform
import statistics
import subprocess
import sys
from pathlib import Path

WORKER = r"""
import json, resource, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
from phasepulse import read_csv
from phasepulse.animation import frame_states, plan_frames, render_frames, _final_frame
from phasepulse.encode import GifSink
from phasepulse.geometry import prepare
from phasepulse.render import PhaseScene

method, n, out = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
ts = read_csv("examples/phase_orbit.csv", trajectory="trajectory", time_unit="s")
geom = prepare(ts, ("x", "y"))
plan = plan_frames(ts, fps=20.0, n_frames=n)
scene = PhaseScene(ts, geom, head=True, time_label=True, dpi=120)
t0 = time.perf_counter()
ref = _final_frame(ts, geom, plan, None, scene)
pal = Image.fromarray(np.ascontiguousarray(ref[..., :3])).quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
frames = render_frames(scene, frame_states(ts, geom, plan), time_unit="s")
h, w = ref.shape[:2]
if method == "pillow":
    sink = GifSink(out, plan.fps, ref)
    for f in frames:
        sink.write(f)
    sink.close()
else:
    raw = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
           "-s", f"{w}x{h}", "-framerate", "20", "-i", "-"]
    if method == "ffmpeg_fixed_palette":
        palpng = out.with_suffix(".palette.png")
        # 256-entry palette image (16x16), the same palette Pillow quantises to.
        pal_rgb = np.array(pal.getpalette()[: 256 * 3], dtype=np.uint8).reshape(16, 16, 3)
        Image.fromarray(pal_rgb).save(palpng)
        cmd = raw + ["-i", str(palpng), "-lavfi", "[0:v][1:v]paletteuse=dither=none", "-loop", "0",
                     "-fflags", "+bitexact", "-f", "gif", str(out)]
    else:  # ffmpeg_palettegen
        cmd = raw + ["-lavfi", "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none",
                     "-loop", "0", "-fflags", "+bitexact", "-f", "gif", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames:
        proc.stdin.write(np.ascontiguousarray(f).tobytes())
    proc.stdin.close()
    assert proc.wait() == 0
wall = time.perf_counter() - t0
print(json.dumps({"wall_s": wall,
                  "python_peak_rss_MiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
                  "ffmpeg_peak_rss_MiB": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024 if method != "pillow" else None}))
"""


def run(method: str, n: int, out: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, "-c", WORKER, method, str(n), str(out)],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout.strip().splitlines()[-1])


def frames_of(path: Path) -> list:
    import numpy as np
    from PIL import Image

    with Image.open(path) as im:
        out = []
        for k in range(im.n_frames):
            im.seek(k)
            out.append(np.asarray(im.convert("RGB"), dtype=np.int16))
        return out


def main(outdir: Path) -> None:
    import numpy as np

    outdir.mkdir(parents=True, exist_ok=True)
    methods = ("pillow", "ffmpeg_fixed_palette", "ffmpeg_palettegen")
    results: dict = {"machine": {"python": sys.version.split()[0], "platform": platform.platform(),
                                 "ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]},
                     "frame_size": "720x600 (6x5 in at 120 dpi)", "cases": {}}  # fmt: skip
    for n in (100, 300, 600):
        for m in methods:
            runs = [run(m, n, outdir / f"{m}_{n}_{r}.gif") for r in range(3 if n == 300 else 1)]
            first = outdir / f"{m}_{n}_0.gif"
            entry = {
                "runs": len(runs),
                "wall_s_median": statistics.median(r["wall_s"] for r in runs),
                "wall_s_min_max": [min(r["wall_s"] for r in runs), max(r["wall_s"] for r in runs)],
                "python_peak_rss_MiB": [round(r["python_peak_rss_MiB"], 1) for r in runs],
                "ffmpeg_peak_rss_MiB": [None if r["ffmpeg_peak_rss_MiB"] is None else round(r["ffmpeg_peak_rss_MiB"], 1) for r in runs],
                "file_bytes": first.stat().st_size,
                "identical_bytes_across_runs": len({hashlib.sha256((outdir / f"{m}_{n}_{r}.gif").read_bytes()).hexdigest() for r in range(len(runs))}) == 1,
            }  # fmt: skip
            results["cases"][f"{m}_{n}"] = entry
            print(m, n, json.dumps(entry), flush=True)
    # Pixel comparison against the Pillow output at 300 frames.
    ref = frames_of(outdir / "pillow_300_0.gif")
    for m in methods[1:]:
        other = frames_of(outdir / f"{m}_300_0.gif")
        diff = [np.abs(a - b) for a, b in zip(ref, other, strict=False)]
        results["cases"][f"{m}_300"]["frames_in_file"] = len(other)
        results["cases"][f"{m}_300"]["vs_pillow"] = {
            "max_abs_diff": int(max(int(d.max()) for d in diff)),
            "fraction_pixels_differing": float(
                np.mean([np.any(d > 0, axis=2).mean() for d in diff])
            ),
        }
    results["cases"]["pillow_300"]["frames_in_file"] = len(ref)
    (Path(__file__).parent / "gif_streaming_results.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )
    print(json.dumps(results["cases"], indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "out/round-05/gif"))
