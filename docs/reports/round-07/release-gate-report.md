# Release-gate report — PhasePulse 0.1.0.dev0 (round 7, 2026-11-23)

Current report; supersedes `../round-06/release-gate-report.md` (kept for history). Produced with the
project `release-gate` skill against `references/RELEASE_GATES.md`. Statuses:
**PASS** (evidence linked), **FAIL**, **NOT RUN**, **BLOCKED**. A BLOCKED or NOT RUN gate is never
counted as passed. **Verdict: not releasable.** Two gates are BLOCKED (#28 name/trademark, brand
palette), the multi-OS CI, all-target wheels and trusted publishing have NOT RUN, and publication
needs your authorization. Everything left is listed in `needs-abhinav.md`. Nothing was
published or pushed.

Evidence files: `ci_local.log` (local CI run, round 7), `cargo_audit.log`,
`../round-06/release_gate_extra.log` (installed-wheel checks),
`../round-05/` (benchmarks, GIF study, logo inspection), `../release-gate-matrix.md` (living matrix).

## Science

| Gate | Status | Evidence |
|---|---|---|
| Time coordinates, axes units, gap policy, exact state mapping | PASS | `docs/decisions/0001-scientific-specification.md` S1–S12; `tests/test_model.py`, `test_io_csv.py`, `test_geometry.py`, `test_render.py` |
| Ragged trajectories and SciPy orientation | PASS | `tests/test_adapters.py` (real `solve_ivp`: `values == res.y.T`) |
| JAX host-transfer warning, no implicit compute dependencies | PASS (local) / NOT RUN (CI) | real CPU JAX 0.12.1 3/3 locally (round 2); `jax-optional.yml` never ran; JAX stays **experimental**; `import phasepulse` loads no pandas/xarray/scipy/jax (`test_core_import_does_not_import_optional_libraries`) |
| Interpolation/decimation/transform provenance | PASS | `metadata.transformations`; decimation record with measured deviation; mutation-checked (`../round-05/README.md` §5) |
| Fixed axes and camera across frames | PASS | `test_axes_fixed_across_frames`, `test_time_label_in_title_keeps_axes_identical_to_static` |
| 2D/3D golden geometry + manual visual inspection | PASS, with a documented limitation | per-frame oracle tests; SVG vertex/coordinate tests; inspected montages (rounds 1–6). 3D depth order is approximate (strict xfail, metadata `depth_sorting`) |

## Engineering

| Gate | Status | Evidence |
|---|---|---|
| Rust tests; `cargo fmt`; Clippy strict | PASS (Linux) | `ci_local.log`: fmt clean, clippy `-D warnings` clean, `cargo test` 57 passed |
| pytest coverage ≥ 90 % with non-trivial edge cases | PASS (Linux) | `ci_local.log` (round 7): 308 passed, 4 skipped (real JAX; 3 install commands covered by the local CI run), 1 xfailed (3D depth order); coverage 97.05 % |
| Ruff + strict type checking | PASS | `ruff check`, `ruff format --check`, `mypy --strict` (17 files) |
| Clean wheel import with no editable path | PASS (Linux x86_64) | `release_gate_extra.log`: `phasepulse imported from $OUT/venv-wheel/.../site-packages/` |
| CLI renders real PNG/SVG and MP4/GIF from the installed wheel, inspected | PASS (Linux x86_64) | SVG parsed (58 paths); PNG 720×600 (incl. headless, no DISPLAY); GIF 8 frames 720×600 via ffmpeg **and** Pillow fallback with the same palette SHA-256; MP4 h264/yuv420p, 8 frames, 20/1 (ffprobe) |
| ffmpeg dependency checks | PASS | without ffmpeg: MP4 → `EncoderNotFoundError`, exit 2, no file; GIF → Pillow fallback recorded in the metadata (`ci_local.log`) |
| sdist builds and installs from source | PASS (Linux x86_64) | `ci_local.log`: clean venv from sdist compiled the extension and passed the same smoke test |
| Package metadata | PASS | `twine check` PASSED (wheel + sdist); `tests/test_release_metadata.py` (pyproject/Cargo/CITATION/CHANGELOG agree; no dead URLs) |
| Wheel contents | PASS | 25 files incl. `py.typed`, `_rust.abi3.so`, LICENSE (`ci_local.log`) |
| Functional examples; no TODO/stub in advertised workflows | PASS | `tests/test_docs_examples.py` runs every docs/README example, also with the **installed wheel's** interpreter (`release_gate_extra.log`: 15 passed, 3 install commands covered by the local CI run) |
| Peak RSS and runtime, small/medium/large; no OOM; no invented speed-up | PASS (one host) | `../round-05/benchmarks.json`, `docs/performance.md`; only same-harness before/after comparisons |
| Streaming encoder, no all-frames-in-RAM | PASS for ffmpeg paths · **DEVIATION (open)** for the Pillow GIF fallback | `docs/decisions/0005-gif-memory-deviation.md` |
| Optional interactive dependencies | NOT APPLICABLE | Plotly viewer **deferred** (not complete); nothing to install or test |
| Workflow files valid | PASS | actionlint: no findings (`ci_local.log`); caught and fixed an obsolete `macos-13` runner label |
| CI on Linux/macOS/Windows | **NOT RUN** | `.github/workflows/ci.yml` written; Actions disabled, nothing pushed. Windows-specific test guards added but unverified |
| Python dependency vulnerabilities | PASS | pip-audit 2.10.1: no known vulnerabilities in 139 pinned packages |
| Rust dependency vulnerabilities | PASS | `cargo_audit.log`: cargo-audit 0.23.0, 1,561 RustSec advisories, 67 crates in `Cargo.lock`, no vulnerabilities or warnings. On this host the advisory DB and `CARGO_HOME` had to be on local disk (`--db`, `CARGO_HOME`): `~/.cargo` is on NFS, which does not support the lock files |

## Documentation / UX

| Gate | Status | Evidence |
|---|---|---|
| Zensical builds with no broken local links | PASS | `ci_local.log`: "No issues found" |
| README install + minimal Python + CLI match tested behaviour | PASS | README examples are executed by `tests/test_docs_examples.py` |
| Irregular time, missing data, decimation risks, 2D/3D, large files, headless, ffmpeg errors, optional deps | PASS | `docs/concepts.md`, `figures.md`, `decimation.md`, `performance.md`, `limits.md`, `installation.md`, `file-exchange.md` |
| Actionable public errors | PASS | error-message tests across `tests/` (line/column/trajectory named; exit 2) |
| Install matrix Linux/macOS/Windows checked in CI | **NOT RUN** | as above |
| API reference pages | PASS | `docs/api.md`, generated from the docstrings by Zensical's mkdocstrings support: 21 of 21 public names rendered; `tests/test_api_reference.py` (fails if a public name is missing; mutation-checked); its examples are run by `tests/test_docs_examples.py` |

## Design / brand

| Gate | Status | Evidence |
|---|---|---|
| Sibling style audit with paths | PASS | `docs/decisions/brand-audit.md`, `references/BRAND_CONTRACT.md` (8 inconsistencies recorded, no parity claimed) |
| Original logo SVG, transparent light/dark PNGs, square favicons, legibility tested | PASS as artwork · **BLOCKED** as final branding | `docs/assets/`, `../round-05/logo_inspection.png` (32/64/128/512 px, light/dark). Provisional until #28 |
| Brand palette | **BLOCKED** | user decision pending; logo stays monochrome |
| Real previews only | PASS | previews regenerate with `scripts/generate_previews.py` (PNG byte-identical on re-run) |
| No sibling binaries copied | PASS | logo generated from `scripts/generate_logo.py`; no sibling assets copied |

## Release

| Gate | Status | Evidence |
|---|---|---|
| PyPI name / crate name / trademark verified (#28) | **BLOCKED** | PyPI and crates.io names free on 2026-11-22; trademark check not run; sibling badge fixes pending |
| Licences | PASS | MIT `LICENSE`, "Copyright (c) 2026 Abhinav Mishra" (user decision, round 7), matching `CITATION.cff` and both siblings; pinned by `test_license_holder_matches_citation_author`; included in the wheel and sdist |
| CITATION.cff, CHANGELOG, version metadata | PASS | `CITATION.cff`, `CHANGELOG.md` (Unreleased 0.1.0.dev0), version-agreement tests |
| sdist/wheels for all targets | NOT RUN | only Linux x86_64 built locally; the release matrix (Linux x86_64/aarch64, macOS x86_64/arm64, Windows x64) is written but not run |
| Trusted publishing configured for the real repository | NOT RUN / BLOCKED | `release.yml` uses OIDC trusted publishing behind a `pypi` environment; the repository is not public and no PyPI publisher is configured |
| Publication | **BLOCKED** | requires explicit user authorization; not executed |
| Handoff | PASS | `docs/maintenance-handoff.md` (three tools only; no new packages) |

## Round 8 addendum

Rust API documentation gates (missing docs denied, `cargo doc -D warnings`, 7 doctests, rustdoc published
in the docs site): PASS locally, NOT RUN in CI. See `../round-08/README.md`.

## Round 9 addendum, 2026-12-14 (supersedes the statuses above where they differ)

| Gate | Status | Evidence |
|---|---|---|
| CI on Linux/macOS/Windows | PASS | Actions run 49289566014 on `4e42565`: 9 OS x Python test jobs, quality, 3 package jobs, sdist. Linux/macOS: 311 passed, 5 skipped, 1 xfailed; Windows: 305 passed, 11 skipped, 1 xfailed |
| Real JAX (CPU) | PASS | run 49289566055: jax 0.12.1, 3/3; JAX no longer experimental |
| Wheels and sdist for all targets | PASS (built) | dry run 49289567216: 5 wheels + 1 sdist, contents checked; publish and release skipped. Linux aarch64 and macOS x86_64 wheels were built, not installed |
| Name | DECIDED (kept) | registries free; **no trademark register searched** |
| Brand palette and logo | PASS | indigo/teal, `docs/assets/` |
| Trusted publishing | NOT VERIFIED | PyPI publisher added by the user; GitHub `pypi` environment does not exist yet |
| Publication | **BLOCKED** | requires explicit authorization |

**Verdict: not released.** What is left: `needs-abhinav.md`.

## Known limitations (accepted, visible in every test run)

| Limitation | Where it shows | What covers it / what would lift it |
|---|---|---|
| **3D depth order is approximate.** `mplot3d` orders whole trajectories by their nearest point, so a farther curve can be drawn over a nearer one where they cross | strict xfail `tests/test_render3d.py::test_3d_crossing_shows_the_nearer_curve`; metadata `render.depth_sorting = "per-trajectory (approximate)"`; `docs/figures.md` | A per-segment depth-sorting fix (not planned for v0.1). The xfail is `strict=True`: once fixed, the test passes, the run fails, and the marker must be removed |
| **JAX adapter not tested with real JAX in the default suite.** `tests/test_jax_real.py` is **skipped** wherever JAX is not installed (dev environment, main CI matrix); the stub tests in `tests/test_adapters.py` always run | the `SKIPPED [1] tests/test_jax_real.py` line in every run | **CI job `jax-cpu` in `.github/workflows/jax-optional.yml`** (installs `jax[cpu]`, runs `pytest -m jax tests/test_jax_real.py`; `continue-on-error`; on push, pull request and `workflow_dispatch`). **NOT RUN** (Actions disabled). Local evidence: 3/3 passed with jax 0.12.1 (round 2). JAX stays **experimental** until that job passes on GitHub |
| GIF without ffmpeg buffers frames (capped at 300) | `docs/decisions/0005-gif-memory-deviation.md` | open deviation for the Pillow fallback only |

## Steps to a release (not executed)

1. Resolve #28 (trademark check, sibling badge fixes with permission) and the brand palette.
2. Add `[project.urls]` once the repository is public.
3. Push the branch, enable Actions, make `ci.yml` green on all three OSes and the `jax-cpu` job green.
4. Configure the PyPI trusted publisher and the `pypi` environment with required reviewers.
5. Bump `0.1.0.dev0` → `0.1.0` (pyproject, CITATION, CHANGELOG; `test_release_metadata.py` checks
   them) and tag `v0.1.0`. Only with your explicit authorization.
