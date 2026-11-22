# Round 2 report: review fixes and the Rust time cursor

**Date:** 2026-11-22 · **Branch:** `feat/v0.1-core` (not pushed) · Order follows the user's list.

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | `path.simplify=False` | **Real defect, fixed.** A 2000-sample test wrote only 17/700 and 45/1295 vertices to SVG in 2D (6/20 in 3D). The flag is fixed when a `Path` is created, so it is now active while artists are built *and* saved. Metadata records `render.path_simplify: false`. | `tests/test_fidelity.py` (vertex count = drawn samples per segment, 2D and 3D) |
| 2 | Real-JAX CI job | **Real defect found and fixed.** The first real CPU JAX run (jax 0.12.1) failed 3/3: `from_arrays(copy=False)` used NumPy 2's "never copy" semantics and rejected float32 input. Fixed; now 3/3 pass locally against a clean-venv wheel. The optional workflow `.github/workflows/jax-optional.yml` has **not run** (YAML parsed locally; `actionlint` not installed). JAX is marked **experimental** in ADR 0002. | `tests/test_jax_real.py`, `test_from_arrays_without_copy_still_converts_dtype` |
| 3 | 3D depth sorting | `render.depth_sorting = "per-trajectory (approximate)"` in 3D (`null` in 2D). Crossing-curves case added. Measured: mplot3d orders each trajectory by its **nearest** point (not its mean). A strict xfail reproduces the farther curve being drawn on top at a crossing. Not fixed, as instructed. | `tests/test_render3d.py::test_3d_crossing_shows_the_nearer_curve` (XFAIL, strict) |
| 4 | Backward time → exit 2 | Already rejected by the Rust validator; now pinned for `plot` and `validate`. The tests passed on first run (existing behaviour, not new). | `tests/test_cli.py::test_cli_backward_time_within_trajectory_exits_2` |
| 5 | Metadata | Per trajectory `start_marker`/`end_marker` = `{sample, time, file_line}`; `render.matplotlib_version`; `render.font` = `{family, file (name only), size_pt}`. Observed: DejaVu Sans, `DejaVuSans.ttf`, 10 pt, Matplotlib 3.11.2. | `tests/test_api.py` |
| 6 | ADR 0003 | Rewritten to say what Rust does today (two kernels), that CSV parsing is pure Python, and where copies happen. **Corrected my earlier false claim** that renderers draw "views": `values[a:b][:, cols]` copies. | `docs/decisions/0003-architecture.md` |
| 7 | Rust time cursor | `temporal::time_cursor` (binary search per (τ, trajectory), one FFI call for all) → `phasepulse.timeline.sample_cursor(ts, times)` → `int64[len(times), n_traj]`. Golden cases: before the first sample (incl. the float just below it), exactly at first/interior/last, between, after the end, ragged disjoint ranges, unsorted τ, near-identical 1e-300 times, non-finite τ, bad offsets; proptest against a linear scan; Python oracle `np.searchsorted(side="right") - 1`. | `rust/src/temporal.rs`, `tests/test_timeline.py` |

Brand decisions recorded in `docs/decisions/brand-audit.md` §4: flat logo, Okabe–Ito data colours
kept separate from the (later) brand palette, and sibling badge fixes plus a trademark check required
before anything goes public (roadmap #28).

## Gates (executed on the final tree)

`cargo fmt --check` PASS · `cargo clippy --all-targets --all-features -D warnings` PASS · `cargo test`
40 passed · `ruff check` + `ruff format --check` PASS · `mypy --strict` PASS (14 files) · `pytest` 169
passed, 1 skipped (real JAX not installed in the dev env), 1 xfailed (documented 3D limitation),
coverage 97.6 %.

## Not done yet

The time cursor is a building block only. Windowed segments (segments clipped at the cursor), the
frame-time ↔ physical-time mapping, and `animate_phase` come next (`PROMPTS/02`).
