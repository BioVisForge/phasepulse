# Limits and open issues

- **GIF without ffmpeg does not stream.** With ffmpeg installed, GIF frames stream through ffmpeg
  (no frame limit). Without it, PhasePulse falls back to Pillow, which keeps every frame in memory,
  so the fallback is capped at 300 frames (about 337 MiB peak at 720×600). This is the one open
  deviation from the streaming rule (`decisions/0005-gif-memory-deviation.md`).
- **GIF colours are limited to one fixed 256-colour palette** taken from the final frame. Both
  encoders use the same palette; white, text and data colours are exact.
- **3D depth order is approximate** (per trajectory, not per segment).
- **Decimation is 2D-only** and does not preserve topology.
- **CSV reading is pure Python** and is the slowest stage (see [Performance](performance.md));
  use NPZ or xarray for large data. A faster CSV reader is planned after the first release.
- **Line colours:** each theme uses only the Okabe–Ito colours with at least 3:1 contrast
  against its background (light: 4, dark: 7); further trajectories switch to dashed, dotted and
  dash-dot lines. Combinations repeat after 16 (light) or 28 (dark) trajectories.
- **JAX input is tested on CPU only** (CI, jax 0.12.1); GPU and TPU arrays are untested.
- **No interactive HTML viewer** (deferred).
- **No out-of-core path:** data must fit in memory.
