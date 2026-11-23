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
  geometry.py              PreparedGeometry: Rust results → per-trajectory segment row ranges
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
render.render_static (Matplotlib LineCollection per trajectory; copies of the selected columns)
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

## What Rust actually does (status 2026-11-22, slices S1–S3)

Rust does **two things**, each one FFI call per plot, GIL released during the scan:

| Kernel | Input (borrowed) | Output (owned, moved to NumPy) | Work |
|---|---|---|---|
| `validate_time` | `time[N]`, `offsets[T+1]` | first issue or `None` (5-tuple) | offsets form a partition with no empty trajectory; time finite and strictly increasing per trajectory |
| `prepare_geometry` | `values[N, S]`, `offsets`, selected columns | segment `start/stop/trajectory` arrays (O(segments)), per-trajectory NaN/inf counts, `bounds[k, 2]` | maximal runs of samples with all selected coordinates finite; min/max over those drawable samples |

Everything else is **Python**:

- **CSV/TSV parsing is pure Python** (`csv` module + `float()` per cell). It has not been profiled
  and is expected to dominate on large files. The NPZ, pandas, xarray, SciPy and JAX adapters are
  NumPy/Python.
- Grouping long-form rows by trajectory (`group_long_form`: stable `argsort`, one permutation copy).
- Axis selection, metadata, rendering (Matplotlib) and the CLI.

Copies, stated precisely: (1) readers build new float64 arrays (and copy once more through the grouping
permutation when a trajectory column is used); (2) `TrajectorySet` keeps a read-only **view** when it
receives C-contiguous float64 and copies otherwise; `from_arrays` copies by default; (3) the Rust
kernels read the NumPy buffers through `PyReadonlyArray::as_slice`, which borrows them — no copy by
construction, **not measured**; (4) Rust results are moved into NumPy without copying; (5) the renderer
copies the selected columns of each segment (`values[a:b][:, cols]` is fancy indexing) and Matplotlib
keeps its own path arrays. So drawn coordinates exist about twice in memory during rendering.

These kernels are in Rust because animation (Milestone 2) needs the same scans per frame window, along
with a time cursor and LOD. No speed claim is made. The benchmark protocol
(`references/PERFORMANCE_PROTOCOL.md`) will decide whether more work moves to Rust, starting with the
CSV reader if profiling shows it dominates.

## Rust documentation

Every public Rust item is documented (`missing_docs = "deny"` in `rust/Cargo.toml`). The
rustdoc reference is built by `scripts/build_docs.sh` together with the Zensical site and
published under `rust-api/`. The Rust API is internal; the Python API is the public interface.

## Renderer

Matplotlib with the non-interactive Agg/SVG backends (no GUI requirement, no FFmpeg for static
output). 2D: one `LineCollection` per trajectory built from copies of `values[start:end, cols]`;
isolated samples via `plot` markers. 3D: `mpl_toolkits.mplot3d` `Line3DCollection` with fixed
`elev/azim` recorded in metadata. Depth ordering is per trajectory, by nearest point, so it is
approximate (`render.depth_sorting`). A strict-xfail test reproduces a wrong ordering at a crossing.
`path.simplify=False` is active while artists are built and saved; otherwise Matplotlib drops
vertices of paths with ≥ 128 vertices. Deterministic SVG: fixed `svg.hashsalt`, glyphs as paths,
no date metadata.

## Python ↔ version pins (verified 2026-11-22 against crates.io / PyPI)

pyo3 0.30.1 + numpy (crate) 0.30.0, `abi3-py311`; maturin 1.16 (build requirement `>=1.9,<2`);
runtime numpy ≥ 1.26, matplotlib ≥ 3.8. Pins confirmed only after the local smoke build in slice 1
(see `docs/reports/slice-01-csv-to-svg.md`).
