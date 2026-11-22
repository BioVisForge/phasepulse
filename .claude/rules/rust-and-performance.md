---
description: Rules for Rust kernels, PyO3 boundaries and reproducible performance work
paths:
  - "rust/**/*"
  - "src/**/*.py"
  - "benchmarks/**/*"
---
# Rust performance

- Rust core must be meaningfully exercised by the public Python API (not a disconnected native demo).
- Prefer compact contiguous numeric buffers, immutable borrowed views when safe, checked indexing and bounded intermediate allocations.
- Use `numpy`/PyO3 interfaces with explicit ownership/lifetimes and GIL handling; do not claim zero copy without proving it.
- Avoid crossing FFI once per point or once per segment. Batch frame geometry generation and reuse buffers where beneficial.
- Parallelism is optional after benchmarking; no unsafe shared mutable NumPy views or race-prone Python callbacks.
- Rendering and encoding can dominate processing. Benchmark ingestion, geometry, Python transfer, rendering and encoding separately.
- For frame streaming, hold bounded frame buffers; never build all rendered frames in RAM.
- Benchmark both dense uniform time grids and ragged trajectories. Account for allocator overhead and output fidelity.
- Any acceleration claim includes machine spec, dataset sizes, shape, dtype, version, warmups, iterations and exact baseline.
- Review borrowed data lifetime across the native/Python boundary; never create dangling pointers to temporary NumPy memory.
