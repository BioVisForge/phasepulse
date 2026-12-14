# Round 6 report: decisions from round 5, then PROMPTS/04

**Date:** 2026-11-23 · **Branch:** `feat/v0.1-core` (not pushed; nothing published) · All commands
run with `set -o pipefail`.

## Decisions from round 5

| # | Decision | Result | Evidence |
|---|---|---|---|
| 1 | Streaming GIF via ffmpeg with a fixed palette; capped Pillow fallback with the same palette; record encoder + palette; identical-bytes test; update 0005 | `FfmpegGifSink` (`paletteuse=dither=none`) whenever ffmpeg is on PATH, with no frame cap. The fallback `GifSink` maps pixels **exactly** in NumPy to the same palette, so white stays `#ffffff` (Pillow's own lookup turned it into `#fcfcfc`). One palette: median cut of the final frame, entries snapped to the most frequent real colour, padded to 256, SHA-256 recorded. Metadata: `encoder`, `fallback_reason`, `palette{method, entries, distinct_colours, dither, mapping, sha256}`, ffmpeg version and arguments (`<palette>`/`<output>` placeholders), stored `frame_delays_ms`, `max_frames` (fallback only). 0005: **closed for the ffmpeg path, open for the Pillow fallback only.** | `tests/test_gif.py`: ffmpeg path used and uncapped (301 frames); **identical bytes across two runs**; same palette hash for both encoders; white pixel `[255,255,255]` and > 97 % of pixels identical to the rendered frame for **both** encoders; fallback records reason and cap. Installed-wheel check: both GIFs carry palette `ae1a9d3bbfe1…` |
| 2 | Contrast: use only Okabe–Ito colours with ≥ 3:1 per theme, then switch line styles | `trajectory_style(j, theme)`: light uses 4 colours (#0072B2, #D55E00, #009E73, #CC79A7), dark all 7; then dashed, dotted, dash-dot. Contrast is computed in code (WCAG 2.x). Styles recorded per trajectory in the metadata. | `test_every_default_line_colour_reaches_3_to_1` (60 trajectories × both themes, independent WCAG implementation); `line_styles_light_dark.png` (9 trajectories, both themes) |
| 3 | Brand palette pending | unchanged; logo monochrome and provisional | — |
| 4 | No native CSV parser in v0.1; document limits; point to NPZ/xarray | `docs/performance.md`: measured table (CSV vs NPZ, peak memory, render), NPZ conversion and xarray examples (both executed by the docs tests); `docs/limits.md` links to it | `tests/test_docs_examples.py` |
| 5 | Static plots reserve no title band; the pixel test uses the animation's frozen layout | The title line is reserved only for time labels or with `reserve_title_line=True`. The final-frame test renders the static plot with the animation's layout and still matches pixel for pixel. | `test_static_plot_without_title_reserves_no_title_band`, `test_time_label_in_title_keeps_axes_identical_to_static` |

Also fixed this round: with ffmpeg as the GIF writer, an unwritable output directory surfaced as
ffmpeg's `RenderError` instead of `OutputError`. The staged output is now created from Python
before any encoder starts (`tests/test_outputs.py`).

## PROMPTS/04

- **CI written, NOT RUN on GitHub:** `.github/workflows/ci.yml` (3 OS × Python 3.11/3.12/3.13
  tests with ffmpeg, quality job, wheel install + render per OS, sdist install), `docs.yml`
  (deploy only from `main`), `release.yml` (tag = version check, verify, five wheel targets, sdist,
  **trusted publishing** behind the `pypi` environment, GitHub release), `dependabot.yml`, issue
  and PR templates. **actionlint: no findings**, after replacing the retired `macos-13` runner label
  (MatriPulse's release workflow still uses it; recorded in the handoff).
- **Local equivalents run** (`scripts/ci_local.sh`, log `ci_local.log`): every step passed on Linux
  x86_64, including clean-venv installs from **wheel and sdist** with real renders and the no-ffmpeg
  behaviour. macOS/Windows: NOT RUN. Windows-specific test guards were added (`os.geteuid`, POSIX
  fake ffmpeg) but are unverified.
- **Every docs example runs and is tested:** `tests/test_docs_examples.py` (README + `docs/*.md`:
  every python block and every `phasepulse` command; unknown commands fail the test; `docs/cli.md`
  is compared with live `--help`). Also run with the **installed wheel's** interpreter; the xarray
  example needs the documented `phasepulse[xarray]` extra (`release_gate_extra.log`).
- **Release gate:** `release-gate-report.md`. Verdict **not releasable**: #28 and the brand palette
  are BLOCKED; the multi-OS CI, all-target wheels, trusted publishing and `cargo audit` are NOT RUN;
  API reference pages FAIL (missing). The LICENSE holder ("BioVisForge") differs from
  `CITATION.cff` and the siblings (Abhinav Mishra): owner's call.
- **Handoff:** `docs/maintenance-handoff.md`. Three tools, no new packages: compatibility matrix,
  dependency/CVE policy (pip-audit run: no known vulnerabilities), benchmarks, compatibility,
  issues, release cadence, support policy, and a harmonisation backlog for the siblings (not
  edited).
- Package metadata no longer links to the non-public repository. `CHANGELOG.md`, `CONTRIBUTING.md`
  and `SECURITY.md` were added.
