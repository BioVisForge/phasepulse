# PhasePulse — project instructions for Claude Code

## Mission
Build PhasePulse, the third and final planned standalone BioVisForge visualization product. It renders **already-computed, labeled dynamical trajectories** as reproducible 2D/3D phase-space figures, movies, and optional interactive views. Its user-facing goal is *trajectories in → scientifically interpretable visualization out*, without a bespoke plotting submodule.

## Non-negotiable scope
- **Solver-independent and visualization-only**. Never implement, bundle or silently run ODE/SDE solvers, equilibrium solvers, Lyapunov calculations, continuation, attractor/bifurcation detection, fitting or parameter inference.
- Accept precomputed trajectories from NumPy/pandas/xarray, SciPy result objects, JAX arrays after explicit host conversion, and Julia/Rust exports through documented files or array adapters. Experimental trajectories are valid inputs.
- Input must preserve time, state names, per-trajectory identity, units (when available), missingness and origin/provenance. No guessed axis orientation when ambiguous.
- v0.1 delivers **real** 2D and 3D phase portraits, animated growing trajectories with time cursor/trails, coherent axes/camera defaults, CLI, Python API, PNG/SVG/PDF as appropriate, GIF/MP4, tested examples and docs. Interactive HTML is optional and must not block the reliable file-to-video workflow.
- Never infer a vector field, attractor, velocity or stability from a plot. Tangent arrows can describe sampled trajectory direction only, explicitly labeled.
- No invented results or performance claims. Every status must distinguish implemented, tested, benchmarked, blocked, and planned.

## Working name and ecosystem
`PhasePulse` / `phasepulse` is a **provisional name**. Verify GitHub org namespace, PyPI and Rust crate availability before public branding or release. Use BioVisForge's tagline and wording only as observed in its actual organization profile. The currently accessible organization profile is `BioVisForge/.github/profile/README.md`; do not assume sibling source repos are accessible.

MatriPulse and TopoPulse are implemented siblings. In the FIRST task: read their actual source, README, Zensical config, layout, docs navigation, logo source/images, styles, examples and CI **if available locally or through explicitly accessible sources**. Record evidence with real paths in `docs/decisions/brand-audit.md`. If not available, mark each comparison UNKNOWN and request assets only if unavoidable; continue functional work with neutral temporary appearance. Never fabricate matching colors or logos. Never change a sibling repo without explicit permission.

## Architecture
- Python facade: simple typed APIs, input adapters, CLI, figure composition, documentation and exports.
- Rust core: time-indexing, validation of numeric buffers, segment generation, finite-data gap handling, bounding/extrema scans, geometry clipping, deterministic and fidelity-aware decimation, efficient frame preparation, chunk iteration and benchmarking. Use PyO3 + maturin; choose versions only after verifying current compatibility.
- Avoid per-frame Python loops over individual trajectory points. Avoid repeated copies, Python-to-Rust crossings per point, and retaining all rasterized frames in RAM.
- Python renderers should be mature libraries: default static/video backend based on Matplotlib; optional Plotly or HoloViz interactive backend only where beneficial. Do NOT create a general-purpose WebGL engine or a new plotting library.
- Rust is responsible for expensive operations where it can materially help. Profile before expanding the native surface. Prefer xarray/Arrow/Dask/Zarr ecosystems over inventing a mandatory file format.
- Keep data models separate from rendering. 2D/3D share time and geometry contracts, not necessarily the same backend or performance promises.

## Science rules
- Actual sample time is authoritative; irregular sampling must be preserved. Animation `frame_time` and physical/model time must be distinguished. No interpolation by default; if requested, use explicit interpolation strategy and report it.
- Never connect a missing-data gap with a fabricated line. Never reorder points by value. Times must increase within trajectories, unless a documented explicit policy handles duplicates and sorting.
- Fixed global limits across animation frames by default. Deterministic camera, projection and layout. Axes labels always use selected state names and units when known.
- Decimation must be visually faithful, preserve endpoints and discontinuities, and provide a full-resolution path; benchmark errors under tested viewports. Geometric resampling cannot silently change physical time semantics.
- Ragged independent trajectories are valid: do not force all trajectories onto one grid unless explicitly requested.
- Validate dimension selection and coordinate transformation; never infer PCA/UMAP projections without explicitly supplied matrices or an optional, labeled transformation step.

## Process
1. Audit existing siblings & relevant external libraries; store evidence. Read `references/COMPETITIVE_BOUNDARY.md`.
2. Invoke Superpowers' brainstorming/planning and TDD workflows (installed externally). Use the files in `PROMPTS/` for milestones. Don't duplicate plugin skills into this repo.
3. Write/review the design and scientific contract BEFORE implementation; keep decisions in `docs/decisions/`.
4. Implement vertical slices with tests: valid input → Rust operation → Python API → real figure/video output.
5. At the end of each slice: `cargo fmt --check`, `cargo clippy --all-targets --all-features -- -D warnings`, `cargo test`, `ruff check`, `mypy` (or justified alternative), `pytest`, and one genuine render/inspect test. Run tools from actual configured environment; do not claim commands passed unless executed.
6. Ship minimal user-facing API with error messages that tell a user exactly what input is wrong and how to fix it.
7. Produce measured runtime, peak RSS, render FPS, output size, data-retention and precision diagnostics on reproducible machines. Use memory bounds and output-fidelity gates instead of universal made-up speedups.
8. Match sibling branding only after actual artifact audit. Do not modify existing MatriPulse/TopoPulse assets. Create an original PhasePulse phase-trajectory logo (SVG master, transparent PNG light/dark, small icon/favicons), with justified shared style.
9. Add complete Zensical docs, working sample datasets, API/CLI tutorials, CI, type hints, sdist/wheels and release metadata. No TODO stubs in published paths.
10. Only publish GitHub/PyPI/release or change organization-wide settings after explicit user authorization. Don't assume token/credential availability.

## Quality gates
- Python test coverage >= 90% with meaningful error/edge cases; Rust tests and property-based tests where valuable. Coverage alone isn't proof.
- Golden numeric fixtures for time lookup, decimation, segment splitting, boundaries, NaN/inf handling, projection and 2D/3D synchronization.
- Reproducible reference exports; visual regression or robust geometry/metadata inspection with human review of 2D, 3D, light and dark views.
- No arbitrary solver dependency in core installation; adapters do not force-install JAX, SciPy or Julia. Avoid surprise FFmpeg/GUI requirements for static plots.
- Memory benchmark and cross-platform install test. Explicitly disclose unsupported operations/limits. No release until science, UX, render and package gates pass.

## Where to look
- `START_HERE.md` for setup.
- `references/` for input, architecture, brand, competitor and performance contracts.
- `.claude/skills/` for domain-specific procedures; `PROMPTS/` for execution prompts.
- `.claude/rules/` for focused constraints.
- `docs/decisions/` and `docs/reports/` created by the agent for evidence.

## Closing the BioVisForge loop
After PhasePulse release, prioritize maintenance, interoperability, usability, correctness, docs and stable releases for **three** visualization engines. Do not propose more BioVisForge project repos within this work.
