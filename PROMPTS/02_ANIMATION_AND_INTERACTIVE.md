# Milestone 2 — phase-space movies and optional interactive views

Develop true 2D/3D phase portraits using sampled paths and stable axes/camera. Provide GIF/MP4 animation with explicit model-time control and a streaming encoder interface, no all-frames-in-RAM accumulation. Use Rust for frame-indexing, geometry batches, gaps and LOD; use mature plotting/export backend for figure composition.

Test periodic orbit, damped spiral, 3D trajectory, multiple overlaid paths, sharp corners, irregular time, missing intervals and animations with fixed limits. Validate first/middle/last frames, frame count and codec error messages. Make trails and progress markers configurable; no inferred vector field.

An interactive HTML viewer is optional. Try Plotly/HoloViz first and impose practical payload/decimation warnings. If it risks destabilizing v0.1, document as deferred—not complete.

Run full test suite and inspect real generated artifacts. Compare API/CLI syntax and visual conventions to the audited sibling packages.
