# Getting trajectories into PhasePulse

PhasePulse reads data that something else already computed. Every reader keeps sample order, keeps
each trajectory's own time grid and keeps NaN/inf as gaps. Nothing is interpolated or resampled.

| Producer | Call | Notes |
|---|---|---|
| CSV / TSV file | `read_csv(path, time="time", trajectory="id")` | Long form: one row per sample. Rows of different trajectories may be interleaved. |
| NumPy, one trajectory | `TrajectorySet.from_arrays(values, time=t, states=[...])` | `values[n_time, n_state]`. A transposed array is rejected with a hint. |
| NumPy, ragged | `TrajectorySet.from_trajectories([(id, t, values), ...], states=[...])` | Lengths and time grids are independent. |
| NumPy, dense | `TrajectorySet.from_dense(values, time=t, states=[...], ids=[...])` | `values[n_traj, n_time, n_state]`; `t[n_time]` or `t[n_traj, n_time]`. |
| `.npz` | `read_npz(path)` | Keys `time`, `values`, `state_names`; optional `offsets`, `trajectory_ids`, `units`, `time_unit`. Pickles are refused. |
| pandas | `from_pandas(df, time=..., trajectory=...)` | Needs `pip install 'phasepulse[pandas]'`. |
| xarray | `from_xarray(da, time_dim="time", state_dim="state", trajectory_dim=None)` | Dimensions are matched by name. Units come from `attrs["units"]` when present. Needs `phasepulse[xarray]`. |
| SciPy `solve_ivp` | `from_scipy(result, states=[...])` | Uses `result.t` and `result.y.T`. `result.sol` is never evaluated. A failed solve produces a warning. SciPy is not imported. |
| JAX | `from_jax(values, time=t, states=[...])` | Calls `jax.device_get`, an explicit device-to-host copy that blocks until the values are computed. Needs `phasepulse[jax]`. |
| Julia | write CSV, see `examples/julia/export_trajectory.jl` | Base Julia only. No Julia runtime is needed by PhasePulse. |
| Rust | write CSV, see `rust/examples/export_trajectory.rs` | `std` only. Run it with `cargo run --example export_trajectory -- out.csv`. |

The Julia and Rust examples are executed by the test suite (`tests/test_adapters.py`) when `julia`
or `cargo` is on `PATH`. The JAX adapter is tested against a stub `jax` module. It has not been run
with a real JAX installation.

**Start marker caveat.** The start marker sits on the first *sample*. If a solver's `t_eval` leaves
out the initial time, that sample is not the initial condition.
