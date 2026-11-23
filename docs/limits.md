# Limits and open issues

- **GIF does not stream.** Pillow keeps every frame in memory, so GIF output is capped at 300
  frames (about 337 MiB peak at 720×600). This is an open deviation from the project's streaming
  rule; MP4 streams. See `decisions/0005-gif-memory-deviation.md`.
- **GIF colours are approximate.** Pillow's palette mapping shifts some colours (pure white becomes
  `#fcfcfc`). MP4 and static figures are not affected.
- **3D depth order is approximate** (per trajectory, not per segment).
- **Decimation is 2D-only** and does not preserve topology.
- **CSV reading is pure Python** and is the slowest stage: on the benchmark host a 849 MB CSV
  (10 M rows) took 62.7 s and 2.1 GB peak memory, against 1.25 s for the same data as NPZ. Prefer
  NPZ for large data.
- **Light-theme contrast:** Okabe–Ito colours 5–7 (orange, sky blue, yellow) are below 3:1 contrast
  on white, so with five or more trajectories some lines are hard to see.
- **JAX input is experimental** (tested locally against real JAX, not yet in CI).
- **No interactive HTML viewer** (deferred).
- **No out-of-core path:** data must fit in memory.
