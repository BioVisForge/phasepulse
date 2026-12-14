# Performance

All numbers were **measured on one host** and are not guarantees:
AMD EPYC 7451 24-Core Processor (96 logical CPUs), Linux-7.0.0-43-generic-x86_64-with-glibc2.43, Python 3.12.10, NumPy 2.5.5,
Matplotlib 3.11.2, release build of the Rust extension. Each value is the median of 3 runs
after 1 warm-up. Full data, method and spread: `reports/round-05/`.

## Input format matters most

| dataset (trajectories × samples × states) | CSV size | `read_csv` | `read_csv` peak memory | `read_npz` | PNG render |
|---|---|---|---|---|---|
| small (3 × 100 × 2) | 0.0 MB | 0.00 s | 75 MiB | 0.00 s | 0.10 s |
| medium (100 × 10,000 × 3) | 83.8 MB | 5.64 s | 320 MiB | 0.10 s | 0.67 s |
| large (1,000 × 10,000 × 3) | 848.5 MB | 62.68 s | 2,086 MiB | 1.22 s | 5.75 s |
| ragged (200 ragged, 10–20,000) | 159.2 MB | 10.91 s | 503 MiB | 0.19 s | 1.46 s |
| worst (10 × 100,000 × 3, gaps, loops) | 81.6 MB | 5.55 s | 319 MiB | 0.10 s | 5.97 s |

The CSV reader is pure Python and is the slowest stage by far: about 50× slower than reading the
same data from NPZ. The Rust stages (validation, gap segmentation, time cursor, clipping) take
milliseconds even for 30 million coordinates. Matplotlib rendering is the next largest cost.

**For large data, use NPZ or xarray instead of CSV.** Convert once:

```python
import numpy as np
from phasepulse import read_csv, read_npz

ts = read_csv("examples/phase_orbit.csv", trajectory="trajectory")
np.savez(
    "orbit.npz",
    time=ts.time,
    values=ts.values,
    state_names=np.array(ts.states),
    offsets=ts.offsets,
    trajectory_ids=np.array(ts.ids),
)
again = read_npz("orbit.npz")
assert again.n_samples == ts.n_samples and again.ids == ts.ids
```

or keep the data in an `xarray.DataArray` (needs `pip install 'phasepulse[xarray]'`):

```python
import numpy as np
import xarray as xr
from phasepulse import from_xarray, plot_phase

t = np.linspace(0.0, 10.0, 1_000)
da = xr.DataArray(
    np.stack([np.cos(t), np.sin(t)], axis=1),
    dims=("time", "state"),
    coords={"time": ("time", t, {"units": "s"}), "state": ["x", "y"]},
)
plot_phase(from_xarray(da), axes=("x", "y"), output="xarray_orbit.svg")
```

A faster CSV reader is planned for after the first release; it is not part of v0.1.

## Animations

Throughput depends on how many vertices are drawn per frame: 13.6 frames/s for the small dataset,
2.7 for medium and 0.25 for large (1,000 trajectories × 10,000 samples). With ffmpeg, frames stream
to the encoder one at a time, so memory does not grow with the number of frames. Without ffmpeg,
GIF output falls back to Pillow, which keeps every frame (about 337 MiB at 300 frames of 720×600)
and is capped at 300 frames.

## Opt-in decimation

`decimate="rdp"` reduces the number of drawn vertices of 2D portraits within a pixel tolerance (see
[Decimation](decimation.md)). Its effect on render time has not been benchmarked yet.

## No out-of-core mode

Data must fit in memory. The largest case measured, 1.3 × 10⁸ scalars held in memory, ran the native
stages in under 1 s each, with a 2.9 GB peak; nothing was rendered.
