# Maintenance handoff: MatriPulse, TopoPulse, PhasePulse

**Scope:** the BioVisForge suite is these **three** visualization engines. This handoff covers
keeping them correct, installable and consistent. It proposes **no new packages**. Feature requests
are accepted when they improve one of the three. Written 2026-11-23; siblings were read without
being modified (MatriPulse `609073e`, TopoPulse `4aef637`).

## 1. Suite compatibility matrix (as observed)

| | MatriPulse | TopoPulse | PhasePulse |
|---|---|---|---|
| Status | 0.1.0 (per `CITATION.cff`), not on PyPI | 0.1.0, not on PyPI | 0.1.0.dev0, not on PyPI |
| Python floor | ≥ 3.10 | ≥ 3.11 | ≥ 3.11 |
| PyO3 / numpy crate | 0.29 / 0.29, `abi3-py310` | 0.23 / 0.23, `abi3-py311` | 0.30 / 0.30, `abi3-py311` |
| Rust toolchain | pinned 1.88.0 | stable | stable |
| CLI | argparse, exit 2 on errors | typer | argparse, exit 2 on errors |
| Metadata sidecar | `<file>.<ext>.metadata.json` | `<stem>.metadata.json` | `<file>.<ext>.metadata.json` |
| Video | GIF/MP4/WebM via FFmpeg | GIF/MP4/WebM via imageio-ffmpeg | GIF/MP4 via ffmpeg pipe (Pillow GIF fallback) |

**Harmonisation backlog** (each needs the owner's permission before touching a sibling):

1. MatriPulse README CI/Docs/Coverage badges point at `bibymaths/…`, while its metadata says
   `BioVisForge/…`. Both siblings show PyPI badges for unpublished packages (roadmap #28).
2. **MatriPulse `.github/workflows/release.yml:38` uses the runner label `os: macos-13`**, which
   actionlint 1.x (run 2026-11-23 via `uv tool run --from actionlint-py actionlint`) reports as
   unknown. The x86_64 macOS wheel job would not get a runner. Suggested fix (owner's call; not
   applied): `macos-15-intel`, as in PhasePulse's `release.yml`. TopoPulse only uses `macos-latest`
   and is not affected.
3. TopoPulse's release workflow has no sdist job, and its metadata hard-codes `"version": "0.1.0"`.
4. Sidecar naming, `site_url` casing, the CLI framework and the Python floor differ (see
   `docs/decisions/brand-audit.md` §2).
5. PyO3 spans 0.23–0.30 across the suite. Converge on one version per suite release (§2).

## 2. Dependencies: pins and updates

- **Lock files are committed** (`uv.lock`, `Cargo.lock`), and CI installs with `uv sync --locked`
  (PhasePulse `ci.yml`). Runtime requirements stay as lower bounds in `pyproject.toml`.
- **Monthly** automated update PRs for GitHub Actions, Cargo and uv (`.github/dependabot.yml`;
  written, not yet active). Merge only with all gates green.
- **Quarterly** suite alignment: one PyO3/numpy-crate version, one Rust MSRV policy and one Python
  floor for all three. Run every package's full test suite plus its benchmark harness before
  merging.
- **Upstream watch:** NumPy, Matplotlib, Pillow and ffmpeg changes have changed rendered bytes before
  (this is why byte-identity claims are scoped to versions). Re-generate golden artifacts and review
  them visually when one of these moves.

## 3. Security and CVE monitoring

| Check | Command | PhasePulse result (2026-11-23) |
|---|---|---|
| Python dependencies | `uv export --frozen --no-hashes --no-emit-project --all-groups --all-extras --format requirements-txt > req.txt && uv tool run pip-audit -r req.txt --no-deps --disable-pip` | pip-audit 2.10.1: **no known vulnerabilities** (139 pinned packages) |
| Rust dependencies | `cargo install cargo-audit --locked && cargo audit` (on NFS homes: `CARGO_HOME=<local dir> cargo audit --db <local dir>`) | cargo-audit 0.23.0: **no vulnerabilities or warnings** (67 crates, 1,561 advisories) |
| GitHub advisories | Dependabot security updates, once the repositories are public | not active |

Run both audits before every release and monthly. Security reports go through GitHub private
vulnerability reporting (`SECURITY.md`) once the repositories are public.

## 4. Reproducible benchmarks and regressions

- Each package keeps a harness. For PhasePulse: `benchmarks/run_benchmarks.py` (seeded datasets,
  release build, 1 warm-up + ≥ 3 runs, per-process `VmHWM`).
- Store each release's results as JSON next to the release report, with machine, versions and seeds.
- A slowdown or memory increase beyond the run-to-run spread is a **regression that needs a
  recorded decision** (`references/PERFORMANCE_PROTOCOL.md`). No speed-up is claimed without the
  same harness run before and after, on the same host.
- Measure memory with `VmHWM` (or an equivalent per-process peak), not `ru_maxrss` of forked
  workers: PhasePulse's round-5 report documents how the latter inflates results.

## 5. Backward compatibility

- Semantic versioning from 0.1.0. Before 1.0, minor releases may change the API but must list
  every change under *Changed* in `CHANGELOG.md`.
- **Public surface:** names exported from each package's `__init__.py`, CLI subcommands and flags,
  exit codes, and the metadata sidecar keys. Removing or renaming any of these needs a deprecation
  warning in at least one minor release first.
- **Metadata sidecars are a contract** that scripts read. Add keys freely; never change the meaning
  of an existing key. Proposal before PhasePulse 0.1.0: add a `metadata_version` key.
- Scientific behaviour (time order, gap handling, no interpolation, axis limits) is part of the
  contract. A change needs a decision record and a changelog entry under *Changed*, never a silent
  fix.

## 6. Issues and pull requests

- Templates: `.github/ISSUE_TEMPLATE/bug_report.yml` (asks for the minimal input, the exact call,
  the sidecar JSON and versions) and `feature_request.yml` (states the visualization-only scope).
  MatriPulse and TopoPulse have equivalents.
- Labels: `bug`, `enhancement`, `science` (anything touching time/gap semantics), `docs`,
  `performance`, `suite` (cross-package consistency).
- Every bug fix starts with a failing test. Scientific bugs also get a note in the next release's
  report.

## 7. Release cadence

- **Patch** releases as needed for bugs and security fixes. **Minor** releases at most quarterly,
  aligned with the dependency alignment in §2.
- Process (PhasePulse): run `scripts/ci_local.sh`; fill in a release-gate report
  (`docs/reports/release-gate-matrix.md` → per-release report); bump the version in `pyproject.toml`,
  `Cargo.toml`, `CITATION.cff` and `CHANGELOG.md` (`tests/test_release_metadata.py` checks that they
  agree); tag `vX.Y.Z`. `.github/workflows/release.yml` then builds wheels and the sdist and
  publishes through PyPI trusted publishing behind the `pypi` environment's required reviewers.
- **Publication always needs explicit owner authorization.** No workflow publishes without a pushed
  tag and an approved environment.

## 8. Minimal support policy

- The **latest minor release** of each package gets fixes. Older releases get security fixes only
  when they are trivially backportable.
- Python: the versions both NumPy and Matplotlib publish wheels for, from the package's floor up.
  Currently 3.11–3.13 for PhasePulse; 3.14 once the CI matrix includes it.
- Platforms: Linux (x86_64, aarch64), macOS (x86_64, arm64) and Windows (x64) **as far as CI has
  tested them**. Until the CI workflows have actually run, only Linux x86_64 is verified for
  PhasePulse.
- ffmpeg is an optional system tool. Without it, PhasePulse MP4 output fails with a clear error and
  GIF output falls back to Pillow (capped at 300 frames).

## 9. Suite demo

Keep one small, reproducible demo per package in its README, built from files committed in that
repository. PhasePulse: `examples/phase_orbit.csv` → `docs/assets/preview-orbit-{light,dark}.{png,gif}`, all
regenerated by `scripts/generate_previews.py`.
