# Round 4 report: GIF cap, encoder provenance, and finishing PROMPTS/02

**Date:** 2026-11-22 · **Branch:** `feat/v0.1-core` (not pushed).

| # | Decision | Result | Evidence |
|---|---|---|---|
| 1 | GIF via Pillow, capped at 300 frames; checked before rendering; exit 2 suggesting MP4; no override; cap in metadata | `GIF_MAX_FRAMES = 300` (`encode.py`). The frame count comes from the frame options alone (`frame_count`), so the check runs **before the data is read or anything is rendered**. The message names the requested count and its source (`n_frames` / `duration` / `default duration 5 s`) and suggests `.mp4`. No override parameter exists. The cap is recorded as `encoder.max_frames`. | `test_gif_exactly_300_frames_is_allowed_and_cap_recorded` (300 frames rendered; file has 300); `test_gif_over_300_frames_is_rejected_before_rendering` with 301 via `n_frames`, 301 via `duration`, 305 via the default duration — it patches the data loader and the scene to fail if called; `test_cli_animate_gif_over_cap_exits_2_and_suggests_mp4`; `test_mp4_is_not_capped` (301 frames). CLI run: exit 2, no file (below). |
| 2 | Record the ffmpeg version and the exact encoder arguments; claim byte identity only for the same ffmpeg version | `encoder.ffmpeg_version` (first line of `ffmpeg -version`), `encoder.ffmpeg_args` (exactly the argv ffmpeg receives, with the temporary output path shown as `<output>`), and `encoder.reproducible`. GIF gets the same qualifier tied to the Pillow version. | `test_mp4_metadata_records_ffmpeg_version_and_exact_arguments`: a fake ffmpeg logs the argv it receives, and the test compares it with the metadata. `encoder-metadata-example.json` (real run). |
| 3 | Plotly HTML stays deferred | Not started; roadmap #19 says deferred. | — |
| 4 | Next items of PROMPTS/02 | (a) **Sharp corners**: a test compares every SVG vertex of a 400-sample zigzag with ±50 single-sample spikes against the data mapped through the axes transform (tolerance 1e-3 px). The per-frame animation oracle now includes an irregular zigzag with spikes and a gap. (b) **API/CLI/visual comparison** with the siblings: `docs/decisions/sibling-api-cli-comparison.md`, with 5 proposals awaiting your decision. | `tests/test_fidelity.py`, `tests/test_animation.py`; mutation check below |

## Byte identity: scope of the claim

On this machine (ffmpeg `8.0.1-3ubuntu2`, Pillow `13.0.0`, Matplotlib `3.11.2`, x86_64), two
independent renders of the same input gave identical files:

```
MP4  2x 4c11ed0edf97031abac4b9c3efe1c84aa08943157d3720663611261d15ca118f
GIF  2x 5dc8a5c7a7513d6ba561909a978858add1068e1adae3c3b1c8c2f931dce3f457
```

**This is claimed only for the same ffmpeg version (and build), the same Pillow version and the same
Matplotlib/font environment.** Other versions or builds may produce different but equally valid
files. The metadata says this in `encoder.reproducible` and records the versions needed to check it.

## CLI cap check (real run)

```
$ phasepulse animate examples/phase_orbit.csv --trajectory-id trajectory --n-frames 301 -o out/r4-big.gif
phasepulse: error: InputError: GIF output is limited to 300 frames (requested 301, from n_frames), because
Pillow keeps every GIF frame in memory until the file is written. Write .mp4 instead (frames stream to
ffmpeg), or lower n_frames / duration / fps.
exit=2      (no file written)
```

## Mutation check of the fidelity tests

`path.simplify` was temporarily set back to `True`, the fidelity tests were run, and the file was
restored (clean `git diff`):

- the vertex-count tests (2D, 3D) and the new **sharp-corner test** failed, as they should;
- the metadata test **still passed**, because `render.path_simplify` was a hard-coded `False`.
  Fixed: one constant `FIDELITY_RC` now drives both the setting and the metadata. Re-run with the
  mutation: all 4 fidelity tests fail; restored: all pass.

## Process slip (disclosed)

Commit `19267cc` was made while `mypy` reported an error: the gate command piped mypy through
`tail`, which hid its exit status from the `&&` chain. The next commit (`05e437a`) fixed the type
error. Gate commands now run with `set -o pipefail`.

## Gates (final tree, run with `set -o pipefail`)

`cargo fmt --check` PASS · `cargo clippy --all-targets --all-features -D warnings` PASS · `cargo test`
48 passed · `ruff check` + `ruff format --check` PASS · `mypy --strict` PASS (16 files) · `pytest`
226 passed, 1 skipped (real JAX not in the dev env), 1 xfailed (documented 3D depth-order
limitation), coverage 97.57 %. The suite now takes about 80 s; the exact-300-frame GIF test adds
about 30 s.
