# Python API reference

Every public name of the `phasepulse` package (`phasepulse.__all__`), generated from the docstrings
with mkdocstrings. `tests/test_api_reference.py` fails if a public name is missing from this page.
The examples on this page are executed by `tests/test_docs_examples.py`.

## Plotting and animation

```python
import numpy as np
from phasepulse import TrajectorySet, animate_phase, plot_phase

t = np.linspace(0.0, 6.0, 300)
ts = TrajectorySet.from_arrays(np.column_stack([np.cos(t), np.sin(t)]), time=t, states=["x", "y"])
figure = plot_phase(ts, axes=("x", "y"), output="api_orbit.png")
movie = animate_phase(ts, axes=("x", "y"), output="api_orbit.gif", n_frames=10)
print(figure.to_dict()["transformations"]["decimation"], movie.to_dict()["n_frames"])  # none 10
```

::: phasepulse.plot_phase

::: phasepulse.animate_phase

::: phasepulse.PlotResult

::: phasepulse.AnimationResult

::: phasepulse.validate_trajectories

## Data model

```python
import numpy as np
from phasepulse import TrajectorySet

ragged = TrajectorySet.from_trajectories(
    [("a", [0.0, 0.5, 2.0], np.zeros((3, 2))), ("b", [10.0, 11.0], np.ones((2, 2)))],
    states=["x", "y"],
)
print(ragged.n_trajectories, ragged.trajectory_slice(1))  # 2 slice(3, 5, None)
```

::: phasepulse.TrajectorySet

## Readers and adapters

```python
from phasepulse import read_csv, validate_trajectories

ts = read_csv("examples/phase_with_gaps.csv", trajectory="trajectory")
report = validate_trajectories("examples/phase_with_gaps.csv", trajectory="trajectory")
print(ts.n_samples, report["trajectories"][0]["nonfinite"])  # 21 {'x': 3, 'y': 0}
```

::: phasepulse.read_csv

::: phasepulse.read_npz

::: phasepulse.from_pandas

::: phasepulse.from_xarray

::: phasepulse.from_scipy

::: phasepulse.from_jax

## Errors and warnings

```python
from phasepulse import InputError, PhasePulseError, TimeOrderError, read_csv
from pathlib import Path

Path("bad.csv").write_text("time,x\n0,1\n0,2\n")
try:
    read_csv("bad.csv")
except TimeOrderError as error:
    assert isinstance(error, InputError) and isinstance(error, PhasePulseError)
    print(error)  # ... t=0 repeats the previous time ...
```

::: phasepulse.PhasePulseError

::: phasepulse.InputError

::: phasepulse.TimeOrderError

::: phasepulse.StateSelectionError

::: phasepulse.RenderError

::: phasepulse.OutputError

::: phasepulse.EncoderNotFoundError

::: phasepulse.OptionalDependencyError

::: phasepulse.PhasePulseWarning

## Version

`phasepulse.__version__` is the installed package version, as a string (for example `"0.1.0.dev0"`).
