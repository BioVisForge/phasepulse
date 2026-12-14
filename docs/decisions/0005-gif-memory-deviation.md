# 0005 — Open deviation: GIF output does not stream (buffers frames in memory)

**Status (updated 2026-11-23, round 6):** **closed for the ffmpeg path, still open for the Pillow
fallback only.** When ffmpeg is installed, GIF frames stream through an ffmpeg pipe with a fixed
palette (`FfmpegGifSink`): one RGBA frame in memory at a time, no frame cap. Only the fallback
(ffmpeg absent) still buffers frames and is capped. Tracked in `docs/reports/release-gate-matrix.md`
as **PASS (ffmpeg path)** plus **DEVIATION (open, Pillow fallback)**.

History: accepted as an open deviation on 2026-11-22 (Pillow-only GIF); narrowed on 2026-11-23 by
user decision.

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

## Round 6 resolution (user decision)

- GIF uses ffmpeg (`paletteuse=dither=none`) with one fixed palette whenever ffmpeg is on PATH.
  Measured in round 5: ffmpeg's own peak about 73 MiB, flat for 100/300/600 frames.
- The capped Pillow fallback uses the **same** palette with an exact NumPy colour mapping, so it no
  longer greys whites. It still buffers frames: this is the remaining open deviation.
- Metadata records `encoder` (`ffmpeg` or `pillow`), `fallback_reason`, the palette (method, entries,
  mapping, SHA-256), ffmpeg version and arguments, the stored frame delays, and `max_frames` (fallback
  only).

## Path to closing it (historical)

Round 5 measures a streaming GIF path: ffmpeg's GIF muxer fed frame by frame with one fixed palette
(`paletteuse`), with capped Pillow as the fallback when ffmpeg is absent. The numbers go to the user
**before any product change** (`docs/reports/round-05/`).
