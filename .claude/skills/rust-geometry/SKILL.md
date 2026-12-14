---
name: rust-geometry
description: Implement and performance-test PhasePulse native trajectory geometry kernels using Rust, PyO3 and maturin with bounded memory and scientific fidelity.
---
# Rust geometry engine

Read `references/ARCHITECTURE.md` and `references/PERFORMANCE_PROTOCOL.md`. Write a minimal tested Rust kernel before optimizing.

Rust concerns: numeric validation and indexing, min/max scans, per-trajectory time lookup, segment boundaries, viewport clipping, deterministic LOD geometry, gap-preserving decimation and frame-oriented batching. A 3D trajectory has 3D coordinates even when display projection is 2D.

Correctness first: no off-by-one at frame time, no segment through missing values, no new line connection across trajectories, retain endpoints, no hidden value sorting, deterministic results where required. Add tests for ragged times, pauses, duplicate times, NaNs, ±inf, negative coordinates, tiny/huge scales and degenerate paths.

Measure native compute separately from render/encode. Report CPU, peak RSS, wall time, input shape, frame count, output image size and error/fidelity. Never compare debug Rust against optimized Python or omit a slow native→Python copy.

Use stable Rust APIs and current compatible PyO3/numpy/maturin versions, selected after a minimal wheel smoke test. Avoid `unsafe` without a documented proof and review.
