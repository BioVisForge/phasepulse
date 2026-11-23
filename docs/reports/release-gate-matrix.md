# Release-gate matrix (living; from `references/RELEASE_GATES.md`)

Status vocabulary: **PASS** (evidence linked), **FAIL**, **NOT RUN**, **BLOCKED**,
**DEVIATION (open)** — a rule knowingly not met, recorded as a decision, never counted as PASS.
History is not overwritten: superseded rows are kept with their date.

| Gate | Status | Evidence / reason | Updated |
|---|---|---|---|
| Science: time coordinates, gap policy, exact state selection | PASS (tests) | `docs/decisions/0001-scientific-specification.md` S1–S12; `tests/` | 2026-11-22 |
| Science: ragged trajectories and SciPy orientation | PASS (tests) | `tests/test_adapters.py` | 2026-11-22 |
| Science: JAX host transfer (real JAX) | NOT RUN in CI | local run only (3/3 passed, round 2); `.github/workflows/jax-optional.yml` never executed; JAX **experimental** | 2026-11-22 |
| Science: interpolation/decimation/transform provenance | PASS (tests) | `metadata.transformations` incl. opt-in decimation record; `tests/test_fidelity.py`, `tests/test_lod.py` (mutation-checked) | 2026-11-23 |
| Science: fixed axes/camera across frames | PASS (tests) | `tests/test_animation.py` | 2026-11-22 |
| Science: 2D/3D geometry tests + manual inspection | PASS, with a known 3D depth-order limitation (strict xfail) | round reports 1–4 | 2026-11-22 |
| **Engineering: streaming animation encoder, no all-frames-in-RAM** (`PROMPTS/02`, `rust-and-performance.md`) | **DEVIATION (open)** | GIF via Pillow buffers frames; capped at 300 (`docs/decisions/0005-gif-memory-deviation.md`). MP4 streams. | 2026-11-22 |
| Engineering: streaming encoder — MP4 and GIF with ffmpeg | PASS (tests) | `FfmpegGifSink`/`Mp4Sink` stream one frame at a time; `tests/test_gif.py` | 2026-11-23 |
| Engineering: streaming encoder — GIF Pillow fallback (no ffmpeg) | **DEVIATION (open)** | buffers frames, capped at 300; `docs/decisions/0005-gif-memory-deviation.md` (narrowed 2026-11-23) | 2026-11-23 |
| Engineering: Rust fmt/clippy/test | PASS (local) | round reports | 2026-11-22 |
| Engineering: pytest coverage ≥ 90 % | PASS (local) | round reports | 2026-11-22 |
| Engineering: ruff, mypy strict | PASS (local) | round reports | 2026-11-22 |
| Engineering: clean wheel import + CLI render | PASS (local, Linux x86_64 only) | `docs/reports/slice-01-csv-to-svg.md` | 2026-11-22 |
| Engineering: peak RSS / runtime, small/medium/large | PASS (measured, one host) | `docs/reports/round-05/benchmarks.json`; no out-of-core path (logged) | 2026-11-23 |
| Interactive HTML (Plotly) | **DEFERRED** (not complete) | user decision, rounds 3–5 | 2026-11-22 |
| Accessibility: data colours ≥ 3:1 on both themes | FAIL (light theme, colours 5–7: 2.25, 2.31, 1.32) | `docs/reports/round-05/README.md` §7 (superseded below) | 2026-11-23 |
| Accessibility: default line colours ≥ 3:1 on both themes | PASS (tests) | `trajectory_style` uses only passing colours, then line styles; `tests/test_theme.py` | 2026-11-23 |
| Docs: Zensical build, no broken links | PASS (local, Zensical 0.1.3) for the current partial site; full docs are M4 | `zensical build --clean`: "No issues found" | 2026-11-23 |
| Docs/UX: install matrix Linux/macOS/Windows (CI) | NOT RUN | no CI yet | 2026-11-22 |
| Design: sibling style audit with paths | PASS | `docs/decisions/brand-audit.md` | 2026-11-22 |
| Design: original logo + favicons | PROVISIONAL (not PASS until #28) | `docs/assets/`, `docs/reports/round-05/logo_inspection.png` | 2026-11-23 |
| Release: name and trademark verified (#28) | BLOCKED | trademark check not run; required before anything is public | 2026-11-22 |
| Release: CITATION, changelog, sdist/wheels, trusted publishing | NOT RUN | Milestone 4 | 2026-11-22 |
| Release: publication | BLOCKED | needs explicit user authorization | 2026-11-22 |

### Round 6 additions (2026-11-23) — full per-gate audit in `docs/reports/round-06/release-gate-report.md`

| Gate | Status | Evidence / reason | Updated |
|---|---|---|---|
| Local CI equivalent (Linux x86_64): sync, release build, Rust + Python gates, coverage, docs, actionlint, wheel + sdist, clean installs | PASS | `docs/reports/round-06/ci_local.log` (`scripts/ci_local.sh`) | 2026-11-23 |
| CI on Linux/macOS/Windows (`ci.yml`) | NOT RUN | Actions disabled, nothing pushed | 2026-11-23 |
| Release workflow with trusted publishing (`release.yml`) | NOT RUN / BLOCKED | repository not public; no PyPI publisher; needs authorization | 2026-11-23 |
| Docs examples run (README + docs/*.md), also against the installed wheel | PASS | `tests/test_docs_examples.py`; `round-06/release_gate_extra.log` | 2026-11-23 |
| API reference pages | FAIL (missing) | not written yet (superseded below) | 2026-11-23 |
| Python dependency audit | PASS | pip-audit 2.10.1, no known vulnerabilities | 2026-11-23 |
| Rust dependency audit | NOT RUN | cargo-audit not installed (superseded below) | 2026-11-23 |
| Brand palette | BLOCKED | user decision pending | 2026-11-23 |
| Maintenance handoff (three tools) | PASS | `docs/maintenance-handoff.md` | 2026-11-23 |

### Round 7 (2026-11-23) — current report: `docs/reports/round-07/release-gate-report.md`

| Gate | Status | Evidence / reason | Updated |
|---|---|---|---|
| API reference pages | PASS | `docs/api.md` (mkdocstrings via Zensical), `tests/test_api_reference.py` | 2026-11-23 |
| Rust dependency audit | PASS | cargo-audit 0.23.0, no findings (`round-07/cargo_audit.log`) | 2026-11-23 |
| Licence holder consistent | PASS | LICENSE = CITATION author (test) | 2026-11-23 |
| Known limitations recorded (3D depth-order xfail; real-JAX skip → `jax-cpu` job) | PASS (documented) | round-07 report, "Known limitations" | 2026-11-23 |
