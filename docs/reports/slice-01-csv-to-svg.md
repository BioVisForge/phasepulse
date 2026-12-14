# Slice 1 report: CSV → SVG phase portrait

**Date:** 2026-11-22 · **Branch:** `feat/v0.1-core` · **Plan:** `docs/superpowers/plans/2026-11-22-slice-01-csv-to-svg.md`

## Environment (as executed)

Linux 7.0.0-43-generic x86_64, 96 CPUs, 503 GiB RAM · rustc/cargo 1.95.0 · Python 3.12.10 (uv venv) ·
uv 0.6.14 · maturin 1.16.0 (resolved) · PyO3 0.30.1 + numpy crate 0.30.0 (`abi3-py311`) ·
Matplotlib 3.11.2 · ruff 0.17.6 · Inkscape (system) for independent SVG rasterisation.

## Gate results (all commands executed in this session)

| Gate | Command | Result |
|---|---|---|
| Rust format | `cargo fmt --check` | PASS |
| Rust lint | `cargo clippy --all-targets --all-features -- -D warnings` | PASS (no warnings) |
| Rust tests | `cargo test` | PASS: 28 tests (incl. 3 proptest properties) |
| Python lint | `uv run ruff check .` / `ruff format --check src tests` | PASS |
| Types | `uv run mypy src` (strict) | PASS, 12 files |
| Python tests | `uv run pytest --cov=phasepulse` | PASS: 112 tests, coverage 97.5 % (gate ≥ 90 %) |
| Clean wheel | `maturin build --release` → fresh venv → `pip install` wheel → run `phasepulse` outside source tree | PASS: `phasepulse-0.1.0.dev0-cp311-abi3-manylinux_2_34_x86_64.whl`; imported from `site-packages`; SVG + PDF written; exit 2 with actionable message for bad input |
| Genuine render inspection | SVG rasterised by Inkscape (not Matplotlib) and inspected | PASS after two fixes (below) |

## TDD evidence

Every production unit was preceded by a failing run for the right reason: Rust `validate_time`
(6 failures vs stub), Rust `segments`/`finite_bounds` (14 failures vs stub), Python wrappers
(AttributeError), model/CSV/geometry/render/API/CLI (ImportError at collection), and three behaviour
changes discovered during implementation (below), each with its own RED.

## Defects found by tests and inspection (and fixed)

1. **Bounds included undrawn samples.** Python test `test_bounds_over_all_trajectories` failed: Rust
   scanned each column independently, so `y=5` at a sample whose `x` is NaN widened y-limits although
   that sample is never drawn. Fixed: bounds cover only samples whose selected coordinates are all
   finite. Rust test `bounds_cover_only_drawable_samples`; spec S6 updated.
2. **Legend inside the axes looked like data.** Visual inspection of `gaps.svg`: the frameless legend's
   black "end" square sat on the plot area. Fixed: legend anchored outside the axes; pinned by
   `test_legend_does_not_cover_data_area`.
3. **Text 4 px from the figure edge.** Inkscape dropped the legend's closing `)`; constrained layout's
   default 3 pt pad was the cause (measured: y-label `x0 = 3.75 px` at 90 dpi = exactly `w_pad`). Fixed:
   pads 0.1 in; pinned by `test_all_text_keeps_a_margin_from_the_figure_edge`.

## Artifacts inspected

| Input | Output | Checked |
|---|---|---|
| `examples/phase_orbit.csv` (2 trajectories, 121 + 93 irregular samples) | `orbit.svg` + `orbit.svg.metadata.json` | closed orbit and inward spiral; start markers at (1, 0) — **both trajectories start at exactly (1, 0), so the spiral's start marker covers the orbit's** (data coincide; not a bug); unit labels `x [a.u.]`, `y [a.u.]` when `--unit` given |
| `examples/phase_with_gaps.csv` (x NaN at t = 4, 4.5, 5) | `gaps.svg` + sidecar | **no line between t = 3.5 and t = 5.5**; sidecar: `n_segments 2`, `nan_samples 3`, all transformations `none`, input sha256 |
| same | `gaps.pdf` (clean venv) | `PDF document, version 1.4, 1 page` |

Determinism: `test_svg_is_byte_deterministic` renders twice and compares bytes (PASS).

## Single-run resource observation (not a benchmark)

Clean venv, cold process: `phasepulse plot phase_orbit.csv … -o orbit.svg` — wall 1.005 s, child max
RSS 76.0 MiB (Python `resource.getrusage`, one run, no warm-up; dominated by interpreter + Matplotlib
import). Benchmarks per `references/PERFORMANCE_PROTOCOL.md` are Milestone 3.

## Known limitations of this slice

- 2D only; three axes give an explicit "not implemented yet" error (slice S2).
- CSV parsing is a pure-Python loop (`csv` module); fine for the fixtures, not yet profiled for large
  files. The Rust kernels receive contiguous float64 without a copy, but CSV → arrays is Python.
- More than 7 trajectories reuse colours (Okabe–Ito has 7 non-black colours); legends are omitted above
  10 trajectories. Palette is a neutral placeholder pending the suite decision (brand-audit §4).
- `TrajectorySet` stores read-only views; arrays already C-contiguous float64 are not copied, so mutating
  the caller's array afterwards bypasses validation (documented; `from_arrays` copies by default).
- With `--equal-aspect` and non-square data the axes box leaves white space (cosmetic).
