# Scientific input contract (implementation target)

## Internal logical type

`Trajectory(id: str, time: 1D array, values: 2D [n_samples,n_state], state_names: unique str[], time_unit?: str, state_units?: str[], metadata?: mapping)`.

`TrajectorySet` may contain trajectories of different lengths and distinct time coordinates. Dense tensors `values[trajectory,time,state]` are supported as a fast path only when time alignment is well defined. Do not force padded arrays with fake observations.

* Valid: n_state >=2 for 2D, >=3 for 3D; 1D singleton time accepted for static point if clearly marked, but line animation requires >=2 observations; empty input rejected with targeted error.
* `time`: finite, strictly increasing per trajectory unless a nondefault explicit policy is chosen. Duplicates/unsorted input are not silently fixed.
* `values`: IEEE floats; NaN and inf have explicit gap/missing policy. Default is to split into finite runs, preserve missingness metadata and report counts.
* Axis projection: explicit `x`, `y`, optional `z` as state names/indices; options for transforms require provenance and inverse/units disclaimer. No default PCA/UMAP.
* State units: show exact supplied unit on axes; don't assume compatible units when drawing distances.
* Distinguish `data_time`, `frame_index`, `video_time_s`. `fps` controls encoded video frames per second, not model-time step.
* Interpolation: disabled by default. If users request continuous frame times between observations, document `hold`, `linear`, etc. and gap rules; never interpolate over missing segments.
* Camera: fixed view/limits by default across frames; optional explicitly controlled rotation.

## Input adapters (required / optional)

| Source | Required contract | Behavior |
|---|---|---|
| `np.ndarray` | `values[time,state]` and explicit `time` + state names, or `values[trajectory,time,state]` and explicit time | No unannounced axis inference. |
| pandas | Long form `trajectory,time,state_1,state_2,...`; small wide format may be explicitly supported | Group stable IDs, maintain order, strict time. |
| xarray | Named `time`, `state`, optional `trajectory` dimensions | Preserve coordinates/attrs/units when present. |
| CSV/TSV | At minimum `time,x,y` and optional `trajectory`, `z`, other state columns | CLI user maps columns; validate duplicates. |
| NPY/NPZ | Numeric arrays with explicit `time`, `state_names` supplied or embedded in NPZ | No inferred metadata. |
| SciPy `OdeResult` | `t[n_time]`, `y[n_state,n_time]` | Explicit transpose adapter; use `sol` only if user explicitly evaluates it. |
| JAX arrays | JAX outputs converted to host arrays under user's control | Warn about synchronization/device copy; JAX not a core dependency. |
| Julia | CSV, Parquet, Arrow, NPY (via external exporter) | No Julia runtime required. |
| Rust | CSV, Arrow/Parquet, NumPy, direct Python ndarray | No Rust simulation library required. |
| Experimental data | Irregular, partly missing time and state values | No interpolation by default. |

`Arrow/Parquet` and file-backed/streaming I/O are optional extensions unless performance requirements warrant them; don't claim shipped before tested. Build a reliable CSV + NumPy workflow first.

## Public API examples (target, not implemented)

```python
import numpy as np
from phasepulse import plot_phase, animate_phase

t = np.linspace(0, 20, 5000)
y = np.column_stack([np.cos(t), np.sin(t), np.exp(-t/10)])
plot_phase(y, time=t, states=["x", "y", "z"], axes=("x", "y"), output="orbit.svg")
animate_phase(y, time=t, states=["x", "y", "z"], axes=("x", "y", "z"), output="orbit.mp4")
```

CLI target:

```bash
phasepulse animate examples/phase_orbit.csv --time time --x x --y y \
  --trajectory-id trajectory --output orbit.mp4
phasepulse plot examples/phase_orbit.csv --time time --x x --y y --output orbit.svg
```

The API signature can be simplified after the user's end-to-end smoke test; keep docs synchronized with actual implementation.
