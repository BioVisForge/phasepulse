# Slice 1: CSV → SVG phase portrait — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `phasepulse plot examples/phase_orbit.csv --x x --y y --trajectory-id trajectory -o orbit.svg` produces a correct, deterministic SVG plus a metadata sidecar, with validation and segmentation done in Rust.

**Architecture:** CSV → `TrajectorySet` (contiguous float64 + offsets) → one Rust call validates time, one Rust call returns gap-split segment indices + bounds → Matplotlib `LineCollection` per trajectory → SVG + `*.svg.metadata.json`.

**Tech Stack:** Rust stable (1.95 local), PyO3 0.30 + numpy crate 0.30 (abi3-py311), maturin ≥1.9,<2, Python ≥3.11, numpy, matplotlib; uv; pytest, pytest-cov, ruff, mypy.

**Spec:** `docs/decisions/0001-scientific-specification.md`, `0002-input-contract.md`, `0003-architecture.md`.

## Global Constraints

- Core runtime deps: `numpy>=1.26`, `matplotlib>=3.8` only.
- Never reorder samples; never connect across nonfinite samples or trajectories (S1–S4).
- Time finite and strictly increasing per trajectory, else `TimeOrderError` with trajectory id, sample index, file line (S2).
- Units shown only when supplied: label `"{state} [{unit}]"` else `"{state}"` (S7).
- Metadata sidecar path: `<output>.metadata.json` (e.g. `orbit.svg.metadata.json`), keys include `package`, `version`.
- SVG byte-deterministic for identical input/options.
- One FFI call per operation; GIL released in Rust loops; no `unsafe`.
- Gates per slice: `cargo fmt --check`, `cargo clippy --all-targets --all-features -- -D warnings`, `cargo test`, `ruff check`, `mypy --strict src`, `pytest` (coverage ≥ 90 %), plus visual inspection of the SVG.

## Review Focus

1. CSV whose `time` column header is missing or misspelled → error listing available columns (Task 3 `test_missing_time_column_lists_columns`).
2. Trajectory rows interleaved in the CSV → grouped by id, file order kept, not sorted (Task 3 `test_interleaved_rows_grouped_in_file_order`).
3. Whole selected column NaN for one trajectory → nothing drawn for it, warning, metadata says 0 segments; other trajectories still plotted (Task 5 `test_all_nan_trajectory_warns_and_continues`).
4. Constant coordinate (zero range) → axis limits still valid, not a singular-limits crash (Task 2 Rust `bounds_constant_column`, Task 5 `test_constant_state_plots`).
5. Output directory missing / unsupported extension → actionable error before rendering (Task 6 `test_unsupported_extension_message`).

---

### Task 1: Build scaffold + Rust time validation

**Files:** Create `Cargo.toml`, `rust/Cargo.toml`, `rust/src/{lib.rs,trajectory.rs,python.rs}`, `pyproject.toml`, `src/phasepulse/{__init__.py,_rust.pyi,py.typed,errors.py,_core.py}`, `tests/test_core.py`.

**Interfaces — Produces:**
- Rust `trajectory::validate_time(time: &[f64], offsets: &[i64]) -> Result<(), TimeError>`; `TimeError { kind: TimeErrorKind (NonFinite|NotIncreasing|BadOffsets), trajectory: usize, sample: usize, previous: f64, value: f64 }`.
- Python `_core.validate_time(time: NDArray[float64], offsets: NDArray[int64]) -> TimeIssue | None` where `TimeIssue(kind: str, trajectory: int, sample: int, previous: float, value: float)`; `sample` is the global row index.
- `errors.PhasePulseError`, `InputError(PhasePulseError, ValueError)`, `TimeOrderError(InputError)`, `StateSelectionError(InputError)`, `RenderError`, `OptionalDependencyError(PhasePulseError, ImportError)`.

- [ ] Rust tests (`trajectory.rs`): `accepts_increasing`, `accepts_irregular_spacing`, `rejects_duplicate_time` (kind NotIncreasing, sample 2 for `[0,1,1]`), `rejects_decreasing_time`, `rejects_nan_time`, `rejects_inf_time`, `independent_trajectories_may_overlap_in_time` (`[0,1,2, 0,1]`, offsets `[0,3,5]` OK), `rejects_bad_offsets` (non-monotone, last ≠ len, empty trajectory).
- [ ] `cargo test` → FAIL (not implemented); implement; → PASS.
- [ ] Python test `test_core.py::test_validate_time_reports_first_violation` (`[0,1,1]` → kind `"not_increasing"`, sample 2) and `test_validate_time_ok`.
- [ ] `uv sync && uv run maturin develop` → pytest PASS. Commit.

### Task 2: Rust segmentation + bounds

**Files:** Create `rust/src/geometry.rs`; modify `python.rs`, `_core.py`, `_rust.pyi`; test `tests/test_core.py`.

**Interfaces — Produces:**
- Rust `geometry::segments(values: &[f64], n_states: usize, offsets: &[i64], columns: &[usize]) -> Segments { start: Vec<i64>, stop: Vec<i64>, trajectory: Vec<i64>, nan_samples: Vec<i64>, inf_samples: Vec<i64> }` — `[start, stop)` maximal runs of rows where all selected columns are finite, inside one trajectory; runs of length 1 included (isolated points); per-trajectory nan/inf sample counts (a sample counts as inf if any selected coord is ±inf and none is NaN; NaN if any is NaN).
- Rust `geometry::finite_bounds(values, n_states, columns) -> Vec<(f64, f64)>` (NaN pair if a column has no finite value).
- Python `_core.prepare_geometry(values, offsets, columns: Sequence[int]) -> RawGeometry` dataclass with those arrays + `bounds: NDArray (k,2)`.

- [ ] Rust tests: `contiguous_finite_is_one_segment`, `nan_splits_segment` (gap fixture rows 8–10 → segments `[0,8)`, `[11,21)`), `isolated_point_is_singleton`, `segments_never_cross_trajectories`, `segments_follow_input_order`, `unselected_nan_column_ignored`, `leading_and_trailing_gaps`, `all_nan_trajectory_has_no_segments`, `inf_counted_separately`, `bounds_ignore_nonfinite`, `bounds_constant_column`, `rejects_column_out_of_range`.
- [ ] FAIL → implement → PASS; Python wrapper test `test_prepare_geometry_gap_fixture`. Commit.

### Task 3: `TrajectorySet` + CSV reader

**Files:** Create `src/phasepulse/model.py`, `src/phasepulse/io.py`; tests `tests/test_model.py`, `tests/test_io_csv.py`.

**Interfaces — Produces:**
- `TrajectorySet(time, values, offsets, ids, states, units=None, time_unit=None, source_rows=None, provenance=None)` (frozen dataclass; `__post_init__` makes arrays contiguous float64/int64 read-only, checks structure, calls `_core.validate_time` and raises `TimeOrderError`). Properties `n_trajectories`, `n_samples`, `n_states`; `trajectory_slice(j) -> slice`; `state_index(name_or_index) -> int`; classmethod `from_arrays(values, *, time, states, trajectory_id="trajectory", units=None, time_unit=None)`.
- `read_csv(path, *, time="time", trajectory=None, states=None, units=None, time_unit=None, delimiter=None) -> TrajectorySet`.

- [ ] Tests: `test_reads_orbit_fixture` (2 trajectories `orbit` 121 rows, `spiral` 93 rows, states `("x","y","z")`), `test_interleaved_rows_grouped_in_file_order`, `test_missing_tokens_are_nan` (`""`,`NA`,`nan`,`null`), `test_inf_tokens`, `test_bad_token_names_line_and_column`, `test_missing_time_column_lists_columns`, `test_unknown_state_column`, `test_no_trajectory_column_uses_file_stem`, `test_duplicate_time_error_names_line`, `test_nonfinite_time_is_error`, `test_tsv_by_suffix`, `test_empty_file`, `test_header_only`, `test_units_must_name_states`, `test_from_arrays_transposed_hint`, `test_provenance_has_sha256`.
- [ ] FAIL → implement → PASS. Commit.

### Task 4: Geometry preparation + metadata

**Files:** Create `src/phasepulse/geometry.py`, `src/phasepulse/metadata.py`; test `tests/test_geometry.py`.

**Interfaces — Produces:**
- `prepare(ts: TrajectorySet, axes: Sequence[str|int]) -> PreparedGeometry` with `axes: tuple[str,...]`, `columns`, `segments_by_trajectory: list[list[tuple[int,int]]]`, `bounds`, `nan_samples`, `inf_samples`, `start_index/end_index` per trajectory (first/last finite sample, or None). Raises `StateSelectionError` for unknown/duplicate/len∉{2,3}.
- `build_metadata(ts, geom, *, output, options) -> dict` with keys `package, version, created_by, input{…}, axes, units, time_unit, trajectories[{id,n_samples,n_segments,isolated_points,nan_samples,inf_samples,t_start,t_end}], bounds, transformations{interpolation:"none",decimation:"none",projection:"state selection"}, render{…}`; `write_metadata(path, meta)`. No timestamps (determinism).

- [ ] Tests: `test_unknown_state_lists_available`, `test_axes_must_be_distinct`, `test_axes_count`, `test_integer_axes_resolve_to_names`, `test_start_end_are_first_last_finite`, `test_metadata_reports_gaps`, `test_metadata_declares_no_transformations`. FAIL → PASS. Commit.

### Task 5: Matplotlib renderer + `plot_phase`

**Files:** Create `src/phasepulse/render.py`, `src/phasepulse/api.py`; test `tests/test_render.py`, `tests/test_api.py`.

**Interfaces — Produces:**
- `plot_phase(data: TrajectorySet | str | Path, *, axes=("x","y"), output, title=None, time="time", trajectory=None, units=None, time_unit=None, show_markers=True, equal_aspect=False, figsize=(6.0,5.0), dpi=120, metadata=True) -> PlotResult` (`PlotResult(output: Path, metadata_path: Path | None, metadata: dict)`).
- `validate_trajectories(data, ...) -> dict` (report, no rendering).
- Output formats `.svg .png .pdf`; 2D only in this slice (3 axes ⇒ `StateSelectionError` "3D rendering arrives in Milestone 1" — removed when 3D lands).

- [ ] Tests: `test_svg_written_and_parses` (ElementTree), `test_svg_is_byte_deterministic`, `test_axis_labels_with_and_without_units`, `test_axis_limits_cover_all_data`, `test_gap_not_bridged_in_drawn_paths` (inspect `LineCollection.get_segments()` on returned figure via renderer function: no segment spans rows 7→11), `test_all_nan_trajectory_warns_and_continues`, `test_constant_state_plots`, `test_png_and_pdf`, `test_metadata_sidecar_written`. FAIL → PASS. Commit.

### Task 6: CLI + end-to-end + gate report

**Files:** Create `src/phasepulse/cli.py`, `src/phasepulse/__main__.py`; test `tests/test_cli.py`; report `docs/reports/slice-01-csv-to-svg.md`.

**Interfaces — Produces:** `phasepulse plot INPUT --x X --y Y [--time time] [--trajectory-id COL] [--states a,b] [--unit NAME=UNIT ...] [--time-unit U] [--title T] [--equal-aspect] -o OUT`; `phasepulse validate INPUT [...]` prints JSON; exit codes 0 ok, 2 input/usage error (message on stderr, no traceback), 1 unexpected.

- [ ] Tests: `test_cli_plot_orbit`, `test_cli_validate_json`, `test_cli_input_error_exit_2_no_traceback`, `test_unsupported_extension_message`, `test_cli_unit_parsing`, `test_version`.
- [ ] Run all gates; render `examples/phase_orbit.csv` and `examples/phase_with_gaps.csv`, rasterise SVG and inspect visually; record outputs in report. Commit.

---

## Addendum (Milestone 1 continuation): slices S2 and S3

Same Global Constraints. Executed natively, TDD per task.

### Task 7 (S2): 3D static portraits
**Files:** modify `render.py`, `api.py`, `cli.py`; tests in `tests/test_render3d.py`, `tests/test_cli.py`.
**Produces:** `render_static(..., elev: float = 25.0, azim: float = -60.0)` draws 3 axes with `Line3DCollection`;
`plot_phase(..., elev, azim)`; metadata `render.camera = {"elev", "azim", "projection": "persp"}`; CLI `--z`, `--elev`, `--azim`.
- [ ] Tests: `test_3d_segments_follow_gaps`, `test_3d_labels_units_and_limits`, `test_3d_camera_fixed_and_recorded`,
  `test_3d_svg_deterministic`, `test_cli_plot_3d`; delete `test_three_axes_not_yet_supported`. RED → GREEN → inspect PNG.

### Task 8 (S3): adapters
**Files:** `src/phasepulse/adapters.py` (+ `io.read_npz`, `model.from_dense/from_trajectories`); tests `tests/test_adapters.py`.
**Produces:** `TrajectorySet.from_trajectories([(id, t, values), ...], states=...)`, `TrajectorySet.from_dense(values[T,n,S], time=t[n]|t[T,n], states=..., ids=None)`,
`read_npz(path)`, `from_pandas(df, time=, trajectory=, states=, units=, time_unit=)`, `from_xarray(da, time_dim="time", state_dim="state", trajectory_dim=None, units=None)`,
`from_scipy(result, states=, trajectory_id=)`, `from_jax(values, time=, states=, ...)`. Optional libraries imported lazily; absent ⇒ `OptionalDependencyError` naming the extra.
- [ ] Tests: orientation (`solve_ivp` `y.T`), `success=False` warning, `sol` never called, ragged lengths, dense shared vs per-trajectory time,
  NPZ missing-key message, pandas interleaved grouping, xarray dims by name + `attrs["units"]`, JAX `device_get` called (stub module) and missing-JAX error.
- [ ] Julia/Rust file-exchange: `rust/examples/export_trajectory.rs` (std-only CSV writer, run in tests via `cargo run --example`), Julia snippet documented as not executed (no Julia runtime here).
