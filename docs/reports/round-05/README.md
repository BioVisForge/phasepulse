# Round 5 report: decisions from round 4, the GIF deviation, PROMPTS/03

**Dates:** 2026-11-22/23 · **Branch:** `feat/v0.1-core` (not pushed) · All commands run with
`set -o pipefail`.

## 1. Decisions from round 4

| # | Decision | Result | Evidence |
|---|---|---|---|
| 1 | Animation dpi 100 → 120; re-measure peak memory at 300 GIF frames; lower the cap to 200 if above 500 MiB | Default 120 (API and CLI). Peak RSS at 300 frames, 720×600: **331.7 / 335.7 / 337.1 MiB** (3 runs), below 500 MiB, so **the cap stays at 300**. Re-measured in the GIF study: 337.2 / 335.3 / 338.4 MiB. | `test_animation_default_dpi_is_120_like_the_siblings`; `gif_streaming_results.json` |
| 2 | OSError on output → exit 2; never a partial file | `OutputSet` stages every file (figure/animation + metadata) as `.<name>.partial` and publishes all together; any failure removes all staged files and rolls back already-renamed ones. `OutputError` (a `PhasePulseError` and an `OSError`) → exit 2; the CLI also maps `OSError` on input to exit 2. | `tests/test_outputs.py`: disk full mid-save, metadata failure (figure not published), GIF + metadata failure, read-only output directory (CLI, plot and animate), unreadable input, rollback when the second rename fails |
| 3 | `to_dict()`; JSON and metadata from one source | `metadata.summary(meta)` builds the JSON from the same dict that is written to the sidecar; `PlotResult.to_dict()`, `AnimationResult.to_dict()` and the CLI's JSON output use it. | `tests/test_results.py` compares overlapping fields with the *written* sidecar through an independent key mapping |
| 4 | fps stays 20 | unchanged | — |
| 5 | Time label in the title, axes layout unchanged, final-frame/static pixel match kept | The layout is computed **once per scene with a canonical title** (the user's title, or an invisible placeholder that reserves the same line), then frozen; the real title is set afterwards, and animation frames change only the title text. | `test_time_label_in_title_keeps_axes_identical_to_static` (2D/3D × with/without title): every frame's axes position equals the static plot's; the final frame matches the static plotting area pixel for pixel |

**Side effect of decision 5:** a static plot **without** a title now reserves an empty title line
(about 0.2 in at the top), so it has the same layout as its animation. Measured before choosing:
an invisible `" "` title reserves exactly the height of `"t = 0 s"`; a real title such as
`"Orbit — t = 14.25 s"` differs by about 0.2 % of the height, which is why the layout is frozen
rather than recomputed.

## 2. Status correction: PROMPTS/02 is not complete

- Decision record: `docs/decisions/0005-gif-memory-deviation.md`. It names `PROMPTS/02` ("streaming
  encoder interface, no all-frames-in-RAM accumulation") and `.claude/rules/rust-and-performance.md`
  ("never build all rendered frames in RAM") as the rules being departed from.
- Release-gate matrix: `docs/reports/release-gate-matrix.md` lists it as **DEVIATION (open)**, not
  PASS. The Plotly viewer is listed as **DEFERRED (not complete)**.

## 3. Streaming GIF measurement (numbers only; no product change)

Identical PhasePulse frames (720×600, `examples/phase_orbit.csv`) through three encoders. Script:
`gif_streaming_measure.py` + `gif_streaming_supplement.py`; raw data in the two JSON files.

| | Pillow (current) | ffmpeg, fixed palette (streams) | ffmpeg palettegen+paletteuse |
|---|---|---|---|
| Python peak RSS, 100 / 300 / 600 frames | 172.5 / **337.2, 335.3, 338.4** / 585.7 MiB | 89.1 / 88.6, 88.8, 90.3 / 88.7 MiB | 90.3 / 87.9, 87.0, 89.8 / 85.1 MiB |
| ffmpeg peak (VmHWM), 100 / 300 / 600 frames | — | **73.3 / 73.1, 73.3, 73.4 / 73.5 MiB** (flat) | 232.3 / 566.9, 565.9, 563.7 / 1071.4 MiB (`ru_maxrss`; grows: buffers frames) |
| Wall time, 300 frames (median [min–max], 3 runs) | 30.6 s [28.1–31.4] | 25.0 s [24.7–33.8] | 29.4 s [27.0–29.9] |
| File size, 300 frames | 837,763 B | 304,114 B | 302,608 B |
| Pixels exactly equal to the rendered frames (frames 0, 150, 299) | **2.3 %** | 98.7 % | 98.4 % |
| Mean / max abs error vs rendered frames (0–255) | 2.91 / 43 | 0.015 / 50 | 0.018 / 25 |
| Frames in file / byte-identical across runs | 300 / yes | 300 / yes | 300 / yes |

Notes:

- The ffmpeg `ru_maxrss` figure for the fixed-palette path (in the JSON) equals the Python RSS
  because `ru_maxrss` of a forked child counts the parent's pages before `exec`. The `VmHWM` row
  (sampled from `/proc/<pid>/status` after every frame) is ffmpeg's own peak.
- **Pillow's current GIF output is the inexact one**: its palette lookup maps pure white to
  `#fcfcfc` and shifts other colours. This is visible as an off-white GIF background in
  `themes_light_dark.png`. The Okabe–Ito data colours were exact in all three encoders.
- Wall time is dominated by rendering frames, which is the same work in all three columns. No
  speedup is claimed.
- palettegen needs the whole stream before it emits a palette, so it buffers inside ffmpeg; it does
  **not** satisfy the streaming rule.

**Decision needed (not acted on):** the ffmpeg fixed-palette path streams (flat memory) and is more
faithful to the rendered frames; capped Pillow would remain the fallback when ffmpeg is absent.

## 4. Performance (references/PERFORMANCE_PROTOCOL.md)

Harness: `benchmarks/run_benchmarks.py` with datasets from `benchmarks/datasets.py` (seeded,
solver-free). Release build of the extension (`maturin develop --release`, stripped `.so`). Each
(dataset, mode) runs in a fresh process; every stage gets 1 warm-up and 3 timed runs, reported as
median [min–max]. Peak RSS is the worker's own `VmHWM` (`/proc/self/status`). The ffmpeg column is
`ru_maxrss` of children, which includes the forking worker's pages, so it is only an **upper
bound**. Raw data: `benchmarks.json`.

**Measurement fault found and fixed.** The first run reported `ru_maxrss`, which a forked child
inherits from its parent, the runner. Values such as 1504.2 MiB for every mode after the large
dataset were the runner's size, not the workers'. That run is kept as
`out/benchmarks_run1_contaminated_rss.json` (not committed) and was replaced by a full second run.
Timings of the two runs agree.

Machine: AMD EPYC 7451 24-Core Processor, 96 logical CPUs, 527867664 kB RAM; Linux-7.0.0-43-generic-x86_64-with-glibc2.43
Python 3.12.10, NumPy 2.5.5, Matplotlib 3.11.2, Pillow 13.0.0, phasepulse 0.1.0.dev0, rustc 1.95.0 (59807616e 2026-04-14) (release (maturin develop --release)); ffmpeg version 8.0.1-3ubuntu2 Copyright (c) 2000-2025 the FFmpeg developers
Seeds: {'small': 1, 'medium': 2, 'large': 3, 'ragged': 4, 'worst': 5, 'huge_native': 6}

| dataset | mode | stage | median s [min-max], 1 warm-up + 3 runs | peak RSS MiB (worker VmHWM / ffmpeg upper bound) | sizes |
|---|---|---|---|---|---|
| small | ingest | csv_read_csv_total | 0.002022 [0.001995-0.002099] | 75.5 / ≤0.0 | csv_bytes=18,670, npz_bytes=8,530 |
| small | ingest | npz_read_npz_total | 0.0008505 [0.0008211-0.0008993] |  |  |
| small | ingest | validate_time_rust | 1.974e-06 [1.864e-06-2.485e-06] |  |  |
| small | static | prepare_geometry_rust | 1.094e-05 [1.022e-05-1.528e-05] | 91.6 / ≤0.0 | renderer_copy_bytes=4,800, png_bytes=80,146, svg_bytes=36,251 |
| small | static | sample_cursor_rust_100_times | 3.928e-05 [3.557e-05-4.905e-05] |  |  |
| small | static | clip_segments_rust_one_frame | 4.167e-06 [3.687e-06-5.51e-06] |  |  |
| small | static | renderer_column_copies_python | 1.593e-05 [1.579e-05-1.883e-05] |  |  |
| small | static | scene_build_matplotlib | 0.07209 [0.07152-0.07289] |  |  |
| small | static | render_png_agg | 0.1028 [0.1013-0.1035] |  |  |
| small | static | render_svg | 0.0678 [0.0671-0.06926] |  |  |
| small | animate | animate_mp4_20_frames_total | 1.449 [1.419-1.543] | 92.3 / ≤143.4 | mp4_bytes=55,136 |
| small | animate | frames | 20 | | |
| small | animate | fps_rendered_median | 13.805718789525333 | | |
| medium | ingest | csv_read_csv_total | 8.763 [8.758-8.964] | 961.4 / ≤0.0 | csv_bytes=83,813,934, npz_bytes=32,003,286 |
| medium | ingest | npz_read_npz_total | 0.09859 [0.09669-0.1002] |  |  |
| medium | ingest | validate_time_rust | 0.00295 [0.002949-0.003085] |  |  |
| medium | static | prepare_geometry_rust | 0.01372 [0.01365-0.01405] | 192.8 / ≤0.0 | renderer_copy_bytes=15,961,728, png_bytes=242,512, svg_bytes=24,462,403 |
| medium | static | sample_cursor_rust_100_times | 0.002262 [0.002228-0.002285] |  |  |
| medium | static | clip_segments_rust_one_frame | 9.839e-06 [9.277e-06-1.417e-05] |  |  |
| medium | static | renderer_column_copies_python | 0.005479 [0.005439-0.01582] |  |  |
| medium | static | scene_build_matplotlib | 0.2789 [0.2624-0.388] |  |  |
| medium | static | render_png_agg | 0.6683 [0.6431-0.6878] |  |  |
| medium | static | render_svg | 0.7416 [0.7376-0.7483] |  |  |
| medium | animate | animate_mp4_20_frames_total | 7.537 [7.513-7.57] | 183.4 / ≤176.4 | mp4_bytes=231,997 |
| medium | animate | frames | 20 | | |
| medium | animate | fps_rendered_median | 2.6537161218960352 | | |
| large | ingest | csv_read_csv_total | 90.56 [89.3-94.5] | 8555.3 / ≤0.0 | csv_bytes=848,498,862, npz_bytes=320,025,286 |
| large | ingest | npz_read_npz_total | 1.245 [1.239-1.26] |  |  |
| large | ingest | validate_time_rust | 0.02921 [0.02921-0.02923] |  |  |
| large | static | prepare_geometry_rust | 0.1395 [0.1364-0.1407] | 946.6 / ≤0.0 | renderer_copy_bytes=160,000,000, png_bytes=239,146 |
| large | static | sample_cursor_rust_100_times | 0.05799 [0.05775-0.06795] |  |  |
| large | static | clip_segments_rust_one_frame | 1.877e-05 [1.693e-05-2.511e-05] |  |  |
| large | static | renderer_column_copies_python | 0.05368 [0.04853-0.159] |  |  |
| large | static | scene_build_matplotlib | 3.034 [2.981-3.05] |  |  |
| large | static | render_png_agg | 5.753 [5.711-5.77] |  |  |
| large | static | svg_skipped | 10000000 samples: SVG would hold every vertex as text | | |
| large | animate | animate_mp4_5_frames_total | 19.81 [19.74-19.82] | 683.3 / ≤683.3 | mp4_bytes=93,202 |
| large | animate | frames | 5 | | |
| large | animate | fps_rendered_median | 0.25238964299779465 | | |
| ragged | ingest | csv_read_csv_total | 16.99 [16.58-17.1] | 1700.6 / ≤0.0 | csv_bytes=159,231,078, npz_bytes=60,342,246 |
| ragged | ingest | npz_read_npz_total | 0.1859 [0.1854-0.1879] |  |  |
| ragged | ingest | validate_time_rust | 0.005608 [0.005571-0.005665] |  |  |
| ragged | static | prepare_geometry_rust | 0.02562 [0.02544-0.02598] | 284.3 / ≤0.0 | renderer_copy_bytes=30,168,080, png_bytes=226,039, svg_bytes=46,208,428 |
| ragged | static | sample_cursor_rust_100_times | 0.006807 [0.006789-0.006866] |  |  |
| ragged | static | clip_segments_rust_one_frame | 1.106e-05 [9.838e-06-1.484e-05] |  |  |
| ragged | static | renderer_column_copies_python | 0.02819 [0.01509-0.02965] |  |  |
| ragged | static | scene_build_matplotlib | 0.6223 [0.4789-0.7004] |  |  |
| ragged | static | render_png_agg | 1.463 [1.462-1.509] |  |  |
| ragged | static | render_svg | 1.319 [1.318-1.342] |  |  |
| ragged | animate | animate_mp4_20_frames_total | 19.26 [19.21-19.9] | 194.0 / ≤188.1 | mp4_bytes=325,998 |
| ragged | animate | frames | 20 | | |
| ragged | animate | fps_rendered_median | 1.0386283238480392 | | |
| worst | ingest | csv_read_csv_total | 8.709 [8.558-8.917] | 940.7 / ≤0.0 | csv_bytes=81,595,057, npz_bytes=32,001,446 |
| worst | ingest | npz_read_npz_total | 0.09953 [0.09874-0.1011] |  |  |
| worst | ingest | validate_time_rust | 0.00291 [0.002895-0.00291] |  |  |
| worst | static | prepare_geometry_rust | 0.01462 [0.01432-0.01484] | 197.1 / ≤0.0 | renderer_copy_bytes=15,838,512, png_bytes=376,758, svg_bytes=25,465,546 |
| worst | static | sample_cursor_rust_100_times | 0.002058 [0.00202-0.002204] |  |  |
| worst | static | clip_segments_rust_one_frame | 6.622e-05 [6.066e-05-9.491e-05] |  |  |
| worst | static | renderer_column_copies_python | 0.05482 [0.0542-0.07643] |  |  |
| worst | static | scene_build_matplotlib | 0.2036 [0.2024-0.3239] |  |  |
| worst | static | render_png_agg | 5.968 [5.961-5.987] |  |  |
| worst | static | render_svg | 1.771 [1.765-1.799] |  |  |
| worst | animate | animate_mp4_20_frames_total | 60.87 [60.81-61] | 160.4 / ≤157.4 | mp4_bytes=428,343 |
| worst | animate | frames | 20 | | |
| worst | animate | fps_rendered_median | 0.32858540628223853 | | |

huge_native (133,344,000 scalars in memory): PhasePulse has no out-of-core path. This case holds 1e8 scalars in memory and times only native stages; nothing is rendered.

| stage | median s [min-max] |
|---|---|
| from_trajectories_concat_copy | 0.3333 [0.331-0.4248] |
| validate_time_rust | 0.09718 [0.09712-0.09736] |
| prepare_geometry_rust | 0.6296 [0.6277-0.6443] |
| sample_cursor_rust_100_times | 0.1405 [0.1391-0.1441] |

peak RSS: 2873.0 MiB


**Out-of-core:** PhasePulse has **no out-of-core path**. The ≥1e8-scalar case (3,000 × 11,112 × 3,
133,344,000 scalars) runs **in memory** on this host (503 GiB RAM), and only the native stages are
timed; nothing is rendered.

### What the profile says

- **The slow stage is CSV ingestion** (pure Python): large 90.6 s and 8.56 GB peak for an 849 MB
  file, against 1.25 s for the same data as NPZ. Rust validation, segmentation, cursor and clipping
  are milliseconds (≤ 0.14 s for 30M coordinates; ≤ 0.63 s for 1.3e8 scalars).
- **Rendering (Matplotlib Agg) is the second cost:** large PNG 5.75 s; the worst case (1M samples,
  many loops) 5.97 s. Animation throughput 0.25–13.6 frames/s, depending on how many vertices are
  drawn per frame. The renderer's own column copies are small (≤ 0.07 s, 160 MB for large).
- Decimation (round 5) can reduce drawn vertices, but it is opt-in and its effect on render time was
  **not benchmarked** this round.

### The one optimisation made: CSV reader

Changed only the measured hot stage: the file is streamed (no whole-file string; the old
`io.StringIO` held the file as a 4-byte-per-character buffer), numbers are converted column by
column with C-level `float()` in chunks of 65,536 rows, and the SHA-256 is computed by streaming.
Semantics are unchanged and pinned by tests: missing tokens, underscores rejected, and the **first
invalid cell in file order** reported with the same message, also across chunk boundaries and
before structural errors. The first draft of this change broke that ordering; a test caught it
before commit. Same host, same harness, 1 warm-up + 3 runs:

| dataset | CSV bytes | before: median s [min–max] | before: peak MiB | after: median s [min–max] | after: peak MiB |
|---|---|---|---|---|---|
| small | 18,670 | 0.002 [0.002–0.002] | 75.5 | 0.001 [0.001–0.002] | 75.2 |
| medium | 83,813,934 | 8.763 [8.758–8.964] | 961.4 | 5.640 [5.515–5.700] | 319.9 |
| large | 848,498,862 | 90.564 [89.303–94.503] | 8555.3 | 62.685 [62.448–62.792] | 2086.2 |
| ragged | 159,231,078 | 16.993 [16.576–17.100] | 1700.6 | 10.905 [10.614–11.036] | 502.6 |
| worst | 81,595,057 | 8.709 [8.558–8.917] | 940.7 | 5.547 [5.464–5.593] | 319.4 |

So on this host, CSV reading is about one third faster and needs about 70 % less peak memory. The
ingest-mode peak also includes the NPZ read in the same process. CSV is still about 50× slower
than NPZ. **Proposal (not done):** a native (Rust) CSV parser with the same error contract.

An intermediate version (two-pass, unchunked) was measured and **rejected**: 19–27 % faster but
14–20 % *more* peak memory.


## 5. Decimation (`rust/src/lod.rs`; opt-in, off by default)

- RDP in **display pixels** per gap-free run, with forced run ends and per-run first minima and
  maxima of x and y; kept samples stay in time order. The returned `max_deviation_px` is measured
  over every dropped vertex.
- The tolerance applies in the frozen layout's pixel space (the axes' affine data→pixel transform).
  2D only (3D projection is not linear) → `InputError` for 3D.
- The cursor, head marker and frame times use raw samples; in frames the window's first and cursor
  samples are forced (`test_cursor_head_and_frame_times_use_raw_samples`), so partial paths deviate
  by at most 2 × tolerance (`test_partial_frame_paths_stay_within_twice_the_tolerance`).
- Metadata: `transformations.decimation` = method, tolerance, vertices before/after, measured max
  deviation, viewport (axes px, limits, figsize, dpi), and an explicit topology statement.
  `"decimation": "none"` appears **only** when decimation is off.
- **Counterexamples** (`tests/test_lod.py`): a genuinely self-crossing loop of about 0.3 px
  disappears at 0.5 px tolerance (crossings 1 → 0); a 0.4 px dip that crossed a return leg 0.3 px
  away is simplified away together with the crossing.
- **The fidelity tests fail when the error limit is broken:** mutation `far_d > 2.0 * tolerance_px`.
  Rust proptest: `worst 0.9907 > tol 0.7909` (fails); Python, with the mutant extension built:
  `test_rdp_respects_tolerance_measured_independently` and
  `test_metadata_records_method_counts_deviation_and_viewport` **fail**. The partial-frame test
  still passes, because its bound is 2 × tolerance — the same as the mutation's deviation. The
  source was restored and the release build rebuilt.

## 6. Zero-copy: what is proven

`test_kernels_borrow_numpy_buffers_without_copying`: the address Rust's borrowing helper (used by
every kernel) sees equals NumPy's `ctypes.data`, and it is the caller's own array when a
`TrajectorySet` receives C-contiguous float64 (`np.shares_memory`). Strided input is refused by the
native side, never copied there. **Not** zero-copy: the readers build new arrays; grouping by
trajectory permutes (copies) rows; the renderer copies the selected columns of every drawn segment
(16.0 MB for the medium dataset); Matplotlib keeps its own path arrays.

## 7. Dark theme and light/dark inspection

`theme="light" | "dark"` (CLI `--theme`) controls background, text, grid, spines, panes, legend and
marker fills; trajectory colours are identical in both themes (user decision). Real exports of 2D,
3D, gaps and an animation frame in both themes: `themes_light_dark.png`.

Contrast of the Okabe–Ito data colours (WCAG 2.x, non-text minimum 3:1):

| colour | vs `#ffffff` (light) | vs `#0d1117` (dark) |
|---|---|---|
| #0072B2 | 5.19 | 3.65 |
| #D55E00 | 3.87 | 4.89 |
| #009E73 | 3.42 | 5.53 |
| #CC79A7 | 3.06 | 6.18 |
| #E69F00 | **2.25** | 8.40 |
| #56B4E9 | **2.31** | 8.20 |
| #F0E442 | **1.32** | 14.31 |

**Open issue:** in the light theme colours 5–7 are below 3:1, so the 5th–7th trajectories are hard
to see. Not changed (user decision to keep Okabe–Ito); listed in `docs/limits.md`.

## 8. Brand (all assets PROVISIONAL until #28)

- `references/BRAND_CONTRACT.md` evidence table filled with sibling paths; 8 properties marked
  **INCONSISTENT** (logo master vector vs raster, palettes, README logo width, nav style, CLI
  framework, release details, …), with no parity claimed on them.
- Logo: `scripts/generate_logo.py` → `docs/assets/logo.svg` (2.4 KB master), `logo-dark.svg`,
  `logo-light.png`/`logo-dark.png` (1024², transparent), `logo-small.png` (256²), `favicon.svg`,
  `favicon-32.png`, `favicon-180.png`. Flat and monochrome; the motif is a trajectory relaxing onto an
  orbit, with a "now" dot. `docs/assets/README.md` marks everything provisional.
- Inspection (`logo_inspection.png`, rendered at 32/64/128/512 px on light and dark backgrounds)
  found and fixed two defects: blobs at the trail's opacity joins (now butt caps), and an invisible
  favicon head dot with merging arms (now fewer turns and a haloed dot). Remaining cosmetic issue: a
  slight thickening where the favicon's tail meets the orbit, visible only at 512 px. At 32 px the
  main logo is mostly frame; the favicon is the small-size mark.
- README restructured to the shared sibling structure, without badges and without the provisional
  logo. Zensical `zensical.toml` uses TopoPulse-style sections and lists only pages that exist;
  Zensical 0.1.3 build: **No issues found**. Every Quickstart command and the Python snippet were
  run as written. CLI wording aligned (MatriPulse style). Badge policy:
  `docs/decisions/brand-audit.md` §7.

## 9. Gates (final tree, `set -o pipefail`)

`cargo fmt --check` PASS · `cargo clippy --all-targets --all-features -D warnings` PASS · `cargo test`
57 passed (including lod property tests) · `ruff check` + `ruff format --check` PASS · `mypy --strict`
PASS (17 files) · `pytest --cov`: 268 passed, 1 skipped (real JAX not in the dev env), 1 xfailed
(documented 3D depth order), coverage 97.65 % · Zensical 0.1.3 build: no issues · every Quickstart
command was run.

## 10. Open items for the user

1. **Streaming GIF:** switch to the ffmpeg fixed-palette path when ffmpeg is present, keeping capped
   Pillow as the fallback (numbers in §3)? This would also fix Pillow's off-white GIF colours.
2. **Light-theme contrast** of Okabe–Ito colours 5–7 (§7).
3. **Brand palette** (logo is monochrome and provisional).
4. **Native CSV parser** (§4 proposal).
5. Unchanged: #28 (sibling badges, trademark) before anything is public; Plotly deferred.

