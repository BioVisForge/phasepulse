# Milestone 1 progress report: core, 3D, and inputs

**Date:** 2026-11-22 · **Branch:** `feat/v0.1-core` · builds on `slice-01-csv-to-svg.md`.

## Delivered in this session after slice 1

| Slice | What | Status |
|---|---|---|
| S2 | 3D static portraits (`axes=(x, y, z)`, CLI `--z/--elev/--azim`), fixed camera recorded in metadata, gap splitting in 3D | **tested**; PNG inspected |
| S3 | `from_trajectories` (ragged), `from_dense`, `read_npz`, `from_pandas`, `from_xarray`, `from_scipy`, `from_jax`, plus Julia and Rust CSV exporters | **tested**: pandas 3.1.1, xarray 2026.9.0 and SciPy 1.18.1 with real objects; Julia 1.13.3 and Rust exporters executed; JAX **stub only** |

## Gates (executed)

`cargo fmt --check` PASS · `cargo clippy --all-targets --all-features -D warnings` PASS · `cargo test`
28 passed · `ruff check` PASS · `mypy --strict src` PASS (13 files) · `pytest` 150 passed, coverage
97.7 % · optional libraries are not imported by `import phasepulse` (subprocess test).

## Defects found and fixed

- 3D tick labels overlapped (9 labels on the x axis at 7×5 in). Fixed with `MaxNLocator(5)` and pinned
  by `test_3d_tick_labels_are_sparse_enough_to_read`.
- Exporter test expectation was wrong (expected v(0) = 0; the analytic v(0) is −0.1). The data was
  correct and the test was fixed. Both exporters really ran.

## Inspected artifacts

- `phase_orbit.csv` with x, y, z selected, in 3D: both trajectories start at (1, 0, 0); ticks are readable.
- Julia, Rust and SciPy exports overlaid in one ragged set: the Rust NaN gap is not bridged; the
  irregular SciPy samples are not interpolated; the SciPy start marker is the first sample, not y₀,
  because `t_eval` omitted t = 0. This is documented in `docs/file-exchange.md`.

## Known limitations (in addition to the slice-1 list)

- `mplot3d` depth-sorts whole collections, not segments. Crossing 3D trajectories can be drawn in the
  wrong front/back order. Documented in the `render_static` docstring.
- Identical overlapping trajectories hide each other; the later one is drawn on top.
- xarray datetime time coordinates are rejected with conversion guidance (not supported yet).
- The JAX adapter has not been run with real JAX.
- Still open from `PROMPTS/01`: a precise Rust time cursor for first/last/between samples (S4), a
  documented raw/full-fidelity mode (moot until decimation exists in S7), and the numeric-limits
  fixtures for animation.
