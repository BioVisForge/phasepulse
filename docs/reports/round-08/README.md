# Round 8 report: automated Rust API documentation

**Date:** 2026-11-23 · **Branch:** `feat/v0.1-core` · All commands run with `set -o pipefail`.

| Requirement | Result | Evidence |
|---|---|---|
| Crate-level `//!` docs: what the core does and does not do; the Python API is the public interface | `rust/src/lib.rs`: modules and their roles, "What it does not do" (no solving, interpolation, reordering, inference or rendering), "the public interface of PhasePulse is the Python API" | rustdoc front page |
| `///` on every public item: inputs, units/time meaning, NaN/inf/gaps, errors, no interpolation | all public functions, types, fields and variants; `[lints.rust] missing_docs = "deny"` in `rust/Cargo.toml` | **mutation-checked**: an undocumented `pub fn` fails the build ("missing documentation for a function"); restored → builds |
| Runnable examples | **7 doctests** (`validate_offsets`, `validate_time`, `segments` with a gap, `finite_bounds`, `clip_segments`, `time_cursor`, `decimate`). The crate already builds `cdylib` + `rlib`, and the doctests link and run with the PyO3 module present | `cargo test --doc`: 7 passed |
| Gate: `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps` | added to `.github/workflows/ci.yml` (quality job) and `scripts/ci_local.sh` | **mutation-checked**: a broken intra-doc link fails ("unresolved link to `no_such_item`") |
| Gate: `cargo test --doc` | added to `ci.yml` and `scripts/ci_local.sh` | `ci_local.log` |
| Docs build runs cargo doc and copies `target/doc` into the site; one command | `scripts/build_docs.sh`: `cargo doc` (warnings denied) → Zensical (with mkdocstrings) → `target/doc` copied to `site/rust-api/` → `scripts/check_docs_site.py`. `site/` and `target/` are git-ignored, so no generated HTML is committed | `ci_local.log` "docs site" step |
| "Rust API" nav entry and boundary page | `docs/rust.md` (table of Python entry points ↔ Rust kernels, boundary rules), nav section "Rust API" | — |
| Test/check that the built site contains the rustdoc index and the nav link resolves | `scripts/check_docs_site.py` runs on every build and fails if `site/rust-api/_rust/index.html` is missing, a `rust-api/` link on the page does not resolve, or the nav lacks the `rust/` entry. `tests/test_docs_site_check.py` covers the checker (pass, missing rustdoc, broken link, missing nav) | On its first run the check found a **real broken link**: Zensical resolves links against the Markdown source, so `../rust-api/…` became `../../rust-api/…`. Fixed to `rust-api/…` |
| Docs workflow and release-gate report updated | `.github/workflows/docs.yml` installs Rust and runs `scripts/build_docs.sh` (NOT RUN); actionlint: no findings. Release-gate addendum below | — |

## Release-gate addendum (round 8; extends `../round-07/release-gate-report.md`)

| Gate | Status | Evidence |
|---|---|---|
| Rust public items documented (`missing_docs = "deny"`) | PASS | build; mutation check above |
| `cargo doc --no-deps` with `-D warnings` (intra-doc links) | PASS (local) / NOT RUN (CI) | `ci_local.log`; `ci.yml` quality job |
| Rust doctests (`cargo test --doc`) | PASS (local, 7) / NOT RUN (CI) | `ci_local.log` |
| Docs site includes rustdoc; nav link resolves | PASS (local) / NOT RUN (`docs.yml`) | `scripts/build_docs.sh` + `check_docs_site.py` |

The verdict is unchanged: **not releasable** until the items in `../round-07/needs-abhinav.md` are done.

## Recheck, 2026-12-14

Checked `937d4ec` against the round-8 spec. Item 2 (every public item documents inputs, units/time,
NaN/inf and gaps, errors, no interpolation) **failed**: `missing_docs` proves only that a doc comment
exists. `validate_offsets`, `ranges`, `finite_bounds`, `clip_segments`, `time_cursor` and `decimate`
each omitted at least one topic; fixed in the follow-up commit. Items 1 and 3–8 passed.
