# Competitive capability benchmark

**Method (2026-11-22):** documentation/source review by a research subagent that read only the official
docs, PyPI and GitHub pages listed in `references/COMPETITIVE_BOUNDARY.md`. Nothing was installed. This
is a **capability** benchmark, not a runtime benchmark. Runtime comparisons (e.g. against plain
Matplotlib) are scheduled in Milestone 3 under `references/PERFORMANCE_PROTOCOL.md`. Items marked
UNVERIFIED were not confirmed in the docs that were read.

| | Accepts precomputed trajectories | 2D/3D | Ragged / irregular t | NaN in lines | Movie export | Analysis features (PhasePulse must not duplicate) | Licence / runtime |
|---|---|---|---|---|---|---|---|
| DynamicalSystems.jl visualizations ([docs](https://juliadynamics.github.io/DynamicalSystems.jl/stable/visualizations/)) | **No.** `interactive_trajectory(ds::DynamicalSystem, …)` and related functions evolve the model. The only exception is `interactive_poincaresos_scan(::StateSpaceSet, j)`. | both | n/a (it integrates) | Makie `lines` displays NaN as gaps ([Makie](https://docs.makie.org/stable/reference/plots/lines)) | Through Makie `record` plus a user `step!` loop (mkv/mp4/webm/gif). No stable `trajectory_animation` function. | orbit diagrams, cobweb, Poincaré SOS; the wider package covers Lyapunov, attractors, basins, continuation | MIT; Julia + Makie (GLMakie for GUI) |
| pynamicalsys 1.8.0 ([docs](https://pynamicalsys.readthedocs.io/en/latest/), [PyPI](https://pypi.org/project/pynamicalsys/)) | **No** for plotting: it integrates user or built-in maps and ODEs. `TimeSeriesMetrics` analyses existing series but does not plot them. | not documented | n/a | not documented | not documented | Lyapunov/CLVs, bifurcations, Poincaré/stroboscopic maps, basins, periodic orbits, recurrence plots, Hurst | GPL-3.0-only; NumPy + Numba |
| Matplotlib 3.11 animation ([API](https://matplotlib.org/stable/api/animation_api.html)) | yes (generic renderer) | both (`mplot3d`, `Line3DCollection`) | yes, any arrays | lines break at NaN or masked values ([masked demo](https://matplotlib.org/stable/gallery/lines_bars_and_markers/masked_demo.html)) | `FFMpegWriter` "Frames are streamed directly to ffmpeg via a pipe". On `main`, `PillowWriter` keeps every frame in `self._frames` (UNVERIFIED for the 3.11.2 tag; we re-check locally in M2). | none | Matplotlib licence; ffmpeg needed only for video |
| Plotly ([3D lines](https://plotly.com/python/3d-line-plots/), [scatter3d ref](https://plotly.com/python/reference/scatter3d/)) | yes | both | yes | `connectgaps` toggle (default not stated in docs) | Not documented for video. HTML frames + `updatemenus`; smooth transitions only for `scatter`/`bar` ([animations](https://plotly.com/python/animations/)). Static images need Kaleido ≥ 1 plus Chrome ([export](https://plotly.com/python/static-image-export/)). | none | MIT; browser/WebGL (8–16 contexts per page) |
| phaseportrait 1.3.3 ([PyPI](https://pypi.org/project/phaseportrait/), [docs](https://phaseportrait.github.io/)) | **No.** Needs a `dF` function and integrates with its own fixed-step RK4 (`Trajectories3D(dF, …, runge_kutta_step=0.01)`). | both | n/a | not documented | not documented | vector-field streamlines, nullclines, cobweb, sliders | MIT; NumPy + Matplotlib |

## Conclusions → smallest useful PhasePulse feature set

**Real gaps** (none of the five tools documents these):

1. A solver-free path from files or arrays (CSV, NPZ, xarray, a `solve_ivp` result, JAX output, a
   Julia/Rust export) to a phase portrait or movie. All three domain tools require a model.
2. Time semantics as a contract: ragged, independently and irregularly sampled trajectories; strict
   order validation; animation frames placed by physical time, with frame index and video seconds kept
   separate.
3. Units, labels and provenance written into every output (metadata sidecar).

**Small gaps.** These add value through policy and reporting, not new drawing code:

4. NaN gaps: Matplotlib and Makie already break lines at NaN. PhasePulse adds validation, explicit
   segment geometry, isolated-point retention and gap counts.
5. Bounded-memory movies: Matplotlib's `FFMpegWriter` already streams. PhasePulse adds defaults (fixed
   global limits, deterministic camera), avoids accumulating GIF frames, and in M3 adds
   viewport-aware decimation.

**Unproven.** Rust geometry acceleration has to be measured before any benefit is claimed. Slice 1 puts
validation and segmentation in Rust to establish the real boundary that the animation kernels will
reuse. No speed claim is made.

**Delegate, do not reimplement:** rasterisation and vector output (Matplotlib), ffmpeg piping
(`FFMpegWriter`), 3D line drawing (`mplot3d`), optional HTML (Plotly with `connectgaps=False`),
encoding (system ffmpeg, never bundled).

**Never touch:** vector fields, nullclines, Lyapunov exponents, bifurcations, Poincaré sections,
basins, attractor detection. These belong to DynamicalSystems.jl, pynamicalsys and phaseportrait.
