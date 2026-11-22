# 0003 — Architecture: Rust core (PyO3/maturin) + small Python facade

**Status:** accepted (2026-11-22). Refines `references/ARCHITECTURE.md`. Layout mirrors the audited
siblings (`docs/decisions/brand-audit.md`) so the three packages build and release the same way.

## Repository layout

```
Cargo.toml                 workspace, members = ["rust"]
rust/Cargo.toml            crate `phasepulse` (publish = false), lib name `_rust`, cdylib + rlib
rust/src/lib.rs            module wiring; pure-Rust modules have no PyO3 types
rust/src/trajectory.rs     layout checks, time validation (S2)
rust/src/geometry.rs       finite-run segmentation (S3/S4), bounds (S6)
rust/src/python.rs         the only PyO3 file: borrow → detach (release GIL) → compute → return
pyproject.toml             maturin backend, python-source = "src", module phasepulse._rust
src/phasepulse/
  __init__.py              public API re-exports
  _core.py                 typed wrappers around phasepulse._rust (+ error mapping)
  errors.py                PhasePulseError hierarchy
  model.py                 TrajectorySet (data model, no rendering)
  io.py                    CSV/TSV (later NPZ, pandas, xarray, SciPy, JAX adapters)
  geometry.py              PreparedGeometry: Rust results → per-trajectory segment views
  render.py                Matplotlib 2D/3D static renderer (Agg backend, deterministic SVG)
  api.py                   plot_phase / validate_trajectories (later animate_phase)
  metadata.py              sidecar construction + writing
  cli.py                   argparse CLI
tests/                     pytest; rust unit tests live in rust/src/*.rs
```

## Data flow (slice 1)

```
CSV ──io.read_csv──► TrajectorySet (contiguous float64, offsets)
        │                     │
        │          _core.validate_time  ──► Rust trajectory::validate_time   (one FFI call, GIL released)
        ▼                     │
plot_phase(axes) ─► _core.prepare_geometry ──► Rust geometry::segments + finite_bounds (one FFI call)
        │                     │ returns segment index arrays + bounds + gap counts (O(#segments))
        ▼                     ▼
render.render_static (Matplotlib LineCollection per trajectory; views into the original buffer)
        ▼
out.svg + out.svg.metadata.json  →  PlotResult
```

## Boundary rules

- **One FFI crossing per operation, never per point/segment/trajectory.** Inputs: borrowed
  `PyReadonlyArray` slices (`as_slice()` requires C-contiguity; Python guarantees it with
  `np.ascontiguousarray(..., dtype=float64)` — a copy happens there only if the caller's array was not
  already contiguous float64, and that is documented, not hidden). Outputs: small owned `Vec`s moved into
  NumPy (`into_pyarray`), size O(segments), not O(points).
- GIL is released (`py.detach`) during the numeric loop; the borrowed slices outlive the closure because
  the `PyReadonlyArray` guards are held by the caller frame.
- Rust returns structured errors (`kind`, `trajectory`, `sample`, values); Python turns them into
  `PhasePulseError` subclasses with file-line context. Rust never formats user-facing guidance about
  Python APIs.
- No `unsafe`. No threads until a benchmark shows the scan dominates (it will not for static plots).

## Why Rust does what it does in slice 1

Validation and segmentation are O(N) scans that must run on every plot and, in Milestone 2, on every
frame window. They are the same kernels animation will reuse (time-cursor binary search, windowed
segmentation, LOD). Putting them in Rust now establishes the real boundary rather than a disconnected
native demo (`.claude/rules/rust-and-performance.md`). No speed claim is made for slice 1; the
benchmark protocol (`references/PERFORMANCE_PROTOCOL.md`) runs in Milestone 3.

## Renderer

Matplotlib with the non-interactive Agg/SVG backends (no GUI requirement, no FFmpeg for static
output). 2D: one `LineCollection` per trajectory built from **views** `values[start:end, cols]`;
isolated points via `scatter`. 3D (M1): `mpl_toolkits.mplot3d` `Line3DCollection`, fixed `elev/azim`
recorded in metadata; Matplotlib 3D has no true depth sorting between collections — documented as a
limitation. Deterministic SVG: `rcParams["svg.hashsalt"]` fixed and `metadata={"Date": None}`.

## Python ↔ version pins (verified 2026-11-22 against crates.io / PyPI)

pyo3 0.30.1 + numpy (crate) 0.30.0, `abi3-py311`; maturin 1.16 (build requirement `>=1.9,<2`);
runtime numpy ≥ 1.26, matplotlib ≥ 3.8. Pins confirmed only after the local smoke build in slice 1
(see `docs/reports/slice-01-csv-to-svg.md`).
