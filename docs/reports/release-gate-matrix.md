# Release-gate matrix (living; from `references/RELEASE_GATES.md`)

Status vocabulary: **PASS** (evidence linked), **FAIL**, **NOT RUN**, **BLOCKED**,
**DEVIATION (open)** — a rule knowingly not met, recorded as a decision, never counted as PASS.
History is not overwritten: superseded rows are kept with their date.

| Gate | Status | Evidence / reason | Updated |
|---|---|---|---|
| Science: time coordinates, gap policy, exact state selection | PASS (tests) | `docs/decisions/0001-scientific-specification.md` S1–S12; `tests/` | 2026-11-22 |
| Science: ragged trajectories and SciPy orientation | PASS (tests) | `tests/test_adapters.py` | 2026-11-22 |
| Science: JAX host transfer (real JAX) | NOT RUN in CI | local run only (3/3 passed, round 2); `.github/workflows/jax-optional.yml` never executed; JAX **experimental** | 2026-11-22 |
| Science: interpolation/decimation/transform provenance | PASS (tests) for "none"; decimation pending (round 5) | `metadata.transformations`, `tests/test_fidelity.py` | 2026-11-22 |
| Science: fixed axes/camera across frames | PASS (tests) | `tests/test_animation.py` | 2026-11-22 |
| Science: 2D/3D geometry tests + manual inspection | PASS, with a known 3D depth-order limitation (strict xfail) | round reports 1–4 | 2026-11-22 |
| **Engineering: streaming animation encoder, no all-frames-in-RAM** (`PROMPTS/02`, `rust-and-performance.md`) | **DEVIATION (open)** | GIF via Pillow buffers frames; capped at 300 (`docs/decisions/0005-gif-memory-deviation.md`). MP4 streams. | 2026-11-22 |
| Engineering: Rust fmt/clippy/test | PASS (local) | round reports | 2026-11-22 |
| Engineering: pytest coverage ≥ 90 % | PASS (local) | round reports | 2026-11-22 |
| Engineering: ruff, mypy strict | PASS (local) | round reports | 2026-11-22 |
| Engineering: clean wheel import + CLI render | PASS (local, Linux x86_64 only) | `docs/reports/slice-01-csv-to-svg.md` | 2026-11-22 |
| Engineering: peak RSS / runtime, small/medium/large | NOT RUN | round 5 | 2026-11-22 |
| Interactive HTML (Plotly) | **DEFERRED** (not complete) | user decision, rounds 3–5 | 2026-11-22 |
| Docs: Zensical build, no broken links | NOT RUN | round 5 | 2026-11-22 |
| Docs/UX: install matrix Linux/macOS/Windows (CI) | NOT RUN | no CI yet | 2026-11-22 |
| Design: sibling style audit with paths | PASS | `docs/decisions/brand-audit.md` | 2026-11-22 |
| Design: original logo + favicons | NOT RUN | round 5 | 2026-11-22 |
| Release: name and trademark verified (#28) | BLOCKED | trademark check not run; required before anything is public | 2026-11-22 |
| Release: CITATION, changelog, sdist/wheels, trusted publishing | NOT RUN | Milestone 4 | 2026-11-22 |
| Release: publication | BLOCKED | needs explicit user authorization | 2026-11-22 |
