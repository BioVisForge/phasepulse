---
name: trajectory-contract
description: Design or review PhasePulse trajectory ingestion, time semantics, state selection, missing-data gaps, JAX/SciPy/Julia/Rust adapters and scientific correctness tests.
---
# Trajectory ingestion and semantics

Read `references/INPUT_CONTRACT.md` first. Produce an input-contract design doc and tests before coding.

Canonical logical model: multiple trajectories with independent strictly increasing time arrays and labeled `n_samples × n_states` values per trajectory. Dense rectangular arrays are an optimization, not a restriction. `state_1`, `state_2` can be chosen explicitly; ambiguous layout is an error.

Validate: finite time; explicit nonfinite-coordinate policy; shape; monotonicity; identity uniqueness; dtype; selected state names; empty/singleton cases; units; time coordinate; unaligned/ragged trajectories.

Adapters: ndarray, xarray, pandas long-form, CSV/TSV, NPY/NPZ, SciPy `OdeResult` (`y` is states×time), JAX array via explicit host transfer, and Julia/Rust via CSV/Parquet/Arrow or NumPy export. Optional dependencies must be lazy and provide actionable errors.

Do **not** derive solver data, vector fields or physics; keep projection and interpolation opt-in and explicitly documented.

Prove correctness with tiny hand-constructed arrays and invariants. A plot existing is not proof its geometry follows the input.
