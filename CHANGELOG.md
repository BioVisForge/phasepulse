# Changelog

All notable changes are listed here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow semantic versioning once released.

## [Unreleased] — 0.1.0.dev0 (not published)

### Added
- 2D and 3D static phase portraits (SVG, PNG, PDF) of precomputed trajectories, with ragged,
  irregular time, gap-aware lines, start/end markers, fixed 3D camera, light and dark themes, and
  contrast-safe default line styles (≥ 3:1 against the background).
- Physical-time animations (GIF, MP4): frames spaced evenly over the shared time range, a time
  cursor that never interpolates, a trail option, a head marker, and the time label in the title.
  Encoding streams through ffmpeg; without ffmpeg, GIF falls back to Pillow, capped at 300 frames.
- Inputs: CSV/TSV, NPZ, NumPy (single, ragged, dense), pandas, xarray, SciPy `solve_ivp` results,
  JAX arrays (tested on CPU); Julia and Rust export examples.
- Metadata sidecar for every output (input hash, axes, units, gaps, transformations, encoder and
  palette); all-or-nothing output publishing.
- Rust core: time validation, gap segmentation, bounds, time cursor, segment clipping, opt-in
  pixel-space decimation (RDP, 2D) with measured deviation.
- CLI: `phasepulse plot`, `animate`, `validate`.

### Known limitations
- See `docs/limits.md`.
