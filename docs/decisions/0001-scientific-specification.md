# 0001 — Scientific specification and non-goals (v0.1)

**Status:** accepted for implementation (2026-11-22). Written as Claude's proposal under the user's
instruction to proceed without a question round; every default below is a call the user can reverse.

## What PhasePulse is

A **visualization-only** package that turns already-computed, labelled trajectories
`x_i(t_k)` (from any solver, simulator or experiment) into reproducible 2D/3D phase-space figures and
movies. Input is data; output is a figure plus a metadata record that states exactly what was drawn.

## Scientific invariants (enforced in code and tested)

| # | Invariant | Where enforced | Test evidence |
|---|---|---|---|
| S1 | Line connectivity follows observed sample order within one trajectory. Samples are never sorted, deduplicated or reordered by value or time. | Python CSV/array adapters (stable grouping), Rust `segments` | `test_order_is_file_order`, Rust `segments_follow_input_order` |
| S2 | Time must be finite and **strictly increasing** per trajectory. Violations raise `TimeOrderError` naming trajectory, sample/row and both times. No silent fix. | Rust `validate_time` | Rust `rejects_duplicate_time`, `rejects_decreasing_time`, `rejects_nan_time`; Py `test_duplicate_time_error_names_row` |
| S3 | A sample whose **selected** coordinates are not all finite (NaN, ±inf) is a gap. Lines are split at gaps, never bridged. Finite samples isolated between gaps are drawn as point markers, not dropped. | Rust `segments` | golden fixture `phase_with_gaps.csv`, Rust `nan_splits_segment`, `isolated_point_is_singleton` |
| S4 | Lines never connect different trajectories. | Rust `segments` (per-trajectory offsets) | Rust `segments_never_cross_trajectories` |
| S5 | Gap counts (NaN vs ±inf separately), segment counts and isolated-point counts are reported in metadata. | Rust `segments` → `PlotResult.metadata` | `test_metadata_reports_gaps` |
| S6 | Axis limits are global over all **drawable** samples (all selected coordinates finite) of all trajectories, so limits match drawn geometry; fixed across animation frames by default. | Rust `finite_bounds` | Rust `bounds_cover_only_drawable_samples`; Py `test_axis_limits_cover_all_data` |
| S7 | Axis labels are the selected state names; units are appended only when supplied (`x [mM]`). Units are never inferred from column names. | Python renderer | `test_axis_labels_with_and_without_units` |
| S8 | Physical/model time, animation frame index and video seconds are distinct. Frame k shows t_min + k(t_max − t_min)/(n − 1) over the range shared by all trajectories (never rescaled per trajectory); video seconds = k / fps. The time cursor selects, per trajectory, the last sample with `t <= tau` (exact, −1 before start, holds after end, never interpolates); frames draw up to and including it. | Rust `temporal::time_cursor`, `geometry::clip_segments`; `animation.plan_frames`/`frame_states` | Rust golden + proptest; `tests/test_timeline.py`, `tests/test_animation.py` |
| S9 | No interpolation, resampling or decimation by default — **including Matplotlib's path simplification, which is disabled** (`render.path_simplify: false`). Any applied transformation is named in metadata. | metadata builder, `render._fidelity_rc` | `test_metadata_declares_no_transformations`, `test_svg_path_vertices_equal_drawn_samples` |
| S10 | Projection = explicit selection of 2 or 3 named states. No PCA/UMAP, no automatic axis choice when a choice is ambiguous. | `select_states` | `test_unknown_state_lists_available`, `test_axes_must_be_distinct` |
| S11 | No arrows, flow fields or stability colouring are derived from data. Start/end markers mark first/last finite sample in time, labelled as such. Optional tangent arrows (later) must be labelled "sampled direction". | renderer | `test_start_end_markers_are_first_last_finite` |
| S12 | Output is deterministic: same input + options ⇒ byte-identical SVG. | renderer (fixed SVG hash salt, no date metadata) | `test_svg_is_byte_deterministic` |

Time is **not** used for drawing static portraits beyond order validation and start/end labelling; but it
is still required, because without it order (S1/S2) cannot be validated. Inputs without time are
rejected with a message explaining how to pass an explicit sample index as time if that is truly what
the user means.

## Non-goals (permanent, from `CLAUDE.md` and `references/ARCHITECTURE.md`)

ODE/SDE integration; equilibria, nullclines, Jacobians; Lyapunov exponents; continuation/bifurcation;
attractor detection or labelling; vector-field estimation from samples; fitting / parameter inference;
dimensionality reduction (PCA/UMAP) unless the user supplies the matrix; topology claims about projected
curves; a general-purpose plotting library or WebGL engine.

## v0.1 functional scope (smallest genuinely useful set)

1. 2D and 3D static phase portraits of one or many ragged, irregularly sampled trajectories → PNG/SVG/PDF.
2. Growing-trajectory animation with time cursor and trail → GIF/MP4, streamed (bounded memory), with
   explicit model-time ↔ frame mapping.
3. Inputs: CSV/TSV, NumPy arrays, pandas long form, xarray, SciPy `OdeResult` (transpose adapter), JAX
   (explicit host copy), Julia/Rust via CSV/NPZ files.
4. CLI `phasepulse plot|animate|validate` and Python `plot_phase`, `animate_phase`, `read_csv`,
   `TrajectorySet`.
5. Metadata sidecar for every output.
6. Optional interactive HTML (Plotly) only if it does not destabilise 1–5; otherwise documented as deferred.

## Ambiguities resolved by explicit policy (proposals, reversible)

- **CSV with interleaved trajectory rows:** grouped by first appearance of the ID, preserving file order
  within each ID. Interleaving is legal and not reordered.
- **CSV missing-value tokens:** empty cell, `nan`, `NaN`, `NA`, `N/A`, `null` (case-insensitive) ⇒ NaN.
  `inf`, `-inf`, `+inf`, `infinity` ⇒ ±inf. Any other non-numeric token is an error naming row/column.
- **Missing or nonfinite time cell:** error (S2), never a gap.
- **Single-sample trajectory:** valid for static plots (drawn as a point); flagged in metadata.
- **Trajectory with zero finite selected samples:** kept in metadata, nothing drawn, warning emitted.
- **No `trajectory` column:** whole file is one trajectory with ID taken from the file stem.
