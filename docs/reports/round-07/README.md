# Round 7 report: final decisions before the hand-back

**Date:** 2026-11-23 · **Branch:** `feat/v0.1-core` (not pushed; nothing published; siblings not
modified) · All commands run with `set -o pipefail`.

| # | Decision | Result | Evidence |
|---|---|---|---|
| 1 | LICENSE holder → "Abhinav Mishra" | `LICENSE`: "Copyright (c) 2026 Abhinav Mishra", matching `CITATION.cff` and both siblings | `test_license_holder_matches_citation_author` |
| 2 | API reference generated from the docstrings if Zensical supports it, plus a completeness test and runnable examples | **Zensical 0.1.3 supports mkdocstrings** (`zensical/compat/mkdocstrings.py`), so `docs/api.md` is generated from the docstrings (mkdocstrings 1.0.8, mkdocstrings-python 2.0.11): **21 of 21** public names rendered. griffe flagged grouped Google-style parameters in `animate_phase`; fixed (one entry per parameter), and the build now has no warnings. `docs` extra and `uv.lock` updated: 11 packages added, **no existing pin changed** (the large diff is the lock-format revision 1 → 5) | `tests/test_api_reference.py` (missing, unknown or duplicate names, docstrings), **mutation-checked**: deleting the `read_npz` entry fails with "public names missing from docs/api.md: ['read_npz']". The page's 4 examples run in `tests/test_docs_examples.py` |
| 3 | Install and run cargo-audit | Installed (`cargo install cargo-audit --locked`, 0.23.0). First run failed because `~/.cargo` is on NFS ("NFS do not support locking"); with a local advisory DB (`--db`) and a local `CARGO_HOME` it ran fully: **1,561 advisories, 67 crates, no vulnerabilities or warnings** | `cargo_audit.log` |
| 4 | Add MatriPulse's outdated macOS runner to the sibling cleanup list | `.github/workflows/release.yml:38` `os: macos-13` → suggested `macos-15-intel`, in `docs/maintenance-handoff.md` §1 item 2 and `docs/decisions/brand-audit.md` §2 item 7. MatriPulse not touched (`git status` shows only its pre-existing changes) | — |
| 5 | Known limitations in the release-gate report | `release-gate-report.md` (this folder; supersedes round 6's): the strict xfail for 3D depth order, and the real-JAX skip, covered by CI job **`jax-cpu`** in `.github/workflows/jax-optional.yml` (NOT RUN) | — |

**Local CI (round 7):** `ci_local.log`, all steps passed on Linux x86_64. 308 passed, 4 skipped,
1 xfailed, coverage 97.05 %; Zensical build with mkdocstrings: no issues; actionlint: no findings;
wheel and sdist pass `twine check`; clean installs from the wheel and from the sdist render every
format.

**Hand-back:** everything left needs a decision or an account action from you:
**`needs-abhinav.md`**.
