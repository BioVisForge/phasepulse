# 0004 — Vertical slices, acceptance gates and issue/milestone matrix

**Status:** living document. Status vocabulary (`CLAUDE.md`): **implemented**, **tested**,
**benchmarked**, **blocked**, **planned**. Nothing is "done" without the gate evidence column filled.

## Gate set applied to every slice ("G-std")

`cargo fmt --check` · `cargo clippy --all-targets --all-features -- -D warnings` · `cargo test` ·
`uv run ruff check .` · `uv run mypy src` (strict) · `uv run pytest --cov` (≥ 90 % line+branch) ·
one genuine render, inspected visually, recorded in `docs/reports/`.

## Vertical slices

| Slice | Deliverable (user-visible) | Acceptance gates beyond G-std | Prompt |
|---|---|---|---|
| S1 | `phasepulse plot data.csv --x --y -o out.svg` (2D, ragged, gaps) | S1–S7, S9–S12 tests of 0001; gap fixture visibly unbridged; deterministic SVG bytes | 00 |
| S2 | 3D static portrait (`--z`), fixed camera in metadata | 3D golden segment fixture; camera `elev/azim` recorded; PNG inspected | 01 |
| S3 | Adapters: NumPy batch/ragged, NPZ, pandas, xarray, SciPy, JAX (lazy) + Julia/Rust file recipes | orientation tests (SciPy `y.T`), lazy-import tests with module absent, JAX host-copy doc | 01 |
| S4 | Rust time cursor (`searchsorted`-equivalent per trajectory, first/last exact) + windowed segmentation | golden fixtures for t before first, exactly at sample, between samples, after last; irregular grids | 01/02 |
| S5 | `animate_phase` / `phasepulse animate` → GIF/MP4, streamed via FFmpeg pipe, trail + cursor, fixed limits | frame count = requested; first/middle/last frames inspected; peak RSS flat vs. frame count; FFmpeg-missing error text | 02 |
| S6 | Optional Plotly HTML (`[interactive]` extra) | payload size reported; decimation warning; feature absent ⇒ clean error | 02 (may be deferred) |
| S7 | Decimation/LOD (endpoint-, gap-, extrema-preserving) with full-res default | fidelity metric (max pixel deviation at target viewport) on loop/corner/spike fixtures; counterexample documented | 03 |
| S8 | Benchmarks per `references/PERFORMANCE_PROTOCOL.md` | machine spec, medians, peak RSS, small/medium/large/ragged | 03 |
| S9 | Logo + figure theme light/dark | brand-audit citations; 32–512 px inspection | 03 |
| S10 | Zensical docs, README with real preview, CI (3 OS), wheels/sdist, CITATION, CHANGELOG | docs build, clean-wheel install render, release-gate report | 04 |

## Issue / milestone matrix

Issues are drafted here; they are **not** created on GitHub (the repo is not public and publishing needs
user authorization).

| # | Title | Milestone | Slice | Depends on | Status |
|---|---|---|---|---|---|
| 1 | Sibling brand/docs/CI/API audit with path evidence | M0 kickoff | — | — | implemented (`brand-audit.md`) |
| 2 | Name availability check PyPI/crates/GitHub | M0 | — | — | implemented (trademark NOT RUN) |
| 3 | Competitive capability benchmark | M0 | — | — | implemented (`competitive-benchmark.md`) |
| 4 | Scientific spec, input contract, architecture ADRs | M0 | — | — | implemented |
| 5 | Cargo/maturin/uv scaffold, PyO3 0.30 smoke build | M1 core | S1 | — | tested (`docs/reports/slice-01-csv-to-svg.md`) |
| 6 | Rust `validate_time` + error mapping | M1 | S1 | 5 | tested (`docs/reports/slice-01-csv-to-svg.md`) |
| 7 | Rust gap segmentation + bounds | M1 | S1 | 5 | tested (`docs/reports/slice-01-csv-to-svg.md`) |
| 8 | `TrajectorySet` + CSV/TSV reader | M1 | S1 | 6 | tested (`docs/reports/slice-01-csv-to-svg.md`) |
| 9 | Static 2D renderer, metadata sidecar, `plot_phase` | M1 | S1 | 7, 8 | tested (`docs/reports/slice-01-csv-to-svg.md`) |
| 10 | CLI `plot`/`validate` | M1 | S1 | 9 | tested (`docs/reports/slice-01-csv-to-svg.md`) |
| 11 | 3D static portraits | M1 | S2 | 9 | tested (`docs/reports/milestone-01-core-and-inputs.md`) |
| 12 | NumPy batch/ragged + NPZ adapters | M1 | S3 | 8 | tested (`docs/reports/milestone-01-core-and-inputs.md`) |
| 13 | pandas/xarray adapters (lazy) | M1 | S3 | 8 | tested (`docs/reports/milestone-01-core-and-inputs.md`) |
| 14 | SciPy `OdeResult` + JAX host-copy adapters | M1 | S3 | 12 | SciPy tested; JAX **experimental** (real-JAX tests pass locally; optional CI job not yet run) |
| 15 | Julia/Rust file-exchange recipes + example files | M1 | S3 | 12 | tested (`docs/reports/milestone-01-core-and-inputs.md`) — executed |
| 16 | Rust time cursor + windowed segments | M2 anim | S4 | 7 | tested: cursor (round 2), `clip_segments` (`docs/reports/round-03/README.md`) |
| 17 | Streaming FFmpeg/GIF encoder, bounded memory | M2 | S5 | 16 | MP4 streams (tested). **GIF: open deviation** — buffers frames, capped at 300 (`docs/decisions/0005-gif-memory-deviation.md`); streaming GIF measured in round 5. **PROMPTS/02 not complete.** |
| 18 | `animate_phase` + CLI `animate` | M2 | S5 | 17 | tested (`docs/reports/round-03/README.md`) |
| 19 | Optional Plotly HTML viewer | M2 | S6 | 9 | **deferred** — not complete (user decision, rounds 3–5) |
| 29 | Sibling API/CLI/visual comparison | M2 | — | — | done (`docs/decisions/sibling-api-cli-comparison.md`); 5 proposals await a decision |
| 20 | Fidelity-aware decimation | M3 perf/brand | S7 | 16 | tested: opt-in RDP in display pixels, 2D only; mutation-checked; topology counterexamples (`docs/reports/round-05/README.md`) |
| 21 | Benchmark harness + report | M3 | S8 | 18, 20 | benchmarked (`benchmarks/`, `docs/reports/round-05/README.md`); no speedup claims |
| 22 | Original logo set + favicons (flat style decided) | M3 | S9 | 1, brand palette | implemented, **PROVISIONAL** until #28; monochrome until palette chosen (`docs/reports/round-05/README.md`) |
| 23 | Light/dark figure themes | M3 | S9 | 22 | tested + inspected; light-theme contrast issue for colours 5–7 open (`docs/reports/round-05/README.md`) |
| 24 | Zensical docs complete | M4 release | S10 | all | partial: 11 real pages, every example tested (also against the installed wheel); **API reference missing** |
| 25 | CI 3-OS matrix, wheels, sdist, docs workflow | M4 | S10 | 24 | written + actionlint-clean; **NOT RUN** on GitHub; Linux local equivalent PASS (`docs/reports/round-06/ci_local.log`) |
| 26 | Release-gate audit report; 3-tool maintenance handoff | M4 | S10 | 25 | done (`docs/reports/round-06/release-gate-report.md`, `docs/maintenance-handoff.md`); verdict: not releasable yet |
| 28 | Sibling badge fixes (with permission) + name trademark check | M4 | — | — | planned; **required before anything goes public** |
| 27 | PyPI/GitHub release | M4 | — | 26, 28 + **user authorization** | blocked (authorization) |
