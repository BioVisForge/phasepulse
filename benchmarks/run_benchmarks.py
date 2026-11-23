"""Stage-by-stage benchmarks (references/PERFORMANCE_PROTOCOL.md).

    uv run maturin develop --release --uv
    uv run python benchmarks/run_benchmarks.py out/bench docs/reports/round-05/benchmarks.json

Each (dataset, mode) runs in a fresh process so its peak RSS is its own. Every timed stage gets one
warm-up run and REPEATS timed runs; median, min and max are reported. Nothing here is compared with
another tool, so no speedup is claimed.
"""

from __future__ import annotations

import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPEATS = 3
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def timed(fn: Callable[[], Any], repeats: int = REPEATS) -> tuple[dict[str, Any], Any]:
    """Warm up once, then time ``repeats`` runs."""
    result = fn()
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = fn()
        samples.append(time.perf_counter() - t0)
    return {
        "median_s": statistics.median(samples),
        "min_s": min(samples),
        "max_s": max(samples),
        "repeats": repeats,
        "warmup": 1,
    }, result


def write_inputs(name: str, outdir: Path) -> dict[str, Any]:
    """Write <name>.csv and <name>.npz once (not timed); return their sizes."""
    import numpy as np
    import pandas as pd

    sys.path.insert(0, str(HERE))
    from datasets import DATASETS

    csv, npz = outdir / f"{name}.csv", outdir / f"{name}.npz"
    if not (csv.exists() and npz.exists()):
        ids, times, values = DATASETS[name]()
        n_states = values[0].shape[1]
        states = ["x", "y", "z"][:n_states]
        lengths = [len(t) for t in times]
        frame = pd.DataFrame(np.concatenate(values), columns=states)
        frame.insert(0, "time", np.concatenate(times))
        frame.insert(0, "trajectory", np.repeat(ids, lengths))
        frame.to_csv(csv, index=False, float_format="%.17g")  # NaN -> empty cell (a missing token)
        np.savez(
            npz,
            time=np.concatenate(times),
            values=np.concatenate(values),
            state_names=np.array(states),
            offsets=np.concatenate([[0], np.cumsum(lengths)]),
            trajectory_ids=np.array(ids),
        )
    return {"csv_bytes": csv.stat().st_size, "npz_bytes": npz.stat().st_size}


def worker(name: str, mode: str, outdir: Path) -> dict[str, Any]:
    """Run one mode for one dataset inside this (fresh) process."""
    import numpy as np

    from phasepulse import _core, animate_phase, read_csv, read_npz
    from phasepulse.geometry import prepare
    from phasepulse.render import PhaseScene, save_figure
    from phasepulse.timeline import sample_cursor

    csv, npz = outdir / f"{name}.csv", outdir / f"{name}.npz"
    stages: dict[str, Any] = {}
    out: dict[str, Any] = {"stages": stages}
    if mode == "native_huge":
        return _native_huge(out, stages)
    if mode == "ingest":
        stages["csv_read_csv_total"], ts = timed(lambda: read_csv(csv, trajectory="trajectory"))
        stages["npz_read_npz_total"], ts = timed(lambda: read_npz(npz))
        stages["validate_time_rust"], _ = timed(lambda: _core.validate_time(ts.time, ts.offsets))
        out["n_samples"], out["n_trajectories"] = ts.n_samples, ts.n_trajectories
    else:
        ts = read_npz(npz)
        geom = prepare(ts, ("x", "y"))
        if mode == "static":
            stages["prepare_geometry_rust"], _ = timed(
                lambda: _core.prepare_geometry(ts.values, ts.offsets, [0, 1])
            )
            t_mid = float(np.median(ts.time))
            stages["sample_cursor_rust_100_times"], _ = timed(
                lambda: sample_cursor(ts, np.linspace(ts.time.min(), ts.time.max(), 100))
            )
            hi = (ts.offsets[:-1] + sample_cursor(ts, [t_mid])[0] + 1).astype(np.int64)
            lo = ts.offsets[:-1].astype(np.int64)
            raw = geom.raw
            stages["clip_segments_rust_one_frame"], _ = timed(
                lambda: _core.clip_segments(raw.start, raw.stop, raw.trajectory, lo, hi)
            )
            segs = [(a, b) for a, b in zip(raw.start.tolist(), raw.stop.tolist(), strict=True)]
            cols = list(geom.columns)
            stages["renderer_column_copies_python"], polys = timed(
                lambda: [ts.values[a:b][:, cols] for a, b in segs if b - a > 1]
            )
            out["renderer_copy_bytes"] = int(sum(p.nbytes for p in polys))
            stages["scene_build_matplotlib"], scene = timed(lambda: PhaseScene(ts, geom, dpi=120))
            png = outdir / f"{name}.png"
            stages["render_png_agg"], _ = timed(lambda: save_figure(scene.figure, png))
            out["png_bytes"] = png.stat().st_size
            if ts.n_samples <= 2_000_000:
                svg = outdir / f"{name}.svg"
                stages["render_svg"], _ = timed(lambda: save_figure(scene.figure, svg))
                out["svg_bytes"] = svg.stat().st_size
            else:
                out["svg_skipped"] = f"{ts.n_samples} samples: SVG would hold every vertex as text"
        elif mode == "animate":
            frames = 20 if ts.n_samples <= 2_000_000 else 5
            mp4 = outdir / f"{name}.mp4"
            stages[f"animate_mp4_{frames}_frames_total"], _ = timed(
                lambda: animate_phase(ts, output=mp4, n_frames=frames, metadata=False)
            )
            out["frames"] = frames
            out["fps_rendered_median"] = (
                frames / stages[f"animate_mp4_{frames}_frames_total"]["median_s"]
            )
            out["mp4_bytes"] = mp4.stat().st_size
    return _finish(out)


def _vmhwm_mib() -> float:
    """This process's own peak RSS (VmHWM resets at exec, unlike ru_maxrss which also counts the
    forking parent's pages)."""
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1]) / 1024
    raise RuntimeError("VmHWM not available")


def _finish(out: dict[str, Any]) -> dict[str, Any]:
    out["peak_rss_MiB_self"] = _vmhwm_mib()
    # ffmpeg (if any): ru_maxrss of children includes this process's pages at fork time, so it is
    # only an upper bound on ffmpeg's own peak.
    out["peak_rss_MiB_children_upper_bound"] = (
        resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
    )
    return out


def _native_huge(out: dict[str, Any], stages: dict[str, Any]) -> dict[str, Any]:
    """>= 1e8 scalars held in memory; native stages only (no out-of-core path exists)."""
    import numpy as np

    from phasepulse import TrajectorySet, _core
    from phasepulse.timeline import sample_cursor

    sys.path.insert(0, str(HERE))
    from datasets import huge_native

    ids, times, values = huge_native()
    stages["from_trajectories_concat_copy"], ts = timed(
        lambda: TrajectorySet.from_trajectories(
            list(zip(ids, times, values, strict=True)), states=["x", "y", "z"]
        )
    )
    stages["validate_time_rust"], _ = timed(lambda: _core.validate_time(ts.time, ts.offsets))
    stages["prepare_geometry_rust"], _ = timed(
        lambda: _core.prepare_geometry(ts.values, ts.offsets, [0, 1, 2])
    )
    stages["sample_cursor_rust_100_times"], _ = timed(
        lambda: sample_cursor(ts, np.linspace(0, 60, 100))
    )
    out["n_scalars"] = int(ts.values.size + ts.time.size)
    return _finish(out)


def machine() -> dict[str, Any]:
    """Host and version facts for the report."""
    import matplotlib
    import numpy
    import PIL

    import phasepulse

    cpu = next(
        (line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),
        platform.processor(),
    )  # fmt: skip
    mem = next(
        line
        for line in Path("/proc/meminfo").read_text().splitlines()
        if line.startswith("MemTotal")
    )
    rustc = subprocess.run(["rustc", "--version"], capture_output=True, text=True).stdout.strip()
    ffmpeg = subprocess.run(
        ["ffmpeg", "-version"], capture_output=True, text=True
    ).stdout.splitlines()[0]
    return {
        "cpu": cpu,
        "logical_cpus": os.cpu_count(),
        "memory": mem.split(":", 1)[1].strip(),
        "os": platform.platform(),
        "python": sys.version.split()[0],
        "numpy": numpy.__version__,
        "matplotlib": matplotlib.__version__,
        "pillow": PIL.__version__,
        "phasepulse": phasepulse.__version__,
        "rustc": rustc,
        "ffmpeg": ffmpeg,
        "rust_build": "release (maturin develop --release)",
        "threads": "single-threaded kernels; NumPy/Matplotlib defaults",
    }


def main() -> None:
    outdir = Path(sys.argv[1])
    report_path = Path(sys.argv[2])
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    outdir.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(HERE))
    from datasets import DATASETS, SEEDS

    report: dict[str, Any] = json.loads(report_path.read_text()) if report_path.exists() else {}
    report["machine"] = machine()
    report["seeds"] = SEEDS
    report.setdefault("cases", {})
    for name in DATASETS:
        if only and name not in only:
            continue
        case = report["cases"].setdefault(name, {})
        case["inputs"] = write_inputs(name, outdir)
        for mode in ("ingest", "static", "animate"):
            proc = subprocess.run(
                [sys.executable, __file__, "--worker", name, mode, str(outdir)],
                capture_output=True, text=True, cwd=ROOT,
            )  # fmt: skip
            if proc.returncode != 0:
                case[mode] = {"error": proc.stderr.strip()[-2000:]}
            else:
                case[mode] = json.loads(proc.stdout.strip().splitlines()[-1])
            print(name, mode, json.dumps(case[mode])[:300], flush=True)
            report_path.write_text(json.dumps(report, indent=2) + "\n")
    if not only or "huge_native" in only:
        proc = subprocess.run(
            [sys.executable, __file__, "--worker", "huge_native", "native_huge", str(outdir)],
            capture_output=True, text=True, cwd=ROOT,
        )  # fmt: skip
        report["cases"]["huge_native"] = (
            json.loads(proc.stdout.strip().splitlines()[-1])
            if proc.returncode == 0
            else {"error": proc.stderr[-2000:]}
        )
        report["cases"]["huge_native"]["note"] = (
            "PhasePulse has no out-of-core path. This case holds 1e8 scalars in memory and times "
            "only native stages; nothing is rendered."
        )
        print("huge_native", json.dumps(report["cases"]["huge_native"])[:300], flush=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        print(json.dumps(worker(sys.argv[2], sys.argv[3], Path(sys.argv[4]))))
    else:
        main()
