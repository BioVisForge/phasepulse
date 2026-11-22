# 0005 — Open deviation: GIF output does not stream (buffers frames in memory)

**Status:** accepted as an **open deviation** (user decision, 2026-11-22). Not resolved. Tracked as
`DEVIATION (open)` in `docs/reports/release-gate-matrix.md`, never as PASS.

## Rules departed from

- `PROMPTS/02_ANIMATION_AND_INTERACTIVE.md`: "Provide GIF/MP4 animation with explicit model-time
  control and a **streaming encoder interface, no all-frames-in-RAM accumulation**."
- `.claude/rules/rust-and-performance.md`: "For frame streaming, hold bounded frame buffers; **never
  build all rendered frames in RAM**."

## What PhasePulse does instead

GIF output uses Pillow (user decision, round 3). Pillow 13.0.0's multi-frame GIF writer
(`GifImagePlugin._write_multiple_frames`) keeps every palettised frame in a list until the file is
written. PhasePulse never keeps RGBA frames; Pillow keeps palettised ones (about width × height
bytes per frame).

**Mitigation (bounds memory; does not remove the deviation):** GIF output is capped at
`GIF_MAX_FRAMES = 300`, checked before any data is read or rendered (user decision, round 4); there
is no override. Measured peak RSS at the cap with the default 720×600 frames: 331.7 / 335.7 /
337.1 MiB (3 runs, round 5), below the 500 MiB threshold the user set for lowering the cap to 200.

MP4 output **does** stream (one RGBA frame at a time into an ffmpeg pipe) and satisfies both rules.

## Consequences

- `PROMPTS/02` is **not complete** while this deviation is open.
- Metadata states it: `animation.encoder.buffering` and `animation.encoder.max_frames`.

## Path to closing it

Round 5 measures a streaming GIF path: ffmpeg's GIF muxer fed frame by frame with one fixed palette
(`paletteuse`), with capped Pillow as the fallback when ffmpeg is absent. The numbers go to the user
**before any product change** (`docs/reports/round-05/`).
