# Round 3 report: animations (PROMPTS/02)

**Date:** 2026-11-22 · **Branch:** `feat/v0.1-core` (not pushed) · Evidence script:
`make_evidence.py` in this folder (`uv run python docs/reports/round-03/make_evidence.py out/round-03`).

## User decisions → implementation → evidence

| # | Decision | Implementation | Tests / evidence |
|---|---|---|---|
| 1 | Clip at cursor; draw up to **and including** the cursor sample; never a partial segment out to frame time | Rust `geometry::clip_segments` (new; one call per frame) clips the gap-split segments to rows `[lo, cursor+1)`. Frames place no vertex at the frame time. | Rust golden + proptest against a row mask; `test_each_frame_matches_the_rust_cursor_and_draws_exactly_up_to_it` checks drawn polylines against a naive oracle for every frame of 3 fixtures; `test_running_trajectory_head_sits_on_cursor_sample` (head at t=3 for frame t=3.5) |
| 2 | Cursor on a gap: no head; line stops at the gap | Head hidden when the cursor sample has a nonfinite selected coordinate | `test_cursor_on_gap_hides_head_and_line_stops_at_gap`; montage row 2, middle frame (t=5, cursor 10 = NaN sample: no head, line ends at sample 7) |
| 3 | After the end: frozen at the last sample and marked ended. Before the start: nothing | `ended = frame_time >= t_last`; end marker shown, head hidden. With `trail`, an ended trajectory keeps the window it had at its last sample. Not started (cursor −1) ⇒ empty line, no markers | `test_after_end_trajectory_is_frozen_and_marked_ended`, `test_before_first_sample_nothing_is_drawn`, `test_ended_trajectory_with_trail_stays_frozen` |
| 4 | Frames spread evenly over the shared `[t_min, t_max]`; never per trajectory; fps plus duration or n_frames; frame times in metadata | `plan_frames`: `np.linspace(t_min, t_max, n)` (exact endpoints); `n = round(fps·duration)` or `n_frames`; neither ⇒ 5 s; both ⇒ error. `animation.frame_times` holds every frame's time | `test_frames_span_one_shared_time_range`, `test_plan_option_errors`, `test_n_frames_from_duration_and_default` |
| 5 | GIF via Pillow first; MP4 only with ffmpeg; clear error, no fallback; no speed claims | `GifSink` (Pillow, one fixed palette from the final frame) and `Mp4Sink` (ffmpeg pipe, libx264 CRF 18, yuv420p, even-size padding, bitexact flags). Both write to a temp name and rename on success. Without ffmpeg ⇒ `EncoderNotFoundError` before any rendering, CLI exit 2 | `test_mp4_without_ffmpeg_fails_clearly_and_writes_nothing`, `test_cli_animate_mp4_without_ffmpeg_exits_2`, `tests/test_encode.py` (fake ffmpeg failing or exiting early, interrupt mid-GIF ⇒ no partial file) |
| 6 | Cursor matches Rust per frame; final frame = static; same input ⇒ same frames | — | Per-frame comparison with an **independent** `sample_cursor` call at each frame time. Final frame vs static: identical polylines, markers and limits, and **pixel-identical plotting area** in 2D and 3D (the legend adds only a "current sample" entry); with markers off, the **whole figure** is pixel-identical. RGBA frames identical across runs; **GIF and MP4 bytes identical across runs** |
| 7 | Animation metadata ⊇ static metadata + fps, n_frames, frame times, cursor at first/middle/last frames | `meta["animation"]` = fps, n_frames (+ source), duration_s, time_range, frame_time_mapping, frame_times, cursor_rule, ended_rule, head_marker, trail, `cursor.{first,middle,last}` = `{frame, time, cursor: {id: index}}`, encoder facts | `test_gif_frames_timing_and_metadata` (cursor entries re-derived with Rust; all static keys present) |

## Inspected artifacts (decoded from the written files)

`frames_first_middle_last.png` in this folder shows the first, middle and last frames of
`orbit_2d.gif`, `gaps_2d.mp4` and `orbit_3d.gif` (trail 4). These were decoded from the files with
Pillow and ffmpeg, not taken from memory.

| File | Frames | Size | Timing | Codec |
|---|---|---|---|---|
| `orbit_2d.gif` | 41 | 480×400 | 100 ms/frame | GIF (Pillow 13.0.0) |
| `orbit_3d.gif` | 41 | 480×400 | 100 ms/frame | GIF |
| `gaps_2d.mp4` | 41 (ffprobe `-count_frames`) | 480×400 | 10/1 fps | h264, yuv420p |

Observed and correct: at t = 0 both orbit trajectories start at (1, 0), so one head marker covers
the other and both start markers.

## Memory: GIF does not stream

Pillow 13.0.0's `_write_multiple_frames` keeps every palettised frame in a list until the file is
written (read in its source; `GifImagePlugin.py`). Pillow also merges consecutive identical frames
(their durations are summed). With the time label on, frames always differ; `frames_in_file` in the
metadata reports what was actually written.

Peak RSS of the largest process (Python or ffmpeg) per render, 600×500 px frames, one run each, Linux
x86_64, Python 3.12.10:

| Frames | GIF (Pillow) | MP4 (ffmpeg pipe) |
|---|---|---|
| 25 | 99.3 MiB | 127.6 MiB |
| 100 | 140.1 MiB | 172.5 MiB |
| 400 | 314.3 MiB | 178.1 MiB |

GIF grows about 0.58 MiB per frame. That **violates the "no all-frames-in-RAM" goal** of
`PROMPTS/02` and is a consequence of using Pillow; GIF stays as decided, and this is disclosed in the
metadata (`encoder.buffering`) and here. MP4 levels off (x264's look-ahead fills, then stays flat).
These are single measurements, not benchmarks, and say nothing about speed.

## Other defects found and fixed this round

- **Legend width changed the layout**: the first head label, "current sample (t ≤ frame time)",
  was wider than the static legend, so the axes shrank and the final frame did not match the static
  plot (failed test). Now the label is "current sample" and it only appears next to the wider
  start/end entries, so the layout is the same by construction.
- **Leaked ffmpeg pipe on abort**: found by the failure-path tests (`ResourceWarning`); `abort()` now
  closes stdin.
- **Trail on ended trajectories kept sliding**: found by visual inspection of the 3D trail
  animation; fixed (decision 3) and pinned by a test.

## Gates (final tree)

`cargo fmt --check` PASS · `cargo clippy --all-targets --all-features -D warnings` PASS · `cargo test`
48 passed · `ruff check` + `ruff format --check` PASS · `mypy --strict` PASS (16 files) · `pytest`
216 passed, 1 skipped (real JAX not installed in the dev env), 1 xfailed (documented 3D limitation);
coverage reported below.

## Deferred / not done

- **Interactive HTML (Plotly): deferred, not started.** `PROMPTS/02` makes it optional; it was not in
  this round's decisions.
- Layout is frozen after the first frame; the time label sits in the bottom-left figure corner,
  outside the layout. Long titles or labels are not wrapped.
- The trail window uses `t > frame_time − trail` (strict on the left), as documented in the
  `frame_states` docstring.
