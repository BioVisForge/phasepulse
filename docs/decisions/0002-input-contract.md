# 0002 — Input contract

**Status:** accepted; CSV + arrays implemented in slice 1, other adapters scheduled in Milestone 1.
Refines `references/INPUT_CONTRACT.md`.

## Canonical in-memory model (`phasepulse.TrajectorySet`)

Ragged trajectories are stored **concatenated** (CSR-like), never padded:

```
time       float64[N]            all samples, trajectory-major, in observed order
values     float64[N, S]         C-contiguous; S = number of states
offsets    int64[T + 1]          trajectory j owns rows offsets[j]:offsets[j+1]
ids        tuple[str, ...]       length T, unique
states     tuple[str, ...]       length S, unique, non-empty
units      dict[str, str]        state → unit, only for states the user labelled
time_unit  str | None
source_row int64[N] | None       original 1-based file line (for error messages), CSV only
provenance dict                  source kind, path, sha256 of file bytes, adapter options
```

Why: one contiguous buffer crosses into Rust once per call regardless of trajectory count (no per-point
or per-trajectory FFI); ragged lengths and unaligned time grids are first-class; no fake observations.

Invariants checked at construction (Python for structure, Rust for per-sample numerics):
`T ≥ 1`, `offsets[0]=0`, `offsets[-1]=N`, non-decreasing offsets, every trajectory non-empty, `S ≥ 1`,
unique ids/states, unit keys ⊆ states, time finite and strictly increasing per trajectory (Rust).

## Adapters

| Source | Entry point | Contract | Milestone |
|---|---|---|---|
| CSV / TSV | `read_csv(path, time="time", trajectory=None, states=None, units=None, time_unit=None, delimiter=None)` | Header row required. `states=None` ⇒ every column except time/trajectory, in file order. TSV by `.tsv` suffix or explicit `delimiter`. Missing tokens per 0001. Errors name the line number and column. | **slice 1** |
| NumPy (single) | `TrajectorySet.from_arrays(values[n,S], time=t[n], states=[...])` | `states` required; no axis guessing — `values.shape[1]` must equal `len(states)` and `len(time)` must equal `values.shape[0]`; a transposed array gives an error suggesting `.T`. | **slice 1** |
| NumPy (dense batch) | `TrajectorySet.from_arrays(values[T,n,S], time=t[n] or t[T,n], states=..., ids=...)` | Fast path only; time shared or per-trajectory. | M1 |
| NumPy ragged | `TrajectorySet.from_trajectories([(id, t, values), ...], states=...)` | | M1 |
| NPZ | `read_npz(path)` with keys `time`, `values`, `state_names`, optional `offsets`, `trajectory_ids`, `units` | Missing required key ⇒ error listing present keys. | M1 |
| pandas | `from_pandas(df, time=..., trajectory=..., states=...)` long form | Same grouping semantics as CSV. Lazy import. | M1 |
| xarray | `from_xarray(da, time_dim="time", state_dim="state", trajectory_dim=None)` | Dims by name only; `units` from `attrs["units"]` of the time coord and from a `units` attr per state only when present. | M1 |
| SciPy | `from_scipy(result, states=..., id=...)` | `result.t` → time, `result.y.T` → values (SciPy is `[n_state, n_time]`). `result.sol` is never evaluated implicitly. Checks `result.success` and warns if False. Duck-typed: SciPy not imported. | M1 |
| JAX — **EXPERIMENTAL** | `from_jax(values, time, states=...)` | Calls `jax.device_get` explicitly; docs state this is a device→host copy that blocks on pending computation. JAX imported lazily. | M1 — experimental (see below) |
| Julia | documented recipe: `CSV.write` or `NPZ.npzwrite` from `DifferentialEquations` solution | No Julia runtime. Example file committed under `examples/`. | M1 (docs) |
| Rust | documented recipe: `csv` crate or `ndarray-npy` | No Rust simulation dependency. | M1 (docs) |
| Arrow/Parquet | optional `read_parquet` via pyarrow | Only if requested; not claimed. | deferred |

### JAX status: experimental

The JAX adapter stays **experimental** until the optional CI job `.github/workflows/jax-optional.yml`
(real CPU JAX, `tests/test_jax_real.py`) passes on GitHub Actions. That job has **not run yet**,
because nothing has been pushed.

Local evidence (2026-11-22, not CI): jax 0.12.1 CPU, Python 3.12, release wheel installed in a clean
venv: `pytest -m jax tests/test_jax_real.py` → 3 passed. The first run of these tests **failed**:
`from_jax` passed `copy=False` to NumPy 2's `np.array`, which refuses the float32 → float64
conversion every default JAX array needs. The earlier stub test used float64 input and could not
catch it. Fixed in `TrajectorySet.from_arrays` (copy only when needed) and pinned by
`test_from_arrays_without_copy_still_converts_dtype`.

## Selection

`select_states(axes)` takes 2 or 3 **state names** (or integer indices, resolved to names and recorded).
Unknown names ⇒ `StateSelectionError` listing available states; duplicate axes ⇒ error. Selection is
recorded in metadata.

## Error message standard

Every input error states: *what* is wrong, *where* (trajectory id, file line, column), and *how to fix
it*. Example (implemented):

```
TimeOrderError: trajectory 'orbit': time is not strictly increasing at sample 17 (file line 19):
t=1.2 follows t=1.5. PhasePulse never reorders samples. Sort the trajectory by time yourself, or
remove the duplicate/out-of-order row.
```
