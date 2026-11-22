# PhasePulse architectural decision record (proposal)

## Core boundary

```
precomputed array / dataframe / file
    -> Python input adapter + schema validation
    -> compact canonical numeric arrays + labeled metadata
    -> Rust PyO3 kernels (indexing, geometry, clipping, LOD, frame batches)
    -> renderer adapter (2D Matplotlib; selected 3D backend)
    -> static figure / streamed animation / optional interactive HTML
    -> metadata record + exact provenance
```

No solver, bifurcation/continuation engine, or visualization web framework.

## Rust modules (guide, not mandatory file scaffold)

- `trajectory`: numeric layout, validation, offsets and per-trajectory metadata.
- `temporal`: binary-search time cursor, frame sample selection, irregular interpolation policy.
- `geometry`: contiguous run segmentation, clipping, bbox/extrema, projections and 2D/3D vertex batches.
- `lod`: fidelity-controlled decimation, including explicit endpoint/gap handling.
- `streaming`: bounded frame preparation and reusable buffers.
- `python`: small PyO3 API, error conversion, safe ownership and GIL handling.

Keep heavy Python adapters on Python side. Optimize hot kernels with realistic benchmarks before adding concurrency, SIMD or GPU. Rust code with small Rust+Python tests is preferable to 20 unrelated modules.

## Renderers

- Stable default: Matplotlib for 2D static vector outputs and video (FFmpeg when available).
- 3D MVP: Matplotlib with explicit display/performance limitations; benchmark. A later selectable GPU backend (e.g. VisPy/PyVista) is justified only if 3D volume of points requires it.
- Optional interactivity: Plotly/HoloViz for small/moderate preselected/decimated data; report HTML size and client-side limits. This must be independently switchable.
- Keep theme tokens and figure layout separate from native numeric geometry.

## Core UX

One line of Python or one CLI call from CSV + axes to a real file. Simple defaults, discoverable options and errors naming wrong column/shape. No hidden modeling assumptions, no missing units silently invented.

## Explicit non-goals

No phase-space topology inference, no model integration, no vector-field estimation from data, no equilibrium or Lyapunov calculations, no discovered attractor labels, no automatic dimensionality reduction. Overlay externally calculated fields/points only if source and meaning are supplied.
