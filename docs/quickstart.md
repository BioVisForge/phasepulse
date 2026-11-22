# Quickstart

The commands below use the example files in `examples/` and were run as written.

## Command line

```bash
phasepulse validate examples/phase_with_gaps.csv --trajectory-id trajectory
phasepulse plot examples/phase_orbit.csv --x x --y y --trajectory-id trajectory \
    --unit x=a.u. --unit y=a.u. -o orbit.svg
phasepulse plot examples/phase_orbit.csv --x x --y y --z z --trajectory-id trajectory -o orbit3d.png
phasepulse animate examples/phase_orbit.csv --trajectory-id trajectory --time-unit s \
    --fps 10 --duration 4 -o orbit.gif
```

`plot` and `animate` print a JSON summary built from the same data as the metadata sidecar.

## Python

```python
import numpy as np
from phasepulse import TrajectorySet, animate_phase, plot_phase

t = np.linspace(0.0, 20.0, 2_000)
values = np.column_stack([np.cos(t) * np.exp(-0.05 * t), np.sin(t) * np.exp(-0.05 * t)])
ts = TrajectorySet.from_arrays(values, time=t, states=["x", "y"], time_unit="s")

plot_phase(ts, axes=("x", "y"), output="spiral.svg")
result = animate_phase(ts, axes=("x", "y"), output="spiral.gif", fps=20, duration=3)
print(result.to_dict()["n_frames"])  # 60
```
